import pydantic
from flync.flync_model import FlyncBaseModel
from typing import Optional, Literal


class NPduContainer(FlyncBaseModel):
    """
    Represents an Ethernet N-PDU container configuration.

    This model defines the metadata for an N-PDU container used in Ethernet-based
    communication for PDU transport. It specifies identification,
    transmission direction, VLAN configuration, and optional timing behavior.

    **Parameters**:
        - **name** (str | None): Optional name of the N-PDU container. If not provided, the container may be referenced solely by its identifier.
        - **id** (int): Unique identifier of the N-PDU container.
        - **pdu_rx** (bool | None): Indicates whether the N-PDU container is configured for reception.
        - **pdu_tx** (bool | None): Indicates whether the N-PDU container is configured for transmission.
        - **vlan_id** (int): VLAN identifier used for Ethernet communication. A value of `0` indicates that VLAN tagging is not applied.
        - **cycle_time** (int | None): Optional cyclic transmission period, typically expressed in milliseconds. If `None`, the container is transmitted event-driven.
    """

    name: Optional[str] = pydantic.Field(default=None)
    id: int
    pdu_rx: Optional[bool] = pydantic.Field(default=False)
    pdu_tx: Optional[bool] = pydantic.Field(default=False)
    vlan_id: int = pydantic.Field(default=0)
    cycle_time: Optional[int] = pydantic.Field(default=None)
    deployment_type: Literal["npdu_ethernet"] = pydantic.Field(default="npdu_ethernet")
