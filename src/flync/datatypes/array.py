"""contains definition types for arrays"""

import typing
import pydantic
from .base import ComplexDatatype

if typing.TYPE_CHECKING:
    from . import AllTypes


class BaseArray(ComplexDatatype):
    """the base class to define an array"""

    type: typing.Literal["base_array"] = "base_array"
    element_type: "AllTypes" = pydantic.Field(
        description="the definition type of the elements this array contains"
    )  # type: ignore


class DynamicLengthArray(BaseArray):
    """
    datastructure used to describe arrays containing a dynamic amount of
    elements

    .. needlist::
        :tags: dynamic_length_array
    """

    type: typing.Literal["dynamic_length_array"] = "dynamic_length_array"
    length_of_length_field: typing.Literal[8, 16, 32] = pydantic.Field(
        default=32,
        description='defines the length of the length-field in bits of the '
                    'dynamic array\
            .. needextract::\
            \t:filter: id in ["SIP_RPC_254","SIP_RPC_621","SIP_RPC_257"]',
    )
    upper_limit: typing.Annotated[int, pydantic.Field(gt=0, default=None)] = (
        pydantic.Field(
            description=" the upper limit of allowed array elements")
    )
    lower_limit: typing.Annotated[int, pydantic.Field(ge=0, default=None)] = (
        pydantic.Field(description="the lower limit of allowed array elements")
    )
    bit_alignment: typing.Literal[8, 16, 32, 64, 128, 256] = pydantic.Field(
        default=8,
        description="defines the optional alignment padding that can be added "
                    "after the dynamic length array to fix the alignment of "
                    "the next parameter to 8, 16, 32, 64, 128, or 256 bits.",
    )
    # @pydantic.field_validator("min_size", "max_size", mode="after")
    # @classmethod
    # def _validate_min_size_smaller_or_equal_max_size(cls, min_size,
    #                                                  max_size):
    #     """
    #     make sure that the configured minimum size does not exeed the
    #     maximum size
    #     """
    #     if not min_size or not max_size or type(min_size) != int or
    #         type(max_size) != int:
    #         return min_size, max_size
    #     assert min_size <= max_size, f"configured minimum size {min_size}"
    #            f"exceeds configured maximum size {max_size}"


class FixedLengthArray(BaseArray):
    """
    datastructure used to describe arrays containing a dynamic amount of
    elements

    .. needlist::
        :tags: fixed_length_array
    """

    type: typing.Literal["fixed_length_array"] = "fixed_length_array"
    length: typing.Annotated[
        typing.Optional[int], pydantic.Field(gt=0, default=None)
    ] = pydantic.Field(
        description='\n.. needextract::\n\t:filter: id in ["SIP_RPC_241"]'
    )
    length_of_length_field: typing.Literal[0, 8, 16, 32] = pydantic.Field(
        default=0,
        description="defines the length of the length-field in bits of the "
                    "fixed length array where 0 indicates that there is no "
                    "length field present.",
    )
