import abc
import json
import logging
from pathlib import Path
from typing import Any, Literal, Optional, Tuple, TypeVar, Union

from hydra.core.hydra_config import HydraConfig
from omegaconf import OmegaConf
from pydantic import BaseModel, ConfigDict, Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict
from typing_extensions import Annotated

import hydra

log = logging.getLogger(__name__)


class Secrets(BaseSettings):
    model_config = SettingsConfigDict(env_nested_delimiter="_")

    api_key: str = ""
    token: str

    @classmethod
    def settings_customise_sources(
        cls,
        settings_cls: type["BaseSettings"],
        init_settings: Any,
        env_settings: Any,
        dotenv_settings: Any,
        file_secret_settings: Any,
    ) -> Tuple[Any, ...]:
        return env_settings, init_settings, file_secret_settings


# https://pydantic-docs.helpmanual.io/usage/dataclasses/
# https://github.com/samuelcolvin/pydantic/issues/710
# https://stackoverflow.com/questions/62011741/pydantic-dataclass-vs-basemodel
# hydra does not work with BaseModel but pydantic dataclasses


class Dataset(BaseModel):
    model_config = ConfigDict(
        title="Dataset",
        frozen=True,
        str_to_lower=True,
    )

    name: str
    path: str
    zoom: Annotated[int, Field(gt=18)] = 19

    @field_validator("path")
    @classmethod
    def validate_path(cls, path: str) -> Path:
        p = Path(path)
        if p.exists():
            print("exist")
        return p


log.info("Dataset schema:\n%s", json.dumps(Dataset.model_json_schema(), indent=2))


VBT = TypeVar("VBT", bound="VersionModel")


class VersionModel(BaseModel, abc.ABC):
    model_config = ConfigDict(
        title="Model",
        frozen=True,
        str_max_length=10,
        str_to_lower=True,
    )

    v: Literal["inf"] = Field(float("inf"), frozen=True)

    def version(self) -> float:
        return self.v

    def _next_version_model(self) -> Optional[float]:
        versions = list(fake_registry.keys())
        versions.sort()
        idx = versions.index(self.v) + 1
        if idx == len(versions):
            return None
        return versions[idx]

    def next_version(self) -> BaseModel:
        next_class = fake_registry.get(self._next_version_model())
        return next_class

    @abc.abstractmethod
    def to_next(self) -> BaseModel:
        pass


class Model1(VersionModel):
    type: str
    num_layers: Annotated[int, Field(ge=3)]
    width: Optional[Annotated[int, Field(ge=0)]]
    zoom: Annotated[int, Field(gt=18)] = 19
    v: Literal[1.0] = Field(1.0, frozen=True)

    def to_next(self) -> Optional[BaseModel]:
        next_class = self.next_version()
        if next_class != Model2:
            raise Exception("WTH")

        logging.warning("================================================")
        logging.warning("==============Migrating from 1->2 ==============")
        logging.warning("================================================")

        d = self.model_dump()
        d.pop("v")
        return Model2(**d)


class Model2(Model1):
    width: Annotated[int, Field(ge=5)]
    context: Annotated[int, Field(ge=256)] = 256
    v: Literal[2.0] = Field(2.0, frozen=True)

    def to_next(self) -> Optional[BaseModel]:
        next_class = self.next_version()
        if next_class != Model3:
            raise Exception("WTH")

        logging.warning("================================================")
        logging.warning("==============Migrating from 2->3 ==============")
        logging.warning("================================================")

        return Model3(
            new_context=max(self.context, 512),
            num_layers=self.num_layers,
            type=self.type,
            width=self.width,
            zoom=self.zoom,
        )


class Model3(Model1):
    new_context: Annotated[int, Field(ge=512, le=1300)] = 512
    v: Literal[3.0] = Field(3.0, frozen=True)

    def to_next(self) -> Optional[BaseModel]:
        logging.warning("================================================")
        logging.warning("============== Latest no migration =============")
        logging.warning("================================================")

        return None


def migrate_to_latest(source_vm: VersionModel) -> VersionModel:
    version_ls = list(fake_registry.keys())
    version_ls.sort()
    source_idx = version_ls.index(source_vm.v)
    if source_idx + 1 == len(version_ls):
        return source_vm

    vm = source_vm
    for _ in version_ls[source_idx + 1 :]:
        vm = vm.to_next()

    return vm


class Model(BaseModel):
    def __new__(cls, *args: Any, **kwargs: Any) -> VersionModel:
        # Pydantic v2 may pass dict as single arg when validating nested model
        if len(args) == 1 and isinstance(args[0], dict) and not kwargs:
            kwargs = args[0]
        if "v" not in kwargs:
            raise Exception("Missing version info cant handle ")
        clazz = fake_registry.get(kwargs["v"])
        current_obj = clazz(**kwargs)
        current_obj = migrate_to_latest(current_obj)
        return current_obj

    @classmethod
    def schema_json(
        cls, *, by_alias: bool = True, ref_template: str = None, indent: int = 2, **dumps_kwargs: Any
    ) -> str:
        from pydantic import TypeAdapter

        _Models = Annotated[Union[Model1, Model2, Model3], Field(discriminator="v")]
        adapter = TypeAdapter(_Models)
        schema_dict = adapter.json_schema()
        return json.dumps(schema_dict, indent=indent, **dumps_kwargs)


fake_registry = {1.0: Model1, 2.0: Model2, 3.0: Model3}


class Config(BaseModel):
    dataset: Dataset
    model: Union[Model1, Model2, Model3]
    secrets: Secrets


# cs = ConfigStore.instance()
# cs.store(name="config", node=Config)
# cs.store(name="dataset", node=Dataset)
# # cs.store(name="model", node=Model)
# cs.store(group="model", name="std", node=Model)

"""
    python example.py model=resnet_v3
    python example.py model=resnet_v3 +model.zoom=25
    python example.py model=resnet_v2_interpolate
    python example.py
    python example.py model.context=512 dataset.name=IMAGENET +model.zoom=21
    python example.py --config-path outputs/example/2022-03-10_12-51-45/.hydra/ --config-name config
"""


@hydra.main(config_path="conf", config_name="config", version_base="1.3")
def experiment(cfg: Config) -> None:
    log.info("Info level message")

    log.info(Model.schema_json(indent=2))

    json.dumps(Config.model_json_schema(), indent=2)

    log.info(HydraConfig.get().job.name)
    OmegaConf.resolve(cfg)
    cfg_dict = OmegaConf.to_container(cfg, resolve=True)
    # Manually construct model to ensure kwargs reach Model.__new__
    model_instance = Model(**cfg_dict["model"])
    r_model = Config(
        dataset=Dataset(**cfg_dict["dataset"]),
        model=model_instance,
        secrets=Secrets(**cfg_dict["secrets"]),
    )
    x_conf = OmegaConf.to_object(cfg)

    log.info(f"Title={cfg.dataset.name}, size={cfg.model.type}")
    log.info(x_conf)
    log.info(r_model)

    log.info(OmegaConf.to_yaml(cfg))


if __name__ == "__main__":
    experiment()
