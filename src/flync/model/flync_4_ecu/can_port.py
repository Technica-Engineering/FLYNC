"""Defines the CAN port model and its transceiver configurations for FLYNC."""

from __future__ import annotations

from typing import TYPE_CHECKING, Literal, Optional

from pydantic import Field

from flync.model.flync_4_ecu.port import ECUPort, Transceiver

if TYPE_CHECKING:
    from flync.model.flync_4_ecu.can_interface import CANInterface
    from flync.model.flync_4_topology.can_topology import CANBusConnection


class CANTransceiver(Transceiver):
    """
    Classic CAN transceiver, ISO 11898-2.

    Parameters
    ----------
    type : Literal["can"]
        Transceiver type. Defaults to ``"can"``.

    max_baud_rate : Literal[500000, 1000000], optional
        Highest bit rate in bits/s the transceiver supports. Defaults to 1 000 000.
    """

    type: Literal["can"] = Field(default="can")
    max_baud_rate: Literal[500_000, 1_000_000] = Field(default=1_000_000)


class CANFDTransceiver(Transceiver):
    """
    CAN FD transceiver, ISO 11898-2:2016.

    Parameters
    ----------
    type : Literal["can_fd"]
        Transceiver type. Defaults to ``"can_fd"``.

    max_baud_rate : Literal[2000000, 4000000, 5000000, 8000000], optional
        Highest data-phase bit rate in bits/s the transceiver supports. Defaults to 2 000 000.
    """

    type: Literal["can_fd"] = Field(default="can_fd")
    max_baud_rate: Literal[2_000_000, 4_000_000, 5_000_000, 8_000_000] = Field(default=2_000_000)


class CANPort(ECUPort):
    """
    Physical CAN port of an ECU and its transceiver.

    One of the kinds of :class:`~flync.model.flync_4_ecu.port.ECUPort`, next to
    :class:`~flync.model.flync_4_ecu.ethernet_port.EthernetPort` and :class:`~flync.model.flync_4_ecu.lin_port.LINPort`. A
    :class:`~flync.model.flync_4_ecu.can_interface.CANInterface` runs on it through an ``ecu_port_to_controller_interface`` connection in
    the ECU's internal topology, which only accepts a CAN interface for a CAN port. A ``can_bus`` connection of the system topology
    (``topology/can_topology.flync.yaml``) puts the port on its bus, and the interface running on it takes that bus as its ``bus_ref``. There is
    no master/slave role: CAN nodes are peers that arbitrate for the bus.

    Parameters
    ----------
    name : str
        Name of the CAN port. Unique among all the ports of one ECU.

    transceiver : :class:`CANTransceiver` or :class:`CANFDTransceiver`
        The port's transceiver, selected by its ``type``.

    Private Attributes
    ------------------
    _ecu :
        The ECU this port belongs to. Set when the ECU is built.
    _interface :
        The CAN interface connected to this port, if any. Set when the ECU is built.
    _bus_connection :
        The connection of the system topology that puts this port on a bus, if any. Set when the system is built.
    """

    transceiver: CANTransceiver | CANFDTransceiver = Field(discriminator="type")
    _interface: Optional[CANInterface] = None
    _bus_connection: Optional[CANBusConnection] = None

    @property
    def bus_name(self) -> Optional[str]:
        """
        Name of the CAN bus this port is on.

        Read from the system topology that wires the port; ``None`` when no connection puts it on a bus.
        """

        return self._bus_connection.id if self._bus_connection is not None else None

    @property
    def is_fd_capable(self) -> bool:
        """Whether the transceiver supports CAN FD."""

        return isinstance(self.transceiver, CANFDTransceiver)
