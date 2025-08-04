from .base import Datatype
import pydantic
from flync.base_model import FlyncBaseModel

class ValueRange(FlyncBaseModel):
    from_value: int = pydantic.Field()
    to_value: int = pydantic.Field()