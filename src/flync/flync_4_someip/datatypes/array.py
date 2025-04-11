"""contains definition types for arrays"""
import typing
import pydantic
from .base import ComplexDatatype
if typing.TYPE_CHECKING:
    from . import AllTypes

class BaseArray(ComplexDatatype):
    """the base class to define an array"""
    type: typing.Literal['base_array'] = 'base_array'
    element_type: 'AllTypes' = pydantic.Field(description='the definition type of the elements this array contains') # type: ignore

class DynamicLengthArray(BaseArray):
    """
    datastructure used to describe arrays containing a dynamic amount of elements

    .. needlist::
        :tags: dynamic_length_array
    """
    type: typing.Literal['dynamic_length_array'] = 'dynamic_length_array'
    length_of_length_field: typing.Literal[8, 16, 32, 64] = \
        pydantic.Field(default=32, description='defines the bitlength the length-field of the dynamic array can have\n\n.. needextract::\n\t:filter: id in ["SIP_RPC_254","SIP_RPC_621","SIP_RPC_257"]')
    max_size: typing.Annotated[typing.Optional[int], pydantic.Field(gt=0, default=None)] =\
        pydantic.Field(description="the maximum allowed size in bytes the array can be")
    min_size: typing.Annotated[typing.Optional[int], pydantic.Field(gt=0, default=None)] =\
        pydantic.Field(description="the minimum allowed size in bytes the array can be")
    
    # @pydantic.field_validator("min_size", "max_size", mode="after")
    # @classmethod
    # def _validate_min_size_smaller_or_equal_max_size(cls, min_size, max_size):
    #     """
    #     make sure that the configured minimum size does not exeed the maximum size
    #     """
    #     if not min_size or not max_size or type(min_size) != int or type(max_size) != int:
    #         return min_size, max_size
    #     assert min_size <= max_size, f"configured minimum size {min_size} exceeds configured maximum size {max_size}"

class FixedLengthArray(BaseArray):
    """
    datastructure used to describe arrays containing a dynamic amount of elements

    .. needlist::
        :tags: fixed_length_array
    """
    type: typing.Literal['fixed_length_array'] = 'fixed_length_array'
    length: typing.Annotated[int, pydantic.Field(gt=0)] =\
        pydantic.Field(description='\n.. needextract::\n\t:filter: id in ["SIP_RPC_241"]')