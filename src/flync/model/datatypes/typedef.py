"""contains the definition types for typedef"""

from typing import TYPE_CHECKING, Literal
import pydantic
from .base import ComplexDatatype

if TYPE_CHECKING:
    from . import AllTypes


class Typedef(ComplexDatatype):
    """represents a Typedef"""

    type: Literal["typedef"] = "typedef"
    name: str = pydantic.Field(description="Name of the typedef reference")
    datatyperef: "AllTypes" = pydantic.Field(
        description="Referenced datatype definition"
    )  # type:ignore
