from typing import List, Literal, Optional

import pydantic

from flync.base_model import FlyncBaseModel


class E2EInformation(FlyncBaseModel):
    """
    Represents the E2E (End-to-End) protection configuration.

    This model encapsulates the metadata required to locate, interpret,
    and validate E2E-relevant fields within a data payload, according to the
    selected E2E profile. It can be used to configure E2E checks for
    AUTOSAR E2E Profiles (1a, 2, 4, 7) in both classic PDUs and SOME/IP
    messages.

    Parameters:
        - **bit_offset** (int | None):
            Bit offset of the E2E header within the data array.
            Defines where E2E-related fields begin in the payload.
            If `None`, no explicit offset is applied.
        - **bits_to_shift** (int):
            Number of bits to shift toward lower bytes/bits when extracting
            or positioning the E2E header fields.
        - **chl_signal** (str):
            Name of the signal representing the Channel Length (CHL) within
            the PDU or message.
        - **counter_signal** (str):
            Name of the signal carrying the E2E counter value used for
            sequence validation.
        - **crc_signal** (str):
            Name of the signal representing the E2E CRC used for integrity
            verification.
        - **data_id** (int):
            Primary Data ID associated with the payload, used as part of the
            E2E CRC calculation.
        - **data_id_list** (List[int]):
            When the profile is 2, this will be the list of the possible
            data ids of the profile, None otherwise.
        - **data_id_signal** (str):
            Name of the signal providing the Data ID value,
            if dynamically encoded within the payload.
        - **data_length** (int):
            The length of the profile's data in bytes.
        - **header_length** (int):
            The length of the E2E header in bits.
        - **length_signal** (str):
            Name of the signal indicating the actual payload length encoded
            in the PDU or SOME/IP message.
        - **max_data_length** (int | None):
            Maximum allowed data length for validation.
            If omitted, no upper bound is enforced.
        - **min_data_length** (int | None):
            Minimum allowed data length for validation.
            If omitted, no lower bound is enforced.
        - **max_delta_counter** (int | None):
            Maximum allowed difference between consecutive counter values
            before an error is raised.
        - **profile** ("1a" | "2" | "4" | "7"]):
            E2E profile identifier defining the protection and
            validation rules applied.
    """

    bit_offset: Optional[int] = pydantic.Field(default=None)
    bits_to_shift: int
    chl_signal: str
    counter_signal: str
    crc_signal: str
    data_id: int
    data_id_list: Optional[List[int]] = pydantic.Field(default=None)
    data_id_signal: str
    data_length: int
    header_length: int
    length_signal: str
    max_data_length: Optional[int] = pydantic.Field(default=None)
    min_data_length: Optional[int] = pydantic.Field(default=None)
    max_delta_counter: Optional[int] = pydantic.Field(default=None)
    profile: Literal["1a", "2", "4", "7"] = pydantic.Field(default=None)
