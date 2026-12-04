"""
The CAN branch of the system topology: which CAN ports sit on which CAN bus, stored in ``topology/can_topology.flync.yaml``.

What CAN and LIN wiring share, and the checks both run, is in :mod:`~flync.model.flync_4_topology.bus_topology`.
"""

from collections.abc import Mapping
from typing import ClassVar, List, Literal, Optional

from pydantic import Field

from flync.core.base_models import FLYNCBaseModel
from flync.model.flync_4_bus.can_bus import CANBus
from flync.model.flync_4_ecu.can_port import CANPort
from flync.model.flync_4_ecu.port import ECUPort
from flync.model.flync_4_topology.bus_topology import BusConnection, BusNode


class CANBusNode(BusNode):
    """
    One CAN port on a CAN bus.

    Parameters
    ----------
    ecu_port_name : str
        Name of the CAN port on the bus (alias: ``ecu_port``).
    """

    _ecu_port: Optional[CANPort] = None

    @property
    def ecu_port(self) -> Optional[CANPort]:
        """The port this node names, available once the connection has been bound."""

        return self._ecu_port


class CANBusConnection(BusConnection):
    """
    The CAN ports on one CAN bus.

    Parameters
    ----------
    type : Literal["can_bus"]
        The type of the connection. Defaults to ``"can_bus"``.
    id : str
        Name of the CAN bus, as declared under ``communication/channels/can/``.
    nodes : list of :class:`CANBusNode`
        The CAN ports on the bus.
    """

    KIND: ClassVar[str] = "CAN"

    type: Literal["can_bus"] = Field(default="can_bus")
    nodes: List[CANBusNode] = Field()

    _bus: Optional[CANBus] = None

    def bind(self, ports_by_name: Mapping[str, ECUPort]) -> None:
        """Resolve every node's ``ecu_port`` against the ports of all ECUs, and point each port back at this connection."""

        for node in self.nodes:
            port = self._find_port(node, ports_by_name)
            if not isinstance(port, CANPort):
                raise self._wrong_kind(port)
            node._ecu_port = port
            port._bus_connection = self


class CANTopology(FLYNCBaseModel):
    """
    The system-wide CAN wiring: which CAN ports sit on which CAN bus.

    Stored in ``topology/can_topology.flync.yaml``.

    Parameters
    ----------
    connections : list of :class:`CANBusConnection`
        One connection per CAN bus.
    """

    connections: List[CANBusConnection] = Field(default_factory=list)
