"""defines the base class each datatype shares"""
import abc
import pydantic

class Datatype(pydantic.BaseModel, abc.ABC):
    """base class of every datatype"""
    model_config = pydantic.ConfigDict(
        extra="forbid",
        frozen=True
    )
    type: str

class PrimitiveDatatype(Datatype):
    """base class for primitive datatypes like ints or bools"""
    pass

class ComplexDatatype(Datatype):
    """base class for primitive datatypes like structs or arrays"""
    pass