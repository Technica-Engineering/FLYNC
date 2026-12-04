"""Defines the LIN port model and its transceiver configuration for FLYNC."""

from __future__ import annotations

from typing import TYPE_CHECKING, Literal, Optional

from pydantic import Field

from flync.model.flync_4_ecu.port import ECUPort, Transceiver

if TYPE_CHECKING:
    from flync.model.flync_4_ecu.lin_interface import LINMasterInterface, LINSlaveInterface
    from flync.model.flync_4_topology.lin_topology import LINBusConnection


class LINTransceiver(Transceiver):
    """
    LIN transceiver, ISO 17987-4.

    Parameters
    ----------
    max_baud_rate : Literal[10400, 20000], optional
        Highest bit rate in bits/s the transceiver supports. Defaults to 20 000, the LIN maximum.
    """

    max_baud_rate: Literal[10_400, 20_000] = Field(default=20_000)


class LINPort(ECUPort):
    """
    Physical LIN port of an ECU and its transceiver.

    One of the kinds of :class:`~flync.model.flync_4_ecu.port.ECUPort`, next to :class:`~flync.model.flync_4_ecu.ethernet_port.EthernetPort` and
    :class:`~flync.model.flync_4_ecu.can_port.CANPort`. A LIN master or slave interface runs on it through an
    ``ecu_port_to_controller_interface`` connection in the ECU's internal topology, which only accepts a LIN interface for a LIN port. A
    ``lin_bus`` connection of the system topology (``topology/lin_topology.flync.yaml``) puts the port on its bus, and the
    interface running on it takes that bus as its ``bus_ref``. The port's master or slave role is not declared here: it follows from the
    kind of interface that is connected to the port, and is available as :attr:`role`.

    Parameters
    ----------
    name : str
        Name of the LIN port. Unique among all the ports of one ECU.

    transceiver : :class:`LINTransceiver`, optional
        The port's transceiver. Defaults to one supporting 20 000 bits/s.

    Private Attributes
    ------------------
    _ecu :
        The ECU this port belongs to. Set when the ECU is built.
    _interface :
        The LIN interface connected to this port, if any. Set when the ECU is built.
    _bus_connection :
        The connection of the system topology that puts this port on a bus, if any. Set when the system is built.
    """

    transceiver: LINTransceiver = Field(default_factory=LINTransceiver)
    _interface: Optional[LINMasterInterface | LINSlaveInterface] = None
    _bus_connection: Optional[LINBusConnection] = None

    @property
    def bus_name(self) -> Optional[str]:
        """
        Name of the LIN bus this port is on.

        Read from the system topology that wires the port; ``None`` when no connection puts it on a bus.
        """

        return self._bus_connection.id if self._bus_connection is not None else None

    @property
    def role(self) -> Optional[Literal["master", "slave"]]:
        """The port's part on the bus, mirroring the interface connected to it; ``None`` while no interface is."""

        return self._interface.node_type if self._interface is not None else None
