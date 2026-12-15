"""
This package provides topology models for FLYNC
"""

from .bus_topology import BusConnection, BusNode
from .can_topology import CANBusConnection, CANBusNode, CANTopology
from .ethernet_multidrop import EthernetMultidropConnection, EthernetMultidropNode, PLCACycle
from .ethernet_topology import EthernetPointToPointConnection, EthernetTopology
from .flexray_topology import FlexRayClusterConnection, FlexRayClusterNode, FlexRayTopology
from .flync_topology import FLYNCTopology
from .lin_topology import LINBusConnection, LINBusNode, LINTopology

#: Former name of :class:`EthernetPointToPointConnection`.
ExternalConnection = EthernetPointToPointConnection

KEY = "TOP"
__all__ = [
    "BusConnection",
    "BusNode",
    "CANBusConnection",
    "CANBusNode",
    "CANTopology",
    "EthernetPointToPointConnection",
    "EthernetMultidropConnection",
    "EthernetMultidropNode",
    "ExternalConnection",
    "EthernetTopology",
    "FlexRayClusterConnection",
    "FlexRayClusterNode",
    "FlexRayTopology",
    "FLYNCTopology",
    "LINBusConnection",
    "LINBusNode",
    "LINTopology",
    "PLCACycle",
]
