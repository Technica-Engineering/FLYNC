from typing import List, Literal, Optional

from pydantic import Field
from flync.core.utils.constants import AUTOSARProfiles
from flync.core.base_models.base_model import FLYNCBaseModel


class E2EInformation(FLYNCBaseModel):
    """
    Represents the E2E (End-to-End) protection configuration.

    This model encapsulates the metadata required to locate,
    interpret, and validate E2E-relevant fields within a data
    payload, according to the selected E2E profile. It can be
    used to configure E2E checks for AUTOSAR E2E Profiles (1a, 2,
    4, 7) in both classic PDUs and SOME/IP messages.

    Parameters
    ----------
    bit_offset : int, optional
        Bit offset of the E2E header within the data array.
        Defines where E2E-related fields begin in the payload.
        If ``None``, no explicit offset is applied.

    bits_to_shift : int
        Number of bits to shift toward lower bytes/bits when
        extracting or positioning the E2E header fields.

    chl_signal : str
        Name of the signal representing the Channel Length (CHL)
        within the PDU or message.

    counter_signal : str
        Name of the signal carrying the E2E counter value used for
        sequence validation.

    crc_signal : str
        Name of the signal representing the E2E CRC used for
        integrity verification.

    data_id : int
        Primary Data ID associated with the payload, used as part
        of the E2E CRC calculation.

    data_id_list : list of int, optional
        When the profile is 2, this is the list of possible Data
        IDs for the profile; ``None`` otherwise.

    data_id_signal : str
        Name of the signal providing the Data ID value, if
        dynamically encoded within the payload.

    data_length : int
        Length of the profile's data in bytes.

    header_length : int
        Length of the E2E header in bits.

    length_signal : str
        Name of the signal indicating the actual payload length
        encoded in the PDU or SOME/IP message.

    max_data_length : int, optional
        Maximum allowed data length for validation.
        If omitted, no upper bound is enforced.

    min_data_length : int, optional
        Minimum allowed data length for validation.
        If omitted, no lower bound is enforced.

    max_delta_counter : int, optional
        Maximum allowed difference between consecutive counter values
        before an error is raised.

    profile : Literal["1a", "2", "4", "7"]
        E2E profile identifier defining the protection and
        validation rules applied.
    """

    bit_offset: Optional[int] = Field(default=None)
    bits_to_shift: int = Field()
    chl_signal: str = Field()
    counter_signal: str = Field()
    crc_signal: str = Field()
    data_id: int = Field()
    data_id_list: Optional[List[int]] = Field(default=None)
    data_id_signal: str = Field()
    data_length: int = Field()
    header_length: int = Field()
    length_signal: str = Field()
    max_data_length: Optional[int] = Field(default=None)
    min_data_length: Optional[int] = Field(default=None)
    max_delta_counter: Optional[int] = Field(default=None)
    profile: Optional[Literal["1a", "2", "4", "7"]] = Field(default=None)


class E2EConfig(FLYNCBaseModel):
    profile: AUTOSARProfiles = Field(description="AUTOSAR E2E profile name")
    data_id: int = Field(
        gt=0,
        strict=True,
        description="method identifier unique for the service interface",
    )
