"""this module contains classes to model datatypes for SOME/IP services"""

import typing
import pydantic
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
    Float32,
    Float64,
)
from .base import ComplexDatatype, PrimitiveDatatype, Datatype
from .enum import Enum
from .array import ArrayType
from .string import DynamicLengthString, FixedLengthString
from .struct import Struct
from .union import Union
from .bitfield import Bitfield
from .ipaddress import IPv4AddressEntry, IPv6AddressEntry
from .macaddress import (
    MACAddressEntry,
    UnicastMACAddressEntry,
    MulticastMACAddressEntry,
)
from .value_range import ValueRange

SignedInts = typing.Union[SInt8, SInt16, SInt32, SInt64]
UnsignedInts = typing.Union[UInt8, UInt16, UInt32, UInt64]
Ints = typing.Union[SignedInts, UnsignedInts]
Floats = typing.Union[Float32, Float64]

AllTypes = typing.Annotated[
    typing.Union[
        Ints,
        Floats,
        Enum,
        Boolean,
        Struct,
        Union,
        ArrayType,
        DynamicLengthString,
        FixedLengthString,
        Bitfield,
    ],
    pydantic.Field(discriminator="type"),
]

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
    "ArrayType",
    "Floats",
    "Float32",
    "Float64",
    "Union",
    "Bitfield",
    "IPv4AddressEntry",
    "IPv6AddressEntry",
    "MACAddressEntry",
    "UnicastMACAddressEntry",
    "MulticastMACAddressEntry",
    "ValueRange",
]
