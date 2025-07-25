"""contains the primitive datatypes"""

import typing
import pydantic
from .base import PrimitiveDatatype


class BaseInt(PrimitiveDatatype):
    """represents the base class for all integers"""

    MAX_APPLICATIVE_VALUE_DESC: typing.ClassVar[str] = (
        "the maximum value to define by application"
    )


class BaseFloat(PrimitiveDatatype):
    """represents the base class for all floats"""

    MAX_APPLICATIVE_VALUE_DESC: typing.ClassVar[str] = (
        "the maximum value to define by application"
    )


class UInt(BaseInt):
    """represents the base class for all unsigned integers"""

    MAX_APPLICATIVE_VALUE_DESC: typing.ClassVar[str] = (
        "the maximum value to define by application"
    )
    type: typing.Literal["uint"] = "uint"  # type: ignore
    bit_size: typing.Annotated[int, pydantic.Field(gt=0, le=8, default=8)]
    max_applicative_value: typing.Annotated[int, pydantic.Field(gt=0, lt=2**8)]


class UInt8(UInt):
    """a 8 bit unsigned integer"""
    name: str = pydantic.Field(default="UINT_8")
    type: typing.Literal["uint8"] = "uint8"  # type: ignore
    signed: typing.Literal[False] = False
    bit_size: typing.Annotated[int, pydantic.Field(gt=0, le=8, default=8)]
    max_applicative_value: typing.Annotated[int, pydantic.Field(ge=0, lt=2**8)] = (
        pydantic.Field(description=BaseInt.MAX_APPLICATIVE_VALUE_DESC, default=255)
    )  # type: ignore


class Boolean(PrimitiveDatatype):
    """allows true or false"""

    type: typing.Literal["boolean"] = "boolean"


class UInt16(UInt):
    """a 16 bit unsigned integer"""

    type: typing.Literal["uint16"] = "uint16"  # type: ignore
    signed: typing.Literal[False] = False
    bit_size: typing.Annotated[int, pydantic.Field(gt=8, le=16, default=16)]
    max_applicative_value: typing.Annotated[int, pydantic.Field(ge=0, lt=2**16)] = (
        pydantic.Field(description=BaseInt.MAX_APPLICATIVE_VALUE_DESC, default=255)
    )


class UInt32(UInt):
    """a 32 bit unsigned integer"""

    type: typing.Literal["uint32"] = "uint32"  # type: ignore
    signed: typing.Literal[False] = False
    bit_size: typing.Annotated[int, pydantic.Field(gt=16, le=32, default=32)]
    max_applicative_value: typing.Annotated[int, pydantic.Field(ge=0, lt=2**32)] = (
        pydantic.Field(description=BaseInt.MAX_APPLICATIVE_VALUE_DESC, default=255)
    )


class UInt64(UInt):
    """a 64 bit unsigned integer"""

    type: typing.Literal["uint64"] = "uint64"  # type: ignore
    signed: typing.Literal[False] = False
    bit_size: typing.Annotated[int, pydantic.Field(gt=32, le=64, default=64)]
    max_applicative_value: typing.Annotated[int, pydantic.Field(ge=0, lt=2**64)] = (
        pydantic.Field(description=BaseInt.MAX_APPLICATIVE_VALUE_DESC, default=255)
    )


class SInt(PrimitiveDatatype):
    """A signed integer"""

    type: typing.Literal["sint8"] = "sint8"  # type: ignore
    signed: typing.Literal[True] = True
    bit_size: typing.Annotated[int, pydantic.Field(gt=0, le=8)]
    max_applicative_value: typing.Annotated[int, pydantic.Field(gt=0, lt=2**8)] = (
        pydantic.Field(description=BaseInt.MAX_APPLICATIVE_VALUE_DESC, default=255)
    )


class SInt8(SInt):
    """a 8 bit signed integer"""

    type: typing.Literal["sint8"] = "sint8"  # type: ignore
    signed: typing.Literal[True] = True
    bit_size: typing.Annotated[int, pydantic.Field(gt=0, lt=2**8, default=8)]
    max_applicative_value: typing.Annotated[int, pydantic.Field(gt=-127, le=127)] = (
        pydantic.Field(description=BaseInt.MAX_APPLICATIVE_VALUE_DESC, default=127)
    )


class SInt16(SInt):
    """a 16 bit signed integer"""

    type: typing.Literal["sint16"] = "sint16"  # type: ignore
    signed: typing.Literal[True] = True
    bit_size: typing.Annotated[int, pydantic.Field(gt=8, le=16, default=16)]
    max_applicative_value: typing.Annotated[
        int, pydantic.Field(gt=-32768, lt=32767)
    ] = pydantic.Field(description=BaseInt.MAX_APPLICATIVE_VALUE_DESC, default=255)


class SInt32(SInt):
    """a 32 bit signed integer"""

    type: typing.Literal["sint32"] = "sint32"  # type: ignore
    signed: typing.Literal[True] = True
    bit_size: typing.Annotated[int, pydantic.Field(gt=16, le=32, default=32)]
    max_applicative_value: typing.Annotated[
        int, pydantic.Field(gt=-2147483648, lt=2147483647)
    ] = pydantic.Field(description=BaseInt.MAX_APPLICATIVE_VALUE_DESC, default=255)


class SInt64(SInt):
    """a 64 bit signed integer"""

    type: typing.Literal["sint64"] = "sint64"  # type: ignore
    signed: typing.Literal[True] = True
    bit_size: typing.Annotated[int, pydantic.Field(gt=32, le=64, default=64)]
    max_applicative_value: typing.Annotated[
        int, pydantic.Field(gt=-(2**63), lt=2**63 - 1)
    ] = pydantic.Field(description=BaseInt.MAX_APPLICATIVE_VALUE_DESC, default=255)


class Float32(PrimitiveDatatype):
    """a 32 bit floating point number"""

    type: typing.Literal["float32"] = "float32"  # type: ignore
    signed: typing.Literal[True] = True
    max_applicative_value: typing.Annotated[
        float, pydantic.Field(gt=-3.4e38, lt=3.4e38)
    ] = pydantic.Field(description=BaseFloat.MAX_APPLICATIVE_VALUE_DESC, default=3.4e38)


class Float64(BaseFloat):
    """a 64 bit floating point number"""

    type: typing.Literal["float64"] = "float64"  # type: ignore
    signed: typing.Literal[True] = True
    bit_size: typing.Annotated[int, pydantic.Field(gt=0, le=64, default=64)]
    max_applicative_value: typing.Annotated[
        float, pydantic.Field(gt=-1.7976931348623157e308, lt=1.7976931348623157e308)
    ] = pydantic.Field(description=BaseFloat.MAX_APPLICATIVE_VALUE_DESC, default=3.4e38)
