"""
Pydantic-only example: derived fields via validator.

Demonstrates inferring total_classes from a list when expression-based
interpolation isn't available (e.g. from Hydra config).

Pydantic v2: validator -> field_validator; conint -> Annotated[int, Field(ge=0)]
"""
from typing import List, Union

from pydantic import BaseModel, Field, field_validator
from typing_extensions import Annotated


class Model(BaseModel):
    """Model with total_classes derived from list length or direct int."""

    total_classes: Union[Annotated[int, Field(ge=0)], List[Annotated[int, Field(ge=0)]]]

    @field_validator("total_classes")
    @classmethod
    def validate_classes(cls, value: Union[int, List[int]]) -> int:
        if isinstance(value, list):
            return len(value)
        return value


if __name__ == "__main__":
    # Run from project root: python pydantic/dynamic.py
    m1 = Model(total_classes=10)
    m2 = Model(total_classes=[1, 2, 3, 4, 5])
    print("Direct int:", m1.total_classes, "| From list:", m2.total_classes)
