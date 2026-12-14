"""Base class for all controller interfaces in FLYNC."""

from typing import Optional

from pydantic import Field

from flync.core.base_models import FLYNCBaseModel


class BusInterfaceMixin:
    """
    Mixin of the CAN, LIN, and FlexRay interfaces: the bus (or FlexRay cluster) an interface is on.

    The bus is the one the system topology wires the interface's port to (``topology/can_topology.flync.yaml``,
    ``topology/lin_topology.flync.yaml``, ``topology/flexray_topology.flync.yaml``), set while the system is validated. It is ``None``
    before that, and on an interface that is not part of a system.
    """

    _bus_ref: Optional[str]

    @property
    def bus_ref(self) -> Optional[str]:
        """Name of the bus this interface is on; ``None`` until the system is validated."""

        return self._bus_ref

    @property
    def bus(self) -> str:
        """The name of the bus this interface is on; for code that runs once the system is validated, when every interface has one."""

        if self.bus_ref is None:
            raise RuntimeError(f"Interface {getattr(self, 'name', '?')!r} has no bus yet: its system has not been validated.")
        return self.bus_ref


class ControllerInterface(FLYNCBaseModel):
    """
    Base class for all controller interfaces (Ethernet, CAN, LIN).

    Subclasses must declare ``name`` with an appropriate :class:`~flync.core.annotations.Implied`
    strategy (``FOLDER_NAME`` for Ethernet, ``FILE_NAME`` for the bus interfaces).

    Parameters
    ----------
    name : str
        Name of the interface, implied from its file or folder name on disk.
    """

    name: str = Field(min_length=1)
