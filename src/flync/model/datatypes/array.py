"""contains definition types for arrays"""

from pydantic import Field
from .base import ComplexDatatype
from typing import Literal, Optional, List, TYPE_CHECKING
from flync.core.base_models import FlyncBaseModel

if TYPE_CHECKING:
    from . import AllTypes


class ArrayType(ComplexDatatype):
    """
    Generic multidimensional array type.
    Supports:
    - N-dimensional arrays
    - Dynamic and fixed dimensions
    - Recursive element types (array, struct, union, etc.)
    """

    type: Literal["array"] = "array"
    dimensions: List["ArrayDimension"] = Field(
        min_length=1,
        description="Ordered list of array dimensions (outer → inner)",
    )
    element_type: "AllTypes" = Field(
        description="Datatype of the innermost array element"
    )


class ArrayDimension(FlyncBaseModel):
    """Describes a single array dimension"""

    kind: Literal["fixed", "dynamic"]
    # Fixed-length dimension
    length: Optional[int] = Field(
        default=None,
        gt=0,
        description="Number of elements for fixed-length dimension",
    )
    # Dynamic-length dimension
    length_of_length_field: Optional[Literal[0, 8, 16, 32]] = Field(
        default=None,
        description="Length of length-field in bits for dynamic dimension",
    )  # TODO: Validator for dynamic array > 0 and fixed array can be 0
    upper_limit: Optional[int] = Field(
        default=None, gt=0, description="Upper bound of elements"
    )
    lower_limit: Optional[int] = Field(
        default=None, ge=0, description="Lower bound of elements"
    )
    bit_alignment: Optional[Literal[8, 16, 32, 64, 128, 256]] = Field(
        default=None,
        description="Optional padding alignment after this dimension",
    )
