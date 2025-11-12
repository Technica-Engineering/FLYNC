from .base import Datatype
import pydantic
from flync.base_model import FlyncBaseModel


class ValueRange(FlyncBaseModel):
    """
    Defines an inclusive range of integer values.

    This model is typically used to specify valid ranges for parameters or signal values.

    Parameters:
        - from_value (int): The lower bound of the range (inclusive).
        - to_value (int): The upper bound of the range (inclusive).
    """

    from_value: int = pydantic.Field()
    to_value: int = pydantic.Field()
