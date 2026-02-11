"""
Pydantic-only example: BaseModel structured config.

This demonstrates config validation using Pydantic BaseModel (Pydantic v2 syntax).
Compare with model_dc.py (dataclass) and pydantic_hydra/example.py (Hydra + Pydantic).

Run: python -m pydantic.model
"""
import json
import logging
from pathlib import Path
from typing import Optional, Tuple

from pydantic import BaseModel, ConfigDict, Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict
from typing_extensions import Annotated

log = logging.getLogger(__name__)


class Dataset(BaseModel):
    """Dataset config with path validation."""

    model_config = ConfigDict(
        title="Dataset",
        frozen=True,
        str_max_length=10,
        str_to_lower=True,
    )

    name: str
    path: str

    @field_validator("path")
    @classmethod
    def validate_path(cls, path: str) -> Path:
        if Path(path).exists():
            print("exist")
        return Path(path)


class Model(BaseModel):
    """Model config with constrained types and custom validation."""

    type: str
    num_layers: Annotated[int, Field(ge=3)]
    width: Optional[Annotated[int, Field(ge=0)]]

    @field_validator("type")
    @classmethod
    def validate_supported_type(cls, value: str) -> str:
        if value not in ["alex", "le"]:
            raise ValueError(f"'type' can only be [alex, le] got: {value}")
        return value


class Secrets(BaseSettings):
    """Settings from env, init, or file secrets (Pydantic v2: pydantic-settings)."""

    model_config = SettingsConfigDict(env_nested_delimiter="_")

    api_key: str = ""
    token: str

    @classmethod
    def settings_customise_sources(
        cls,
        settings_cls: type["BaseSettings"],
        init_settings: object,
        env_settings: object,
        dotenv_settings: object,
        file_secret_settings: object,
    ) -> Tuple[object, ...]:
        return env_settings, init_settings, file_secret_settings


class Config(BaseModel):
    """Top-level config composing dataset, model, and secrets."""

    dataset: Dataset
    model: Model
    secrets: Secrets


if __name__ == "__main__":
    print(json.dumps(Config.model_json_schema(), indent=2))
