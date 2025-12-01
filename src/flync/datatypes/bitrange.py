import typing
import pydantic
from .base import Datatype


class BitRange(Datatype):
    """
    Represents a range of bits in a signal or data array.

    Parameters:
        - **start** (int): The starting bit position (inclusive).
        - **end** (int): The ending bit position (inclusive).
    """

    start: int
    end: int
