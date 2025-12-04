import typing
import pydantic
from .base import ComplexDatatype


class ValueTable(ComplexDatatype):
    num_value: int
    description: str
