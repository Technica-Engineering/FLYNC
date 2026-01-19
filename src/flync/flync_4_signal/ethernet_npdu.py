from pydantic import Field
from flync.flync_model import FlyncBaseModel
from typing import Literal
from flync.datatypes.ipaddress import IPv4Address, IPv6Address


class NPduContainerTransmitterDeployment(FlyncBaseModel):
    """
    Represents an Ethernet N-PDU container transmitter deployment for an
    ECU socket.

    This model defines how an ECU transmits an Ethernet N-PDU container over a
    network socket, including the destination address and port configuration.
    It is used to bind an N-PDU container to a specific Ethernet communication
    endpoint for transmission.

    **Parameters**:
        - **deployment_type** (Literal["npdu_ethernet"]): Literal identifier
            specifying an Ethernet N-PDU deployment.
        - **type** (Literal["transmitter"]): Specifies that this deployment
            instance is used for transmission.
        - **rx_address** (:class:`~flync.datatypes.IPv4Address` |
            :class:`~flync.datatypes.IPv6Address`):
            Destination IP address to which the N-PDU container is transmitted.
            It may be Unicast or Multicast.
        - **rx_port** (int): Destination UDP port used for transmitting the
            N-PDU container.
        - **container_id** (int): Reference identifier of the configured
            container PDU being transmitted.
    """

    deployment_type: Literal["npdu_ethernet"] = Field(default="npdu_ethernet")
    type: Literal["transmitter"] = "transmitter"
    rx_address: IPv4Address | IPv6Address
    rx_port: int
    container_id: int  # Reference to the configured container PDU


class NPduContainerReceiverDeployment(FlyncBaseModel):
    """
    Represents an Ethernet N-PDU container receiver deployment for an
    ECU socket.

    This model defines how an ECU receives an Ethernet N-PDU container over a
    network socket, including the source address and port configuration.
    It is used to bind an N-PDU container to a specific Ethernet communication
    endpoint for reception.

    **Parameters**:
        - **deployment_type** (Literal["npdu_ethernet"]): Literal identifier
            specifying an Ethernet N-PDU deployment.
        - **type** (Literal["receiver"]): Specifies that this deployment
            instance is used for reception.
        - **tx_address** (:class:`~flync.datatypes.IPv4Address` |
            :class:`~flync.datatypes.IPv6Address`):
            Source IP address from which the N-PDU container is received.
        - **tx_port** (int): Source UDP port from which the N-PDU container
            is received.
        - **container_id** (int): Reference identifier of the configured
            N-PDU container being received.
        - **deployment_type** (Literal["npdu_ethernet"]):
            Literal identifier specifying an Ethernet N-PDU deployment.
        - **type** (Literal["receiver"]): Specifies that this deployment
            instance is used for reception.
        - **tx_address** (:class:`~flync.datatypes.IPv4Address` |
            :class:`~flync.datatypes.IPv6Address`):
            Source IP address from which the N-PDU container is received.
        - **tx_port** (int): Source UDP port from which the N-PDU container
            is received.
        - **container_id** (int): Reference identifier of the configured
            N-PDU container being received.
    """

    deployment_type: Literal["npdu_ethernet"] = Field(default="npdu_ethernet")
    type: Literal["receiver"] = "receiver"
    tx_address: IPv4Address | IPv6Address
    tx_port: int
    container_id: int  # Reference to the configured container PDU
