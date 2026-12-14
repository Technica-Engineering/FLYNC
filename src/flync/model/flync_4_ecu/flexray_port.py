"""Defines the FlexRay port model and its transceiver configuration for FLYNC."""

from __future__ import annotations

from typing import TYPE_CHECKING, Literal, Optional

from pydantic import Field

from flync.model.flync_4_bus.flexray_cluster import FlexRayChannelName
from flync.model.flync_4_ecu.port import ECUPort, Transceiver

if TYPE_CHECKING:
    from flync.model.flync_4_ecu.flexray_interface import FlexRayInterface
    from flync.model.flync_4_topology.flexray_topology import FlexRayClusterConnection


class FlexRayTransceiver(Transceiver):
    """
    FlexRay bus driver (transceiver) of one channel.

    Parameters
    ----------
    max_baud_rate : Literal[2500000, 5000000, 10000000], optional
        Highest bit rate in bits/s the bus driver supports. Defaults to 10 000 000, the FlexRay maximum.
    """

    max_baud_rate: Literal[2_500_000, 5_000_000, 10_000_000] = Field(default=10_000_000)


class FlexRayPort(ECUPort):
    """
    Physical FlexRay port of an ECU: one channel of a FlexRay controller and its bus driver.

    One of the kinds of :class:`~flync.model.flync_4_ecu.port.ECUPort`. A FlexRay node attaches to a channel through a port of its own,
    so a node on both channels has two ports, one per channel (FIBEX: one ``CONNECTOR`` per ``CHANNEL``). A
    :class:`~flync.model.flync_4_ecu.flexray_interface.FlexRayInterface` runs on its ports through ``ecu_port_to_controller_interface``
    connections in the ECU's internal topology. A ``flexray_cluster`` connection of the system topology
    (``topology/flexray_topology.flync.yaml``) puts the port on its cluster, on the channel the port declares.

    Parameters
    ----------
    name : str
        Name of the FlexRay port. Unique among all the ports of one ECU.

    channel : :class:`~flync.model.flync_4_bus.flexray_cluster.FlexRayChannelName`
        Channel of the cluster this port is attached to: ``"A"`` or ``"B"``.

    transceiver : :class:`FlexRayTransceiver`, optional
        The port's bus driver. Defaults to one supporting 10 000 000 bits/s.

    Private Attributes
    ------------------
    _ecu :
        The ECU this port belongs to. Set when the ECU is built.
    _interface :
        The FlexRay interface connected to this port, if any. Set when the ECU is built.
    _bus_connection :
        The connection of the system topology that puts this port on a cluster, if any. Set when the system is built.
    """

    channel: FlexRayChannelName = Field()
    transceiver: FlexRayTransceiver = Field(default_factory=FlexRayTransceiver)
    _interface: Optional[FlexRayInterface] = None
    _bus_connection: Optional[FlexRayClusterConnection] = None

    @property
    def bus_name(self) -> Optional[str]:
        """
        Name of the FlexRay cluster this port is on.

        Read from the system topology that wires the port; ``None`` when no connection puts it on a cluster.
        """

        return self._bus_connection.id if self._bus_connection is not None else None
