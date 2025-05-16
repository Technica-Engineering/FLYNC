"""contains the definition types for structs"""

import typing
import pydantic
from .base import ComplexDatatype
if typing.TYPE_CHECKING:
    from . import AllTypes

class Struct(ComplexDatatype):
    """represents a struct"""
    type: typing.Literal['struct'] = 'struct'
    members: typing.Dict[
            str, 
            'AllTypes'] = pydantic.Field(description="the members of the struct") # type: ignore