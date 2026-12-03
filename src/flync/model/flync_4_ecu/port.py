"""Base class for all ECU ports in FLYNC."""

from __future__ import annotations

from typing import TYPE_CHECKING, Optional

from pydantic import Field

from flync.core.base_models import FLYNCBaseModel

if TYPE_CHECKING:
    from flync.model.flync_4_ecu.ecu import ECU


class ECUPort(FLYNCBaseModel):
    """
    Base class for the physical ports of an ECU.

    A port is the hardware an interface of a controller runs on. It is joined to its interface by an ``ecu_port_to_controller_interface``
    connection in the ECU's internal topology. The only kind of port is :class:`~flync.model.flync_4_ecu.ethernet_port.EthernetPort`.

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
