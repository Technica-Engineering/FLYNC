"""this module contains classes needed to model datatypes for SOME/IP services"""

import typing
import pydantic
from .string import DynamicLengthString, FixedLengthString
from .primitive import (
    Boolean,
    SInt8,
    SInt16,
    SInt32,
    SInt64,
    UInt8,
    UInt16,
    UInt32,
    UInt64,
)
from .enum import Enum
from .array import FixedLengthArray, DynamicLengthArray
from .struct import Struct
from .base import ComplexDatatype, PrimitiveDatatype, Datatype

SignedInts = typing.Union[SInt8, SInt16, SInt32, SInt64]
UnsignedInts = typing.Union[UInt8, UInt16, UInt32, UInt64]
Ints = typing.Union[SignedInts, UnsignedInts]

AllTypes = typing.Annotated[typing.Union[
    Ints,
    Enum,
    Boolean,
    Struct,
    FixedLengthArray,
    DynamicLengthArray,
    DynamicLengthString,
    FixedLengthString,
],
pydantic.Field(discriminator='type')]

__all__ = [
    "Ints",
    "AllTypes",
    "Datatype",
    "ComplexDatatype",
    "PrimitiveDatatype",
    "DynamicLengthString",
    "FixedLengthString",
    "UInt8",
    "UInt16",
    "UInt32",
    "UInt64",
    "SInt8",
    "SInt16",
    "SInt32",
    "SInt64",
    "Boolean",
    "Enum",
    "Struct",
    "FixedLengthArray",
    "DynamicLengthArray",
]
