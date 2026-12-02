"""
This package provides topology models for FLYNC
"""

from .bus_topology import BusAttachmentPoint, BusTopology, CANBusTopology, LINBusTopology
from .ethernet_multidrop import EthernetMultidropConnection, EthernetMultidropNode, PLCACycle
from .ethernet_topology import (
    ECUPortToSwitchPortConnection,
    EthernetPointToPointConnection,
    EthernetTopology,
    FLYNCTopology,
    SwitchPortToSwitchPortConnection,
)

#: Former name of :class:`EthernetPointToPointConnection`.
ExternalConnection = EthernetPointToPointConnection

KEY = "TOP"
__all__ = [
    "BusAttachmentPoint",
    "BusTopology",
    "CANBusTopology",
    "ECUPortToSwitchPortConnection",
    "EthernetPointToPointConnection",
    "EthernetMultidropConnection",
    "EthernetMultidropNode",
    "ExternalConnection",
    "EthernetTopology",
    "FLYNCTopology",
    "LINBusTopology",
    "PLCACycle",
    "SwitchPortToSwitchPortConnection",
]
