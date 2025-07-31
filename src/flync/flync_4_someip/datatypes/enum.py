"""defines a SOME/IP enum"""

import typing
import pydantic
from .base import Datatype
from .primitive import UInt8, UInt16, UInt32, UInt64, SInt8, SInt16, SInt32, SInt64


class EnumEntry(pydantic.BaseModel):
    """
    Represents a single entry in an enumeration.
    """

    value: int
    name: str
    description: str = ""


class Enum(Datatype):
    """
    allows to model SOME/IP enumerations with value, name and description.
    """

    type: typing.Literal["enum"] = "enum"
    base_type: typing.Union[
        UInt8, UInt16, UInt32, UInt64, SInt8, SInt16, SInt32, SInt64
    ] = pydantic.Field(default_factory=UInt8)
    entries: list[EnumEntry] = pydantic.Field(default_factory=list)
    BASE_TYPE_RANGES: typing.ClassVar[dict[str, tuple[int, int]]] = {
        "UInt8": (0, 2**8 - 1),
        "UInt16": (0, 2**16 - 1),
        "UInt32": (0, 2**32 - 1),
        "UInt64": (0, 2**64 - 1),
        "SInt8": (-(2**7), 2**7 - 1),
        "SInt16": (-(2**15), 2**15 - 1),
        "SInt32": (-(2**31), 2**31 - 1),
        "SInt64": (-(2**63), 2**63 - 1),
    }

    @pydantic.field_validator("entries")
    @classmethod
    def validate_entries(
        cls, entries: list["EnumEntry"], info: pydantic.FieldValidationInfo
    ):
        base_type = info.data.get("base_type")
        if base_type is None:
            return entries  # Cannot validate without base_type
        base_type_name = base_type.__class__.__name__
        min_value, max_value = cls.BASE_TYPE_RANGES[base_type_name]
        seen = set()
        for entry in entries:
            if entry.value in seen:
                raise ValueError(f"Duplicate enum value: {entry.value}")
            seen.add(entry.value)
            if not (min_value <= entry.value <= max_value):
                raise ValueError(
                    f"Enum value {entry.value} exceeds valid range for {base_type_name} "
                    f"({min_value} to {max_value})"
                )
        return entries
