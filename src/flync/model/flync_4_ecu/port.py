"""Base classes for all ECU ports and their transceivers in FLYNC."""

from __future__ import annotations

from typing import TYPE_CHECKING, Optional

from pydantic import Field

from flync.core.base_models import FLYNCBaseModel

if TYPE_CHECKING:
    from flync.model.flync_4_ecu.ecu import ECU


class ECUPort(FLYNCBaseModel):
    """
    Base class for all physical ports of an ECU (Ethernet, CAN, LIN).

    A port is the hardware an interface of a controller runs on. It is joined to its interface by an ``ecu_port_to_controller_interface``
    connection in the ECU's internal topology; the kind of the port has to match the kind of the interface. Each kind lives in its own list
    on the ECU, but a port name is unique among all the ports of the ECU, whatever their kind.

    Parameters
    ----------
    name : str
        Name of the port. Unique among all the ports of one ECU.

    Private Attributes
    ------------------
    _ecu :
        The ECU this port belongs to. Set when the ECU is built.
    """

    name: str = Field(min_length=1)
    _ecu: Optional[ECU] = None

    @property
    def ecu(self) -> Optional[ECU]:
        return self._ecu

    @property
    def qualified_name(self) -> str:
        """``<ecu>:<port>`` for messages, or just the port name while the port is not yet bound to its ECU."""
        return f"{self._ecu.name}:{self.name}" if self._ecu is not None else self.name


class Transceiver(FLYNCBaseModel):
    """
    Base class for the transceiver of a bus port (CAN, LIN).

    Each kind of transceiver narrows ``max_baud_rate`` to the rates it supports.

    Parameters
    ----------
    max_baud_rate : int
        Highest bit rate in bits/s the transceiver supports.
    """

    max_baud_rate: int
