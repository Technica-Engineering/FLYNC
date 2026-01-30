"""contains the primitive datatypes"""

import typing
import pydantic
from .base import PrimitiveDatatype


class Boolean(PrimitiveDatatype):
    """allows true or false"""

    name: str = pydantic.Field(default="BOOLEAN")
    type: typing.Literal["boolean"] = "boolean"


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


class UInt8(BaseInt):
    """a 8 bit unsigned integer"""

    name: str = pydantic.Field(default="UINT_8")
    type: typing.Literal["uint8"] = "uint8"  # type: ignore
    signed: typing.Literal[False] = False
    bit_size: typing.Annotated[int, pydantic.Field(gt=0, le=8, default=8)]
    max_applicative_value: typing.Annotated[
        int, pydantic.Field(ge=0, le=255)
    ] = pydantic.Field(
        description=BaseInt.MAX_APPLICATIVE_VALUE_DESC, default=255
    )  # type: ignore


class UInt16(BaseInt):
    """a 16 bit unsigned integer"""

    name: str = pydantic.Field(default="UINT_16")

    type: typing.Literal["uint16"] = "uint16"  # type: ignore
    signed: typing.Literal[False] = False
    bit_size: typing.Annotated[int, pydantic.Field(gt=8, le=16, default=16)]
    max_applicative_value: typing.Annotated[
        int, pydantic.Field(ge=0, le=65535)
    ] = pydantic.Field(
        description=BaseInt.MAX_APPLICATIVE_VALUE_DESC, default=65535
    )


class UInt32(BaseInt):
    """a 32 bit unsigned integer"""

    name: str = pydantic.Field(default="UINT_32")
    type: typing.Literal["uint32"] = "uint32"  # type: ignore
    signed: typing.Literal[False] = False
    bit_size: typing.Annotated[int, pydantic.Field(gt=16, le=32, default=32)]
    max_applicative_value: typing.Annotated[
        int, pydantic.Field(ge=0, le=4294967295)
    ] = pydantic.Field(
        description=BaseInt.MAX_APPLICATIVE_VALUE_DESC, default=4294967295
    )


class UInt64(BaseInt):
    """a 64 bit unsigned integer"""

    name: str = pydantic.Field(default="UINT_64")
    type: typing.Literal["uint64"] = "uint64"  # type: ignore
    signed: typing.Literal[False] = False
    bit_size: typing.Annotated[int, pydantic.Field(gt=32, le=64, default=64)]
    max_applicative_value: typing.Annotated[
        int, pydantic.Field(ge=0, le=2**64)
    ] = pydantic.Field(
        description=BaseInt.MAX_APPLICATIVE_VALUE_DESC, default=2**64
    )


class SInt8(BaseInt):
    """a 8 bit signed integer"""

    name: str = pydantic.Field(default="SINT_8")
    type: typing.Literal["sint8"] = "sint8"  # type: ignore
    signed: typing.Literal[True] = True
    bit_size: typing.Annotated[int, pydantic.Field(gt=0, le=8, default=8)]
    max_applicative_value: typing.Annotated[
        int, pydantic.Field(ge=-128, le=127)
    ] = pydantic.Field(
        description=BaseInt.MAX_APPLICATIVE_VALUE_DESC, default=127
    )


class SInt16(BaseInt):
    """a 16 bit signed integer"""

    name: str = pydantic.Field(default="SINT_16")
    type: typing.Literal["sint16"] = "sint16"  # type: ignore
    signed: typing.Literal[True] = True
    bit_size: typing.Annotated[int, pydantic.Field(gt=8, le=16, default=16)]
    max_applicative_value: typing.Annotated[
        int, pydantic.Field(ge=-32768, le=32767)
    ] = pydantic.Field(
        description=BaseInt.MAX_APPLICATIVE_VALUE_DESC, default=32767
    )


class SInt32(BaseInt):
    """a 32 bit signed integer"""

    name: str = pydantic.Field(default="SINT_32")
    type: typing.Literal["sint32"] = "sint32"  # type: ignore
    signed: typing.Literal[True] = True
    bit_size: typing.Annotated[int, pydantic.Field(gt=16, le=32, default=32)]
    max_applicative_value: typing.Annotated[
        int, pydantic.Field(ge=-2147483648, le=2147483647)
    ] = pydantic.Field(
        description=BaseInt.MAX_APPLICATIVE_VALUE_DESC, default=2147483647
    )


class SInt64(BaseInt):
    """a 64 bit signed integer"""

    name: str = pydantic.Field(default="SINT_64")
    type: typing.Literal["sint64"] = "sint64"  # type: ignore
    signed: typing.Literal[True] = True
    bit_size: typing.Annotated[int, pydantic.Field(gt=32, le=64, default=64)]
    max_applicative_value: typing.Annotated[
        int, pydantic.Field(ge=-9223372036854775808, le=9223372036854775807)
    ] = pydantic.Field(
        description=BaseInt.MAX_APPLICATIVE_VALUE_DESC,
        default=9223372036854775807,
    )


class Float32(PrimitiveDatatype):
    """a 32 bit floating point number"""

    name: str = pydantic.Field(default="FLOAT_32")
    type: typing.Literal["float32"] = "float32"  # type: ignore
    max_applicative_value: typing.Annotated[
        float, pydantic.Field(ge=-3.4028235e38, le=3.4028235e38)
    ] = pydantic.Field(
        description=BaseFloat.MAX_APPLICATIVE_VALUE_DESC, default=3.4e38
    )


class Float64(BaseFloat):
    """a 64 bit floating point number"""

    name: str = pydantic.Field(default="FLOAT_64")
    type: typing.Literal["float64"] = "float64"  # type: ignore
    bit_size: typing.Annotated[int, pydantic.Field(ge=33, le=64, default=64)]
    max_applicative_value: typing.Annotated[
        float,
        pydantic.Field(ge=-1.7976931348623157e308, le=1.7976931348623157e308),
    ] = pydantic.Field(
        description=BaseFloat.MAX_APPLICATIVE_VALUE_DESC,
        default=1.7976931348623157e308,
    )
