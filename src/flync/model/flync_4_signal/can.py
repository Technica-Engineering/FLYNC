from pydantic import Field
from typing import List, Optional, Literal
from flync.core.base_models.base_model import FlyncBaseModel
from flync.core.base_models import UniqueName
from flync.model.flync_4_signal.pdu_instance import PduInstance
from flync.model.flync_4_metadata.metadata import CanBusMetadata


class CanFrame(FlyncBaseModel, UniqueName):
    """
    Represents a CAN or CAN FD frame definition.

    This model describes the structure and metadata of a CAN/CAN FD frame,
    including identifier format, data length, sender/receiver information,
    and the PDU carried within the frame. It is used to map AUTOSAR PDUs
    onto physical CAN network frames.

    Parameters
    ----------
    name : str
        Unique name of the CAN frame.

    id : int
        CAN identifier used on the bus (11-bit for standard, 29-bit for
        extended).

    protocol : Literal["can", "can_fd"]
        The protocol variant used for transmission: classic CAN or CAN FD.

    description : str
        Human-readable description of the frame.

    length : int
        Length of the frame payload in bytes. For classic CAN, valid values
        are 0-8. For CAN FD, larger payload sizes (12, 16, 20, 24, 32, 48,
        64) are allowed.

    sender : str, optional
        ECU or node that transmits the frame. ``None`` indicates that the
        sender is not explicitly defined.

    receivers : list of str
        List of ECUs or nodes that receive the frame.

    id_format : Literal["standard", "extended"]
        Identifier format:
            - ``"standard"`` → 11-bit ID
            - ``"extended"`` → 29-bit ID

    pdu : :class:`~flync.model.flync_4_signal.pdu_instance.PduInstance`
        PDU mapped into the CAN frame payload, defining the signals or
        security data carried by the frame.
    """

    name: str = Field()
    id: int = Field()
    protocol: Literal["can", "can_fd"] = Field()
    description: str = Field()
    length: Literal[0, 1, 2, 3, 4, 5, 6, 7, 8, 12, 16, 20, 24, 32, 48, 64] = (
        Field()
    )
    sender: Optional[str] = Field(default=None)
    receivers: List[str] = Field([])
    id_format: Literal["standard", "extended"] = Field()
    pdu: PduInstance = Field()


class CanBus(FlyncBaseModel, UniqueName):
    """
    Represents a CAN or CAN FD communication bus.

    This class models the main properties of a CAN bus, including its
    arbitration rate, data rate, and the entities connected to it (nodes and
    messages). It supports both Classical CAN and CAN FD protocols.

    Parameters
    ----------
    name : str
        Unique name of the bus.

    type : Literal["can", "can_fd"]
        Bus protocol; can be ``"can"`` for Classical CAN or ``"can_fd"``
        for CAN-FD.

    description : str, optional
        Optional description of the bus.

    arbitration_rate : int
        Bit rate used during the arbitration phase (in kilobits per second).

    data_rate : int
        Bit rate used during the data phase (in kilobits per second). In
        Classical CAN, this is equal to `arbitration_rate`; in CAN FD, it
        may be higher.

    nodes : list of str
        List of node names connected to the bus (ECUs).

    messages : list of :class:`~flync.model.flync_4_signal.can.CanFrame`
        List of messages defined on the bus, which may be CAN or CAN FD
        messages, depending on the selected protocol.

    meta : :class:`~flync.model.flync_4_metadata.metadata.CanBusMetadata`
        Metadata information describing the CAN Bus, including versioning,
        author, and compatibility information.
    """

    name: str = Field()
    type: Literal["can", "can_fd"] = Field()
    description: Optional[str] = Field(default=None)
    arbitration_rate: int = Field()
    data_rate: int = Field()
    nodes: List[str] = Field([])
    messages: List[CanFrame] = Field([])
    meta: CanBusMetadata = Field()
