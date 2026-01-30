"""defines a SOME/IP union"""

from typing import Literal, TYPE_CHECKING, List, Annotated

from pydantic import Field, field_validator
from .base import Datatype

if TYPE_CHECKING:
    from . import AllTypes


class UnionMember(Datatype):
    type: "AllTypes" = Field(
        description="member datatype (discriminated by its 'type' field)"
    )
    index: Annotated[
        int, Field(description="index of the union member", strict=True, ge=0)
    ]
    name: Annotated[str, Field(description="name of the union member")]

    @field_validator("type", mode="before")
    def _wrap_string_type(cls, v):
        if isinstance(v, str):
            s = v.strip().lower()
            return {"type": s}
        return v


class Union(Datatype):
    """
    allows to model SOME/IP unions
    """

    type: Literal["union"] = "union"
    members: List[UnionMember] = Field(
        description="list of the allowed datatypes a union can have"
    )
    bit_alignment: Literal[8, 16, 32, 64, 128, 256] = Field(
        default=8,
        description="defines the optional alignment padding that can be \
            added after union to fix the alignment of the next parameter \
                to 8, 16, 32, 64, 128 or 256 bits.",
    )
    length_of_length_field: Literal[0, 8, 16, 32] = Field(
        default=32,
        description="defines the length of the length-field \
            in bits for the union",
    )
    length_of_type_field: Literal[0, 8, 16, 32] = Field(
        default=32,
        description="defines the length of the type-selector-field \
            in bits for the union",
    )
