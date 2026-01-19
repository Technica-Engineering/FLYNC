from pydantic import Field
from typing import List, Optional, Literal
from flync.base_model import FlyncBaseModel
from flync.helper_models import UniqueName
from flync.flync_4_signal.pdu_instance import PduInstance
from flync.flync_4_metadata.metadata import CanBusMetadata


class CANFrame(FlyncBaseModel, UniqueName):
    """
    Represents a CAN or CAN FD frame definition.

    This model describes the structure and metadata of a CAN/CAN FD frame,
    including identifier format, data length, sender/receiver information,
    and the PDU carried within the frame. It is used to map AUTOSAR PDUs onto
    physical CAN network frames.

    **Parameters**:
        - **name** (str):
            Unique name of the CAN frame.
        - **id** (int):
            CAN identifier used on the bus (11-bit for standard,
            29-bit for extended).
        - **protocol** ("can" | "can_fd"]):
            The protocol variant used for transmission: classic CAN or CAN FD.
        - **description** (str):
            Human-readable description of the frame.
        - **length** (0 | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8
                      | 12 | 16 | 20 | 24 | 32 | 48 | 64):
                      Length of the frame payload in bytes.
                      For CAN FD, larger payload sizes (12-64 bytes) are
                      allowed.
        - **sender** (str | None):
            ECU or node that transmits the frame. `None` indicates that the
            sender is not explicitly defined.
        - **receivers** (List[str]):
            List of ECUs or nodes that receive the frame.
        - **id_format** ("standard" | "extended"):
            Identifier format:
                - `"standard"` → 11-bit ID
                - `"extended"` → 29-bit ID
        - **pdu** (:class:`~flync.flync_4_signal.pdu_instance.PduInstance`):
            PDU mapped into the CAN frame payload, defining the signals or
            security data carried by the frame.
    """

    name: str
    id: int
    protocol: Literal["can", "can_fd"] = Field()
    description: str
    length: Literal[0, 1, 2, 3, 4, 5, 6, 7, 8,
                    12, 16, 20, 24, 32, 48, 64] = Field()
    sender: Optional[str] = Field(default=None)
    receivers: List[str] = Field([])
    id_format: Literal["standard", "extended"] = Field()
    pdu: PduInstance = Field()


class CANBus(FlyncBaseModel, UniqueName):
    """
    Represents a CAN or CAN FD communication bus.

    This class models the main properties of a CAN bus, including its
    arbitration rate, data rate, and the entities connected to it
    (nodes and messages). It supports both Classical CAN and CAN FD protocols.

    **Parameters**:
        - **name** (str):
            Unique name of the bus.
        - **type** ("can" | "can_fd"):
            Bus protocol; can be "can" for Classical CAN or
            can_fd" for CAN-FD.
        - **description** (str | None):
            Optional description of the bus.
        - **arbitration_rate** (int):
            Bit rate used during the arbitration phase
            (in kilobits per second).
        - **data_rate** (int):
            Bit rate used during the data phase (in bits per second).
            In Classical CAN, this is equal to `arbitration_rate`;
            in CAN FD, it may be higher.
        - **nodes** (List[str]):
            List of node names connected to the bus (ECUs).
        - **messages** (List[:class:`~flync.flync_4_signal.can.CANFrame`]):
            List of messages defined on the bus, which may be CAN or CAN FD
            messages, depending on the selected protocol.
    """

    name: str
    type: Literal["can", "can_fd"] = Field()
    description: Optional[str] = Field(default=None)
    arbitration_rate: int
    data_rate: int
    nodes: List[str] = Field([])
    messages: List[CANFrame] = Field([])
    meta: CanBusMetadata = Field()
