"""defines string datatypes"""

import typing
import pydantic
from .base import Datatype


class BaseString(Datatype):
    """the base class for all SOME/IP strings"""

    type: str
    encoding: typing.Literal["UTF-8", "UTF-16BE", "UTF-16LE"] = pydantic.Field(
        description='the encoding of the string\n\n'
                    '.. needextract::\n'
                    '\t:filter: id in ["SIP_RPC_234","SIP_RPC_235"]\n\n',
        default="UTF-8",
    )


class FixedLengthString(BaseString):
    """
    Used to define a fixed length string
    as specified in https://some-ip.com Open SOME/IP 2025-12

    Example
    -------

    "test" encoded as FixedLengthString with length=10 becomes:

    .. code-block::

        # 4 chars + padding of 6 * '\\0'-Character
        'test\\x00\\x00\\x00\\x00\\x00\\x00'

    Requirements
    ------------

    .. needlist::
        :tags: fixed_length_string

    """

    type: typing.Literal["fixed_length_string"] = "fixed_length_string"
    length: typing.Annotated[int, pydantic.Field(ge=1)] = pydantic.Field(
        description='the length of the string (including zero-termination!)\n'
                    '\n'
                    '.. needextract::\n'
                    '\t:filter: id in ["SIP_RPC_234"]\n\n'
    )
    length_of_length_field: typing.Literal[0, 8, 16, 32] = pydantic.Field(
        default=0,
        description="defines the length of the length-field in bits of the"
                    "fixed length string where 0 indicates that there is"
                    "no length field present.",
    )


class DynamicLengthString(BaseString):
    """
    Defines a dynamic string
    as specified in https://some-ip.com Open SOME/IP 2025-12

    Example
    -------

    "test" encoded as Dynamic String with a 32bit length-field becomes:

    .. code-block::

        # 4 bytes of length-field + 4 chars + zero-termination
        \\x00\\x00\\x00\\x05test\\x00

    Requirements
    ------------

    .. needlist::
        :tags: dynamic_string

    """

    type: typing.Literal["dynamic_length_string"] = pydantic.Field(
        default="dynamic_length_string",
        description="used internally by flync to efficiently determine the "
                    "constructor to use from yaml",
    )
    length_of_length_field: typing.Literal[8, 16, 32] = pydantic.Field(
        description='the length of the length field of the string\n\n'
                    '.. needextract::\n'
                    '\t:filter: id in ["SIP_RPC_237", "SIP_RPC_582", '
                    '"SIP_RPC_581"]\n\n',
        default=32,
    )
    bit_alignment: typing.Literal[8, 16, 32, 64, 128, 256] = pydantic.Field(
        default=8,
        description="defines the optional alignment padding that can be added "
                    "after the dynamic length string to fix the alignment of "
                    "the next parameter to 8, 16, 32, 64, 128, or 256 bits.",
    )


__all__ = ["DynamicLengthString", "FixedLengthString"]
