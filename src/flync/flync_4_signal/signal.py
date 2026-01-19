from pydantic import Field
import pydantic
from typing import List, Optional, Union, Literal

from flync.base_model import FlyncBaseModel
from flync.helper_models import UniqueName
from flync.flync_4_safety.e2e import E2EInformation


class Signal(FlyncBaseModel, UniqueName):
    """
    Logical or physical data element transmitted within a communication
    message.

    Represents a single signal within a PDU, including its bit-level placement,
    data type, scaling, offset, and physical limits. Used as the fundamental
    building block for PDUs and signal groups.

    This abstraction is bus-agnostic and may be applied to a variety of
    technologies such as CAN, LIN, FlexRay, or Ethernet-based transport layers.
    Bus-specific fields (e.g., bit numbering or multiplexing) may be used or
    omitted depending on the protocol.

    **Parameters**:
        - **name** (str):
            Unique name of the signal.
        - **description** (str | None):
            Optional textual description of the signal.
        - **bit_length** (int):
            Length of the signal in bits.
        - **base_data_type** (list) :
            List of base data types (e.g., ["UINT8"]).
        - **endianness** ("little" | "big"):
            Byte order used for this signal ("little" or "big").
        - **scale** (float | None):
            Optional scaling factor applied to the raw signal value.
        - **offset** (float | None):
            Optional offset applied to the scaled value.
        - **lower_limit** (float | None):
            Optional minimum physical value of the signal.
        - **upper_limit** (float | None):
            Optional maximum physical value of the signal.
        - **unit** (str | None):
            Optional unit string (e.g., "km/h", "°C").
        - **compu_methods** (str):
            Reference to the computation method (conversion method).
        - **initial_value** (float | int | bytes | str | None):
            Optional initial value at startup.
    """

    name: str
    description: Optional[str] = Field(default=None)
    bit_length: int
    base_data_type: Literal[
        "uint8",
        "uint16",
        "uint32",
        "uint64",
        "int8",
        "int16",
        "int32",
        "int64",
        "float32",
        "float64",
        "char",
        "bytearray",
    ] = Field()
    endianness: Literal["little", "big"] = Field()
    scale: Optional[float] = Field(default=1.0)  # inside compu method
    offset: Optional[float] = Field(default=0.0)  # inside compu methods
    lower_limit: Optional[float] = Field(default=None)
    upper_limit: Optional[float] = Field(default=None)
    unit: Optional[str] = Field()  # inside compu method
    compu_methods: str
    initial_value: Optional[Union[float, int,
                                  bytes, str]] = Field(default=None)


class SignalInstance(FlyncBaseModel):
    """
    Instance-level mapping of a signal within a PDU.

    Represents a placement of a defined Signal inside a specific PDU, including
    its bit offset and optional update indication bit.

    **Parameters**:
        - **signal** (:class:`Signal`):
            Reference to the Signal definition.
        - **bit_position** (int | None):
            Optional bit offset in the PDU for this signal instance.
        - **update_indication_bit_position** (int | None):
            Optional bit position used to indicate updates.
    """

    signal: Signal
    bit_position: Optional[int] = pydantic.Field(default=None)
    update_indication_bit_position: Optional[int] = pydantic.Field(
        default=None)


class SignalGroup(FlyncBaseModel, UniqueName):
    """
    AUTOSAR signal group definition.

    Represents a group of signals that are transmitted together within a PDU.
    Signal groups allow combining multiple signals for optimized communication
    or E2E protection.

    **Parameters**:
        - **name** (str):
            Unique name of the signal group.
        - **description** (str | None):
            Optional textual description of the group.
        - **e2e_config** (:class:`~flync.flync_4_safety.e2e.E2EInformation` |
            None):
            Optional reference to the E2E configuration profile applied.
        - **signals** (List[:class:`Signal`]):
            List of Signal objects contained in the group.
    """

    name: str
    description: Optional[str] = Field(default=None)
    e2e_config: Optional[E2EInformation] = pydantic.Field(default=None)
    signals: List[SignalInstance]


class SignalGroupInstance(FlyncBaseModel):
    """
    Instance-level mapping of a signal group within a PDU.

    Represents the placement of a SignalGroup inside a specific PDU, including
    its starting bit and optional update indication bit. Used for container or
    multiplexed PDUs.

    **Parameters**:
        - **signal_group** (:class:`SignalGroup`):
            Reference to the SignalGroup definition.
        - **bit_position** (int | None):
            Optional bit offset in the PDU for this group instance.
        - **update_indication_bit_position** (int | None):
            Optional bit position used to indicate updates.
    """

    signal_group: SignalGroup
    bit_position: Optional[int] = pydantic.Field(default=None)
    update_indication_bit_position: Optional[int] = pydantic.Field(
        default=None)
