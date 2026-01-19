"""defines a SOME/IP BitField"""

import typing
import pydantic
from .base import Datatype


class BitfieldEntryValue(pydantic.BaseModel):
    value: int
    name: str
    description: typing.Optional[str] = pydantic.Field(
        "", description="Optional description"
    )


class BitfieldEntry(pydantic.BaseModel):
    name: str = pydantic.Field(...,
                               description="Name of the individual bitfield")
    bitposition: int = pydantic.Field(
        ..., description="Bitposition for the individual bitfield"
    )
    description: typing.Optional[str] = pydantic.Field(
        "", description="Optional description of the field"
    )
    values: typing.Optional[typing.List[BitfieldEntryValue]] = pydantic.Field(
        "", description="Optional values defined for the entry"
    )


class Bitfield(Datatype):
    """
    Allows to model SOME/IP bitfields
    """

    type: typing.Literal["bitfield"] = "bitfield"

    length: typing.Literal[8, 16, 32, 64] = pydantic.Field(
        default=8,
        description="defines the possible length of the bitfield",
    )

    fields: typing.List[BitfieldEntry] = pydantic.Field(
        ..., description="List of bitfield entries"
    )
