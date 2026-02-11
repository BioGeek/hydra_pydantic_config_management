"""
Pydantic-only example: dataclass structured config.

Uses pydantic.dataclasses for a dataclass-style config with validation.
Compare with model.py (BaseModel) and pydantic_hydra/example.py (Hydra + Pydantic).

Pydantic v2: pydantic.dataclasses.dataclass replaces @dataclass with validation.
"""
from pathlib import Path
from typing import Optional

from pydantic import field_validator
from pydantic.dataclasses import dataclass
from typing_extensions import Annotated

# Pydantic v2: conint(ge=3) -> Annotated[int, Field(ge=3)]
from pydantic import Field


@dataclass
class Dataset:
    name: str
    path: str

    @field_validator("path")
    @classmethod
    def validate_path(cls, path: str) -> Path:
        if Path(path).exists():
            print("exist")
        return Path(path)


@dataclass
class Model:
    type: str
    num_layers: Annotated[int, Field(ge=3)]
    width: Optional[Annotated[int, Field(ge=0)]]

    @field_validator("type")
    @classmethod
    def validate_supported_type(cls, value: str) -> str:
        if value not in ["alex", "le"]:
            raise ValueError(f"'type' can only be [alex, le] got: {value}")
        return value


@dataclass
class Config:
    dataset: Dataset
    model: Model


if __name__ == "__main__":
    # Run from project root: python pydantic/model_dc.py
    c = Config(
        dataset=Dataset(name="test", path="/tmp"),
        model=Model(type="alex", num_layers=5, width=10),
    )
    print("Config validated:", c)
