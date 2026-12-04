"""
The LIN branch of the system topology: which LIN ports sit on which LIN bus, stored in ``topology/lin_topology.flync.yaml``.

What CAN and LIN wiring share, and the checks both run, is in :mod:`~flync.model.flync_4_topology.bus_topology`.
"""

from collections.abc import Mapping
from typing import ClassVar, List, Literal, Optional

from pydantic import Field

from flync.core.base_models import FLYNCBaseModel
from flync.model.flync_4_bus.lin_bus import LINBus
from flync.model.flync_4_ecu.lin_port import LINPort
from flync.model.flync_4_ecu.port import ECUPort
from flync.model.flync_4_topology.bus_topology import BusConnection, BusNode


class LINBusNode(BusNode):
    """
    One LIN port on a LIN bus.

    Its master or slave role is not declared here: it follows from the interface running on the port, and is available as :attr:`role`.

    Parameters
    ----------
    ecu_port_name : str
        Name of the LIN port on the bus (alias: ``ecu_port``).
    """

    _ecu_port: Optional[LINPort] = None

    @property
    def ecu_port(self) -> Optional[LINPort]:
        """The port this node names, available once the connection has been bound."""

        return self._ecu_port

    @property
    def role(self) -> Optional[Literal["master", "slave"]]:
        """The node's part on the bus, mirroring the interface running on its port; ``None`` while unbound or without an interface."""

        return self._ecu_port.role if self._ecu_port is not None else None


class LINBusConnection(BusConnection):
    """
    The LIN ports on one LIN bus.

    Parameters
    ----------
    type : Literal["lin_bus"]
        The type of the connection. Defaults to ``"lin_bus"``.
    id : str
        Name of the LIN bus, as declared under ``communication/channels/lin/``.
    nodes : list of :class:`LINBusNode`
        The LIN ports on the bus.
    """

    KIND: ClassVar[str] = "LIN"

    type: Literal["lin_bus"] = Field(default="lin_bus")
    nodes: List[LINBusNode] = Field()

    _bus: Optional[LINBus] = None

    def bind(self, ports_by_name: Mapping[str, ECUPort]) -> None:
        """Resolve every node's ``ecu_port`` against the ports of all ECUs, and point each port back at this connection."""

        for node in self.nodes:
            port = self._find_port(node, ports_by_name)
            if not isinstance(port, LINPort):
                raise self._wrong_kind(port)
            node._ecu_port = port
            port._bus_connection = self

    @property
    def master(self) -> Optional[LINBusNode]:
        """The node whose port runs the LIN master interface, if any."""

        return next((node for node in self.nodes if node.role == "master"), None)

    @property
    def slaves(self) -> List[LINBusNode]:
        """Every node whose port runs a LIN slave interface."""

        return [node for node in self.nodes if node.role == "slave"]


class LINTopology(FLYNCBaseModel):
    """
    The system-wide LIN wiring: which LIN ports sit on which LIN bus.

    Stored in ``topology/lin_topology.flync.yaml``.

    Parameters
    ----------
    connections : list of :class:`LINBusConnection`
        One connection per LIN bus.
    """

    connections: List[LINBusConnection] = Field(default_factory=list)
