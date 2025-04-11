"""defines a SOME/IP enum"""
import typing
import pydantic
from .base import Datatype
from .primitive import UInt8

if typing.TYPE_CHECKING:
    from . import Ints

class Enum(Datatype):
    """
    allows to model SOME/IP enums
    """
    type: typing.Literal['enum'] = 'enum'
    base_type: 'Ints' = pydantic.Field(default=UInt8()) # type: ignore
