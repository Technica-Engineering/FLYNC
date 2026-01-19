"""defines a SOME/IP union"""

import typing
import pydantic
from .base import Datatype
from .primitive import Boolean

if typing.TYPE_CHECKING:
    from . import Ints, Floats


class Union(Datatype):
    """
    allows to model SOME/IP unions
    """

    type: typing.Literal["union"] = "union"
    allowed_types: typing.Set[
        typing.Union[Boolean, "Ints", "Floats"]] = pydantic.Field(
        default=set(),
        description="list of the allowed datatypes a union can have"
    )
    bit_alignment: typing.Literal[8, 16, 32, 64, 128, 256] = pydantic.Field(
        default=8,
        description="defines the optional alignment padding that can be added "
                    "after union to fix the alignment of the next parameter "
                    "to 8, 16, 32, 64, 128 or 256 bits.",
    )
    length_of_length_field: typing.Literal[0, 8, 16, 32] = pydantic.Field(
        default=32,
        description="defines the length of the length-field in bits for the "
                    "union",
    )
    length_of_type_field: typing.Literal[0, 8, 16, 32] = pydantic.Field(
        default=32,
        description="defines the length of the type-selector-field in bits "
                    "for the union",
    )
