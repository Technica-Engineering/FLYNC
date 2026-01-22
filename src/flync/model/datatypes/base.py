"""defines the base class each datatype shares"""

import typing
import pydantic
from flync.core.base_models.base_model import FlyncBaseModel


class Datatype(FlyncBaseModel):
    """base class of every datatype"""

    model_config = pydantic.ConfigDict(extra="forbid", frozen=True)
    name: str = pydantic.Field()
    description: typing.Optional[str] = pydantic.Field(default="")
    type: str
    endianness: typing.Literal["BE", "LE"] = "BE"


class PrimitiveDatatype(Datatype):
    """base class for primitive datatypes like ints or bools"""

    pass


class ComplexDatatype(Datatype):
    """base class for primitive datatypes like structs or arrays"""

    pass
