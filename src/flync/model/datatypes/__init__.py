"""this module contains classes to model datatypes for SOME/IP services"""

import typing
import pydantic
from .primitive import (
    Boolean,
    BaseInt,
    BaseFloat,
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
from .bitfield import BitfieldEntryValue, BitfieldEntry, Bitfield
from .bitrange import BitRange
from .enum import Enum, EnumEntry
from .array import ArrayType, ArrayDimension
from .string import DynamicLengthString, FixedLengthString, BaseString
from .struct import Struct
from .union import Union, UnionMember
from .ipaddress import IPv4AddressEntry, IPv6AddressEntry
from .macaddress import (
    MACAddressEntry,
    UnicastMACAddressEntry,
    MulticastMACAddressEntry,
)
from .typedef import Typedef
from .value_range import ValueRange
from .value_table import ValueTable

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
    "PrimitiveDatatype",
    "ComplexDatatype",
    "ArrayType",
    "ArrayDimension",
    "BitfieldEntryValue",
    "BitfieldEntry",
    "Bitfield",
    "BitRange",
    "EnumEntry",
    "Enum",
    "IPv4AddressEntry",
    "IPv6AddressEntry",
    "MACAddressEntry",
    "UnicastMACAddressEntry",
    "MulticastMACAddressEntry",
    "Boolean",
    "BaseInt",
    "UInt8",
    "UInt16",
    "UInt32",
    "UInt64",
    "SInt8",
    "SInt16",
    "SInt32",
    "SInt64",
    "BaseFloat",
    "Floats",
    "Float32",
    "Float64",
    "BaseString",
    "FixedLengthString",
    "DynamicLengthString",
    "Struct",
    "Typedef",
    "UnionMember",
    "Union",
    "ValueRange",
    "ValueTable",
]
