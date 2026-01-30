from typing import Literal
from flync.core.base_models.base_model import FLYNCBaseModel
from pydantic import Field


class CAN2EthGatewayEntry(FLYNCBaseModel):
    """
    Represents a CAN-to-Ethernet gateway routing entry.

    This model defines a unidirectional gateway mapping from
    a CAN frame received on a specific CAN bus to an Ethernet
    communication channel. It is used in gateway configurations
    where CAN traffic is forwarded to an Ethernet network.

    Parameters
    ----------
    type : Literal["can_to_eth"]
        Literal identifier specifying a CAN-to-Ethernet gateway
        entry.

    source_bus : str
        Identifier of the source CAN bus on which the frame is
        received.

    source_frame_id : int
        CAN identifier of the source frame to be forwarded.

    target_container_id : int
        Identifier of the target nPDU Ethernet container to which
        the frame is routed.
    """

    type: Literal["can_to_eth"] = "can_to_eth"
    source_bus: str = Field()
    source_frame_id: int = Field()
    target_container_id: int = Field()


class Eth2CANGatewayEntry(FLYNCBaseModel):
    """
    Represents an Ethernet-to-CAN gateway routing entry.

    This model defines a unidirectional gateway mapping from an
    nPDU Ethernet container channel to a CAN frame transmitted
    on a specific CAN bus.

    Parameters
    ----------
    type : Literal["eth_to_can"]
        Literal identifier specifying an Ethernet-to-CAN gateway
        entry.

    source_container_id : int
        Identifier of the source nPDU Ethernet container from which
        data is received.

    target_frame_id : int
        CAN identifier of the target frame to be transmitted.

    target_bus : str
        Identifier of the target CAN bus on which the frame is sent.
    """

    type: Literal["eth_to_can"] = "eth_to_can"
    source_container_id: int = Field()
    target_frame_id: int = Field()
    target_bus: str = Field()
