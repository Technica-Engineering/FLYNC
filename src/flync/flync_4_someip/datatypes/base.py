"""defines the base class each datatype shares"""
import abc
import typing
import pydantic

class Datatype(pydantic.BaseModel, abc.ABC):
    """base class of every datatype"""
    model_config = pydantic.ConfigDict(
        extra="forbid",
        frozen=True
    )
    name: typing.Optional[str] = pydantic.Field(default="")
    description: typing.Optional[str] = pydantic.Field(default="")
    type: str
    endianness: typing.Literal["BE", "LE"] = "BE"

class PrimitiveDatatype(Datatype):
    """base class for primitive datatypes like ints or bools"""
    enum_values: typing.Optional[typing.Any] = pydantic.Field(default=None)

class ComplexDatatype(Datatype):
    """base class for primitive datatypes like structs or arrays"""
    pass