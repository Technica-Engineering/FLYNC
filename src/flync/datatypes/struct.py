"""contains the definition types for structs"""

import typing
import pydantic
from .base import ComplexDatatype

if typing.TYPE_CHECKING:
    from . import AllTypes


class Struct(ComplexDatatype):
    """represents a struct"""

    type: typing.Literal["struct"] = "struct"
    members: typing.List["AllTypes"] = pydantic.Field(
        description="the members of the struct"
    )  # type: ignore
    bit_alignment: typing.Literal[8, 16, 32, 64, 128, 256] = pydantic.Field(
        default=8,
        description="defines the optional alignment padding that can be added "
                    "after the variable length data element like struct to "
                    "fix the alignment of the next parameter to 8, 16, 32, "
                    "64, 128, or 256 bits.",
    )
    length_of_length_field: typing.Literal[0, 8, 16, 32] = pydantic.Field(
        default=0,
        description="defines the length of the length-field in bits for "
                    "the struct",
    )
