"""defines a SOME/IP BitField"""

import typing
import pydantic
from .base import Datatype
from .primitive import UInt8,UInt16,UInt32,UInt64

class BitfieldEntry(pydantic.BaseModel):
   name: str = pydantic.Field(..., description="Name of the individual bitfield")
   length: int = pydantic.Field(..., gt=0, le=32, description="Length of the field in bits")
   description: typing.Optional[str] = pydantic.Field('', description="Optional description of the field")

class Bitfield(Datatype):
   """
   Allows to model SOME/IP bitfields
   """
   type: typing.Literal['bitfield'] = 'bitfield'
   base_type: typing.Union[UInt8,UInt16,UInt32,UInt64] = pydantic.Field(
       ..., description='Underlying base type used to store the bitfield'
   )
   fields: typing.List[BitfieldEntry] = pydantic.Field(
       ..., description='List of bitfield entries'
   )