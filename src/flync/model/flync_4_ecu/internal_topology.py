"""Defines the internal connection types between ECU components such as ECU ports, switch ports, and controller interfaces."""

from __future__ import annotations

from collections.abc import Sequence
from typing import TYPE_CHECKING, Annotated, Callable, List, Literal, Optional, cast

from pydantic import Field, RootModel

from flync.core.annotations.reference import Reference
from flync.core.base_models.base_model import FLYNCBaseModel
from flync.core.utils.exceptions import Category, err_major
from flync.core.validators.connection_compatibility import (
    validate_cbs_idleslopes_fit_portspeed,
    validate_compulsory_mii_config_compatibility,
    validate_gptp,
    validate_htb,
    validate_macsec,
    validate_mii_lite_duplex,
    validate_optional_mii_config_compatibility,
    validate_switch_port_mdi_speed,
)
from flync.model.flync_4_ecu.can_interface import CANInterface
from flync.model.flync_4_ecu.can_port import CANPort
from flync.model.flync_4_ecu.controller import Controller, EthernetInterface
from flync.model.flync_4_ecu.controller_interface import ControllerInterface
from flync.model.flync_4_ecu.ethernet_port import EthernetPort
from flync.model.flync_4_ecu.flexray_interface import FlexRayInterface
from flync.model.flync_4_ecu.flexray_port import FlexRayPort
from flync.model.flync_4_ecu.lin_interface import LINMasterInterface, LINSlaveInterface
from flync.model.flync_4_ecu.lin_port import LINPort
from flync.model.flync_4_ecu.port import ECUPort
from flync.model.flync_4_ecu.switch import Switch, SwitchPort

if TYPE_CHECKING:
    from flync.model.flync_4_ecu.compute_node import ComputeNode
    from flync.model.flync_4_ecu.ecu import ECU


#: The non-Ethernet port classes and the bus kind they stand for, most specific first.
_PORT_KINDS: tuple[tuple[type[ECUPort], str], ...] = ((CANPort, "CAN"), (LINPort, "LIN"), (FlexRayPort, "FlexRay"))

#: The ``Controller`` collection that holds the interfaces of each bus kind, by kind. Ethernet interfaces use ``get_interfaces()``.
_INTERFACE_COLLECTIONS: dict[str, str] = {"CAN": "can_interfaces", "LIN": "lin_interfaces", "FlexRay": "flexray_interfaces"}


class InternalConnection(FLYNCBaseModel):
    """
    Represents a base internal connection between two ECU components.

    Parameters
    ----------
    type : str
        The type of the connection.

    id : str
        Unique identifier for the connection.

    Private Attributes
    ------------------
    _ecu : :class:`~flync.model.flync_4_ecu.ecu.ECU`
        The ECU object to which this connection belongs.
        Managed internally.
    """

    type: str = Field()
    id: str = Field(min_length=1)
    _ecu: Optional[ECU] = None

    @property
    def ecu(self) -> Optional[ECU]:
        return self._ecu

    def bind(self, switches: Sequence[Switch], controllers: Sequence[Controller | ComputeNode], ports: Sequence[EthernetPort]) -> None:
        """Resolve all component references and wire connected-component back-refs. Called by ECU after all components are loaded."""

    def validate_compatibility(self) -> None:
        """Run compatibility checks on the already-bound components. Called by ECU after bind()."""


class ECUPortToXConnection(InternalConnection):
    """
    Base class for connections from an ECU port to another ECU component.

    Parameters
    ----------
    ecu_port_name : str
        Name of the ECU port (alias: ``ecu_port``).

    Private Attributes
    ------------------
    _ecu_port : :class:`~flync.model.flync_4_ecu.ethernet_port.EthernetPort`
        Internal reference to the actual ECU port object.
        Managed privately.
    """

    ecu_port_name: Annotated[str, Reference(source="_ecu_port")] = Field(alias="ecu_port")
    _ecu_port: Optional[EthernetPort] = None

    @property
    def ecu_port(self) -> EthernetPort:
        if self._ecu_port is None:
            raise AttributeError(f"Connection '{self.id}' has no resolved ECU port yet. Bind the connection before accessing 'ecu_port'.")
        return self._ecu_port

    def resolve_ecu_port(self, ports: Sequence[EthernetPort]) -> None:
        self._ecu_port = cast(EthernetPort, _find_ecu_port(self.ecu_port_name, self.id, ports))


class SwitchPortToXConnection(InternalConnection):
    """
    Base class for connections from an ECU switch port to another component.

    Parameters
    ----------
    switch_port_name : str
        Name of the ECU switch port (alias: ``switch_port``).

    switch_name : str, optional
        Name of the parent switch that owns ``switch_port`` (alias: ``switch``). Required only
        when the switch-port name alone is ambiguous within the ECU (i.e. more than one of the
        ECU's switches defines a port with the same name). When omitted, the resolver scans all
        switches in the ECU and raises if the reference is ambiguous.

    Private Attributes
    ------------------
    _switch_port : :class:`~flync.model.flync_4_ecu.switch.SwitchPort`
        Internal reference to the actual switch port object.
        Managed privately.

    _switch : :class:`~flync.model.flync_4_ecu.switch.Switch`
        Internal reference to the parent switch of ``_switch_port``.
        Managed privately.
    """

    switch_port_name: Annotated[str, Reference(source="_switch_port")] = Field(alias="switch_port")
    switch_name: Annotated[Optional[str], Reference(source="_switch")] = Field(default=None, alias="switch")
    _switch_port: Optional[SwitchPort] = None
    _switch: Optional[Switch] = None

    @property
    def switch_port(self) -> SwitchPort:
        if self._switch_port is None:
            raise AttributeError(f"Connection '{self.id}' has no resolved switch port yet. Bind the connection before accessing 'switch_port'.")
        return self._switch_port

    @property
    def switch(self) -> Switch:
        if self._switch is None:
            raise AttributeError(f"Connection '{self.id}' has no resolved switch yet. Bind the connection before accessing 'switch'.")
        return self._switch

    def get_switch_port_refs(self) -> List[SwitchPort]:
        """All switch ports this connection occupies - one, unless the connection joins two switch ports."""
        return [self.switch_port]

    @staticmethod
    def _find_switch_port(port_name: str, switch_name: Optional[str], switches: Sequence[Switch], connection_id: str) -> SwitchPort:
        """Locate a switch port by name within the ECU's switches, with optional scoping to a named switch.

        Raises:
            err_major: The named switch does not exist in the ECU.
            err_major: The port name is ambiguous across multiple switches and no switch was specified.
            err_major: No matching switch port was found.
        """
        if switch_name is not None:
            switch = next((s for s in switches if s.name == switch_name), None)
            if switch is None:
                raise err_major(
                    f"Switch '{switch_name}' referenced in connection '{connection_id}' was not found in the current ECU.",
                    category=Category.REFERENCE,
                    error_number="073",
                )
            port = next((p for p in switch.ports if p.name == port_name), None)
        else:
            matches = [p for s in switches for p in s.ports if p.name == port_name]
            if len(matches) > 1:
                owners = [p.get_switch().name for p in matches]
                raise err_major(
                    f"Switch port '{port_name}' referenced in connection '{connection_id}' is ambiguous — "
                    f"multiple switches ({', '.join(owners)}) in the same ECU define a port with this name. "
                    f"Add an explicit 'switch:' reference (e.g. switch: {owners[0]}) to the connection to disambiguate. "
                    f"Switch port names are only unique within a single switch.",
                    category=Category.UNIQUENESS,
                    error_number="074",
                )
            port = matches[0] if matches else None
        if port is None:
            raise err_major(
                f"Switch port '{port_name}' referenced in connection '{connection_id}' was not found or was not validated",
                category=Category.REFERENCE,
                error_number="075",
            )
        return port

    def resolve_switch_port(self, switches: Sequence[Switch]) -> None:
        self._switch_port = self._find_switch_port(self.switch_port_name, self.switch_name, switches, self.id)
        self._switch = self._switch_port.switch


def _find_ecu_port(port_name: str, connection_id: str, ports: Sequence[ECUPort]) -> ECUPort:
    """Locate an ECU port by name among ``ports``, raising ``err_major`` when there is none."""
    port = next((p for p in ports if p.name == port_name), None)
    if port is None:
        raise err_major(
            f"ECU port '{port_name}' referenced in connection '{connection_id}' was not found or was not validated",
            category=Category.REFERENCE,
            error_number="072",
        )
    return port


def _find_interface(
    iface_name: str,
    controller_name: Optional[str],
    controllers: Sequence[Controller | ComputeNode],
    connection_id: str,
    interfaces_of: Callable[[Controller | ComputeNode], Sequence[ControllerInterface]],
) -> tuple[ControllerInterface, Controller | ComputeNode]:
    """
    Locate a controller interface by name among the ones ``interfaces_of`` yields for each controller, with optional scoping to one controller.

    Raises:
        err_major: The named controller does not exist in the ECU.
        err_major: The interface name is ambiguous across multiple controllers and no controller was specified.
        err_major: No matching controller interface was found.
    """
    if controller_name is not None:
        ctrl = next((c for c in controllers if c.name == controller_name), None)
        if ctrl is None:
            raise err_major(
                f"Controller '{controller_name}' referenced in connection '{connection_id}' was not found in the current ECU.",
                category=Category.REFERENCE,
                error_number="076",
            )
        iface = next((i for i in interfaces_of(ctrl) if i.name == iface_name), None)
    else:
        matches = [(i, c) for c in controllers for i in interfaces_of(c) if i.name == iface_name]
        if len(matches) > 1:
            owners = [c.name for _, c in matches]
            raise err_major(
                f"Controller interface '{iface_name}' referenced in connection '{connection_id}' is ambiguous — "
                f"multiple controllers ({', '.join(owners)}) in the same ECU define an interface with this name. "
                f"Add an explicit 'controller:' reference (e.g. controller: {owners[0]}) to the connection to disambiguate. "
                f"Controller interface names are only unique within a single controller.",
                category=Category.UNIQUENESS,
                error_number="077",
            )
        iface, ctrl = matches[0] if matches else (None, None)
    if iface is None or ctrl is None:
        raise err_major(
            f"Controller interface '{iface_name}' referenced in connection '{connection_id}' was not found or was not validated",
            category=Category.REFERENCE,
            error_number="078",
        )
    return iface, ctrl


def _wire_port(port: ECUPort, iface: ControllerInterface) -> None:
    """Wire the connected-component back-references between ``port`` and the ``iface`` of the same kind that runs on it."""
    if isinstance(port, EthernetPort):
        ethernet_iface = cast(EthernetInterface, iface)
        if not any(c.name == ethernet_iface.name for c in port._connected_components):
            port._connected_components.append(ethernet_iface)
        ethernet_iface._connected_component.append(port)
    elif isinstance(port, CANPort):
        can_iface = cast(CANInterface, iface)
        can_iface._port, port._interface = port, can_iface
    elif isinstance(port, LINPort):
        lin_iface = cast(LINMasterInterface | LINSlaveInterface, iface)
        lin_iface._port, port._interface = port, lin_iface
    elif isinstance(port, FlexRayPort):
        flexray_iface = cast(FlexRayInterface, iface)
        if not any(bound is port for bound in flexray_iface._ports):
            flexray_iface._ports = [*flexray_iface._ports, port]
        port._interface = flexray_iface


class ControllerInterfaceToXConnection(InternalConnection):
    """
    Base class for connections from an controller interface to another component inside an ECU.

    Parameters
    ----------
    iface_name : str
        Name of the controller interface (alias: ``controller_interface``).

    controller_name : str, optional
        Name of the parent controller that owns ``controller_interface`` (alias: ``controller``).
        Required only when ``controller_interface`` alone is ambiguous within the ECU (i.e. more
        than one of the ECU's controllers defines an interface with the same name).

    Private Attributes
    ------------------
    _iface : :class:`~flync.model.flync_4_ecu.controller.ControllerInterface`
        Internal reference to the actual ControllerInterface object.
        Managed privately.

    _controller : :class:`~flync.model.flync_4_ecu.controller.Controller`
        Internal reference to the parent controller of ``_iface``.
        Managed privately.
    """

    iface_name: Annotated[str, Reference(source="_iface")] = Field(alias="controller_interface")
    controller_name: Annotated[Optional[str], Reference(source="_controller")] = Field(default=None, alias="controller")
    _iface: Optional[EthernetInterface] = None
    _controller: Optional[Controller | ComputeNode] = None

    @property
    def iface(self) -> EthernetInterface:
        if self._iface is None:
            raise AttributeError(f"Connection '{self.id}' has no resolved controller interface yet. Bind the connection before accessing 'iface'.")
        return self._iface

    @property
    def controller(self) -> Controller | ComputeNode:
        if self._controller is None:
            raise AttributeError(f"Connection '{self.id}' has no resolved controller yet. Bind the connection before accessing 'controller'.")
        return self._controller

    @staticmethod
    def _find_controller_interface(
        iface_name: str, controller_name: Optional[str], controllers: Sequence[Controller | ComputeNode], connection_id: str
    ) -> tuple[EthernetInterface, Controller | ComputeNode]:
        """Locate an Ethernet controller interface by name within the ECU's controllers, with optional scoping to a named controller.

        Raises:
            err_major: The named controller does not exist in the ECU.
            err_major: The interface name is ambiguous across multiple controllers and no controller was specified.
            err_major: No matching controller interface was found.
        """
        iface, controller = _find_interface(iface_name, controller_name, controllers, connection_id, lambda c: c.get_interfaces())
        return cast(EthernetInterface, iface), controller

    def resolve_controller_interface(self, controllers: Sequence[Controller | ComputeNode]) -> None:
        self._iface, self._controller = self._find_controller_interface(self.iface_name, self.controller_name, controllers, self.id)


class ECUPortToSwitchPort(ECUPortToXConnection, SwitchPortToXConnection):
    """
    Represents a connection from an ECU port to a switch port.

    Parameters
    ----------
    type : Literal["ecu_port_to_switch_port"]
        Type of the connection. Defaults to ``"ecu_port_to_switch_port"``.
    """

    type: Literal["ecu_port_to_switch_port"] = Field("ecu_port_to_switch_port")

    def bind(self, switches: Sequence[Switch], controllers: Sequence[Controller | ComputeNode], ports: Sequence[EthernetPort]) -> None:
        self.resolve_ecu_port(ports)
        self.resolve_switch_port(switches)
        if not any(c.name == self.switch_port.name for c in self.ecu_port._connected_components):
            self.ecu_port._connected_components.append(self.switch_port)
        self.switch_port._connected_component = self.ecu_port
        self.switch_port.copy_mdi_config_to_switch(self.ecu_port.mdi_config)

    def validate_compatibility(self) -> None:
        validate_optional_mii_config_compatibility(self.ecu_port, self.switch_port, self.id)
        validate_switch_port_mdi_speed(self.switch_port)
        validate_mii_lite_duplex("Switch Ports", self.switch_port, self.switch_port.mdi_config)
        if self.ecu_port.mdi_config and self.switch_port.traffic_classes:
            validate_cbs_idleslopes_fit_portspeed(
                self.switch_port.traffic_classes,
                self.ecu_port.mdi_config.speed,
            )


class ECUPortToControllerInterface(InternalConnection):
    """
    Represents a connection from an ECU port to the controller interface that runs on it.

    The port is an Ethernet, CAN, LIN, or FlexRay port, and the interface has to be of the same kind: an Ethernet port connects to an
    Ethernet interface, a CAN port to a CAN interface, a LIN port to a LIN master or slave interface, and a FlexRay port to a FlexRay
    interface. The interface is therefore looked up among the interfaces of the port's kind only, and an interface of another kind with that
    name is reported as a mismatch. A CAN, LIN, or FlexRay port serves exactly one interface. A CAN or LIN interface runs on exactly one port,
    a FlexRay interface on one port per channel (A, B); an Ethernet port may be connected to several components.

    Parameters
    ----------
    type : Literal["ecu_port_to_controller_interface"]
        Type of the connection.
        Defaults to ``"ecu_port_to_controller_interface"``.

    ecu_port_name : str
        Name of the ECU port (alias: ``ecu_port``). Port names are unique among all the ports of the ECU, whatever their kind.

    iface_name : str
        Name of the controller interface (alias: ``controller_interface``).

    controller_name : str, optional
        Name of the parent controller that owns ``controller_interface`` (alias: ``controller``).
        Required only when ``controller_interface`` alone is ambiguous within the ECU (i.e. more
        than one of the ECU's controllers defines an interface of that kind with the same name).

    Private Attributes
    ------------------
    _ecu_port : :class:`~flync.model.flync_4_ecu.port.ECUPort`
        Internal reference to the actual ECU port object.
        Managed privately.

    _iface : :class:`~flync.model.flync_4_ecu.controller_interface.ControllerInterface`
        Internal reference to the actual ControllerInterface object.
        Managed privately.

    _controller : :class:`~flync.model.flync_4_ecu.controller.Controller`
        Internal reference to the parent controller of ``_iface``.
        Managed privately.
    """

    type: Literal["ecu_port_to_controller_interface"] = Field("ecu_port_to_controller_interface")

    ecu_port_name: Annotated[str, Reference(source="_ecu_port")] = Field(alias="ecu_port")
    iface_name: Annotated[str, Reference(source="_iface")] = Field(alias="controller_interface")
    controller_name: Annotated[Optional[str], Reference(source="_controller")] = Field(default=None, alias="controller")
    _ecu_port: Optional[ECUPort] = None
    _iface: Optional[ControllerInterface] = None
    _controller: Optional[Controller | ComputeNode] = None

    @property
    def ecu_port(self) -> ECUPort:
        if self._ecu_port is None:
            raise AttributeError(f"Connection '{self.id}' has no resolved ECU port yet. Bind the connection before accessing 'ecu_port'.")
        return self._ecu_port

    @property
    def iface(self) -> ControllerInterface:
        if self._iface is None:
            raise AttributeError(f"Connection '{self.id}' has no resolved controller interface yet. Bind the connection before accessing 'iface'.")
        return self._iface

    @property
    def controller(self) -> Controller | ComputeNode:
        if self._controller is None:
            raise AttributeError(f"Connection '{self.id}' has no resolved controller yet. Bind the connection before accessing 'controller'.")
        return self._controller

    @staticmethod
    def _kind_of(port: ECUPort) -> str:
        """The bus kind of a port: ``"CAN"``, ``"LIN"``, ``"FlexRay"``, or ``"Ethernet"``."""
        for port_type, kind in _PORT_KINDS:
            if isinstance(port, port_type):
                return kind
        return "Ethernet"

    @staticmethod
    def _interfaces_of_kind(kind: str, controller: Controller | ComputeNode) -> Sequence[ControllerInterface]:
        """The interfaces of ``kind`` that ``controller`` declares."""
        collection = _INTERFACE_COLLECTIONS.get(kind)
        if collection is None:
            return controller.get_interfaces()
        return getattr(controller, collection, None) or []

    def _names_an_interface_of(self, kind: str, controllers: Sequence[Controller | ComputeNode]) -> bool:
        """Whether some controller (the named one, if the connection names one) declares an interface of ``kind`` called ``iface_name``."""
        return any(
            i.name == self.iface_name for c in controllers if self.controller_name in (None, c.name) for i in self._interfaces_of_kind(kind, c)
        )

    def bind(self, switches: Sequence[Switch], controllers: Sequence[Controller | ComputeNode], ports: Sequence[EthernetPort]) -> None:
        port = _find_ecu_port(self.ecu_port_name, self.id, self._candidate_ports(ports))
        kind = self._kind_of(port)
        self._reject_kind_mismatch(kind, port.name, controllers)
        iface, controller = _find_interface(self.iface_name, self.controller_name, controllers, self.id, lambda c: self._interfaces_of_kind(kind, c))
        self._ecu_port, self._iface, self._controller = port, iface, controller
        _wire_port(port, iface)

    def _candidate_ports(self, ports: Sequence[EthernetPort]) -> list[ECUPort]:
        """The ports of the ECU that ``ecu_port`` may name; Ethernet ports first, then those of the wired buses."""
        ecu = self._ecu
        if ecu is None:
            return list(ports)
        return [*ports, *(ecu.can_ports or []), *(ecu.lin_ports or []), *(ecu.flexray_ports or [])]

    def _reject_kind_mismatch(self, kind: str, port_name: str, controllers: Sequence[Controller | ComputeNode]) -> None:
        """Raise when no controller declares an interface of ``kind`` called ``iface_name``, but one declares that name for another kind."""
        if self._names_an_interface_of(kind, controllers):
            return
        for other in ("Ethernet", *_INTERFACE_COLLECTIONS):
            if other != kind and self._names_an_interface_of(other, controllers):
                raise err_major(
                    "Connection '{connection}' joins the {port_kind} port '{port}' to the interface '{iface}', which is a {iface_kind} "
                    "interface. A port only connects to an interface of its own kind.",
                    connection=self.id,
                    port_kind=kind,
                    port=port_name,
                    iface=self.iface_name,
                    iface_kind=other,
                    category=Category.COMPATIBILITY,
                    error_number="487",
                )

    def validate_compatibility(self) -> None:
        port, iface = self.ecu_port, self.iface
        if not isinstance(port, EthernetPort) or not isinstance(iface, EthernetInterface):
            return
        validate_optional_mii_config_compatibility(port, iface.interface_config, self.id)
        validate_mii_lite_duplex("Controller Interfaces", iface.interface_config, port.mdi_config)
        validate_htb(iface.interface_config, port.mdi_config.speed if port.mdi_config else None)


class SwitchPortToControllerInterface(SwitchPortToXConnection, ControllerInterfaceToXConnection):
    """
    Represents a connection from a switch port to a controller interface.

    Parameters
    ----------
    type : Literal["switch_port_to_controller_interface"]
        Type of the connection.
        Defaults to ``"switch_port_to_controller_interface"``.
    """

    type: Literal["switch_port_to_controller_interface"] = Field("switch_port_to_controller_interface")

    def bind(self, switches: Sequence[Switch], controllers: Sequence[Controller | ComputeNode], ports: Sequence[EthernetPort]) -> None:
        self.resolve_switch_port(switches)
        self.resolve_controller_interface(controllers)
        self.switch_port._connected_component = self.iface
        self.iface._connected_component.append(self.switch_port)

    def validate_compatibility(self) -> None:
        validate_compulsory_mii_config_compatibility(self.switch_port, self.iface.interface_config, self.id)
        mii_config = self.iface.interface_config.mii_config
        validate_htb(self.iface.interface_config, mii_config.speed if mii_config else None)
        validate_macsec(self.switch_port, self.iface.interface_config, self.id)
        validate_gptp(self.switch_port, self.iface.interface_config, self.id)


class SwitchPortToHostControllerInterface(SwitchPortToXConnection):
    """
    Represents the on-die connection between a switch's CPU port and an Ethernet interface of that same
    switch's own host controller.

    Unlike :class:`SwitchPortToControllerInterface`, this connection models an internal, on-die link — the
    switch and its host controller sit on the same die/package, so there is no PHY, MII, or cabling involved.
    No MII/MACsec/gPTP/HTB compatibility checks are performed for this connection type. The referenced
    interface must belong to the CPU port's own switch; it can never reference the host controller of a
    different switch.

    Parameters
    ----------
    type : Literal["switch_port_to_host_controller_interface"]
        Type of the connection. Defaults to ``"switch_port_to_host_controller_interface"``.

    host_controller_interface_name : str
        Name of the Ethernet interface on the switch's own host controller (alias: ``host_controller_interface``).

    Private Attributes
    ------------------
    _iface : :class:`~flync.model.flync_4_ecu.controller.EthernetInterface`
        Internal reference to the resolved host-controller interface.
        Managed privately.
    """

    type: Literal["switch_port_to_host_controller_interface"] = Field("switch_port_to_host_controller_interface")

    host_controller_interface_name: Annotated[str, Reference(source="_iface")] = Field(alias="host_controller_interface")
    _iface: Optional[EthernetInterface] = None

    @property
    def iface(self) -> EthernetInterface:
        if self._iface is None:
            raise AttributeError(
                f"Connection '{self.id}' has no resolved host controller interface yet. Bind the connection before accessing 'iface'."
            )
        return self._iface

    def bind(self, switches: Sequence[Switch], controllers: Sequence[Controller | ComputeNode], ports: Sequence[EthernetPort]) -> None:
        self.resolve_switch_port(switches)
        host_controller = self.switch.host_controller
        if host_controller is None:
            raise err_major(
                f"Connection '{self.id}' references a host controller interface, but switch '{self.switch.name}' has no host controller.",
                category=Category.REFERENCE,
                error_number="239",
            )
        self._iface = next((i for i in host_controller.get_interfaces() if i.name == self.host_controller_interface_name), None)
        if self._iface is None:
            raise err_major(
                f"Host controller interface '{self.host_controller_interface_name}' referenced in connection '{self.id}' was not found "
                f"on the host controller of switch '{self.switch.name}'.",
                category=Category.REFERENCE,
                error_number="240",
            )
        self.switch_port._connected_component = self.iface
        self.iface._connected_component.append(self.switch_port)

    def validate_compatibility(self) -> None:
        """No compatibility checks: the CPU port and its host controller interface are linked on-die, not through a PHY."""
        return None


class SwitchPortToSwitchPort(SwitchPortToXConnection):
    """
    Represents a connection between two switch ports on the same ECU.

    Parameters
    ----------
    type : Literal["switch_to_switch_same_ecu"]
        Type of the connection. Defaults to ``"switch_to_switch_same_ecu"``.

    switch2_port_name : str
        Name of the second switch port (alias: ``switch2_port``).

    switch2_name : str, optional
        Name of the parent switch that owns ``switch2_port`` (alias: ``switch2``). Required only
        when ``switch2_port`` alone is ambiguous within the ECU. Mirrors the role of ``switch`` for
        the first port; see :class:`SwitchPortToXConnection`.

    Private Attributes
    ------------------
    _switch2_port : :class:`~flync.model.flync_4_ecu.switch.SwitchPort`
        Internal reference to the second switch port object.
        Managed privately.

    _switch2 : :class:`~flync.model.flync_4_ecu.switch.Switch`
        Internal reference to the parent switch of ``_switch2_port``.
        Managed privately.
    """

    type: Literal["switch_to_switch_same_ecu"] = Field("switch_to_switch_same_ecu")

    _switch2_port: Optional[SwitchPort] = None
    _switch2: Optional[Switch] = None
    switch2_port_name: Annotated[str, Reference(source="_switch2_port")] = Field(alias="switch2_port")
    switch2_name: Annotated[Optional[str], Reference(source="_switch2")] = Field(default=None, alias="switch2")

    @property
    def switch2_port(self) -> SwitchPort:
        if self._switch2_port is None:
            raise AttributeError(
                f"Connection '{self.id}' has no resolved second switch port yet. Bind the connection before accessing 'switch2_port'."
            )
        return self._switch2_port

    @property
    def switch2(self) -> Switch:
        if self._switch2 is None:
            raise AttributeError(f"Connection '{self.id}' has no resolved second switch yet. Bind the connection before accessing 'switch2'.")
        return self._switch2

    def bind(self, switches: Sequence[Switch], controllers: Sequence[Controller | ComputeNode], ports: Sequence[EthernetPort]) -> None:
        self.resolve_switch_port(switches)
        self._switch2_port = self._find_switch_port(self.switch2_port_name, self.switch2_name, switches, self.id)
        self._switch2 = self._switch2_port.switch
        self.switch_port._connected_component = self.switch2_port
        self.switch2_port._connected_component = self.switch_port

    def validate_compatibility(self) -> None:
        validate_compulsory_mii_config_compatibility(self.switch_port, self.switch2_port, self.id)
        validate_macsec(self.switch_port, self.switch2_port, self.id)
        validate_gptp(self.switch_port, self.switch2_port, self.id)

    def get_switch_port_refs(self) -> List[SwitchPort]:
        return [self.switch_port, self.switch2_port]


class ControllerInterfaceToControllerInterface(ControllerInterfaceToXConnection):
    """
    Represents a direct connection between two controller interfaces in an ECU.

    Parameters
    ----------
    type : Literal["controller_interface_to_controller_interface"]
        Type of the connection. Defaults to \
        ``"controller_interface_to_controller_interface"``.

    iface_name : str
        Name of the first controller
        interface (alias: ``controller_interface``).

    iface2_name : str
        Name of the second controller
        interface (alias: ``controller_interface2``).

    controller2_name : str, optional
        Name of the parent controller that owns the second interface (alias: ``controller2``).

    Private Attributes
    ------------------
    _iface : \
    :class:`~flync.model.flync_4_ecu.controller.ControllerInterface`
        Internal reference to the first controller interface.
        Managed privately.

    _iface2 : \
    :class:`~flync.model.flync_4_ecu.controller.ControllerInterface`
        Internal reference to the second controller interface.
        Managed privately.

    _controller2 : :class:`~flync.model.flync_4_ecu.controller.Controller`
        Internal reference to the controller that owns the second interface.
        Managed privately.
    """

    type: Literal["controller_interface_to_controller_interface"] = Field("controller_interface_to_controller_interface")

    iface2_name: Annotated[str, Reference(source="_iface2")] = Field(alias="controller_interface2")
    controller2_name: Annotated[Optional[str], Reference(source="_controller2")] = Field(default=None, alias="controller2")
    _iface2: Optional[EthernetInterface] = None
    _controller2: Optional[Controller | ComputeNode] = None

    @property
    def iface2(self) -> EthernetInterface:
        if self._iface2 is None:
            raise AttributeError(
                f"Connection '{self.id}' has no resolved second controller interface yet. Bind the connection before accessing 'iface2'."
            )
        return self._iface2

    @property
    def controller2(self) -> Controller | ComputeNode:
        if self._controller2 is None:
            raise AttributeError(
                f"Connection '{self.id}' has no resolved second controller yet. Bind the connection before accessing 'controller2'."
            )
        return self._controller2

    def bind(self, switches: Sequence[Switch], controllers: Sequence[Controller | ComputeNode], ports: Sequence[EthernetPort]) -> None:
        self.resolve_controller_interface(controllers)
        self._iface2, self._controller2 = self._find_controller_interface(self.iface2_name, self.controller2_name, controllers, self.id)
        self.iface._connected_component.append(self.iface2)
        self.iface2._connected_component.append(self.iface)

    def validate_compatibility(self) -> None:
        validate_compulsory_mii_config_compatibility(self.iface.interface_config, self.iface2.interface_config, self.id)
        mii_config = self.iface.interface_config.mii_config
        mii_config2 = self.iface2.interface_config.mii_config
        validate_htb(self.iface.interface_config, mii_config.speed if mii_config else None)
        validate_htb(self.iface2.interface_config, mii_config2.speed if mii_config2 else None)
        validate_macsec(self.iface.interface_config, self.iface2.interface_config, self.id)
        validate_gptp(self.iface.interface_config, self.iface2.interface_config, self.id)


_InternalConnection = (
    ECUPortToSwitchPort
    | ECUPortToControllerInterface
    | SwitchPortToControllerInterface
    | SwitchPortToHostControllerInterface
    | SwitchPortToSwitchPort
    | ControllerInterfaceToControllerInterface
)


class InternalConnectionUnion(RootModel[_InternalConnection]):
    """
    Union type representing a connection between two internal ECU components.

    This model wraps a union of different internal connection types and uses the ``type`` field as a discriminator to
    determine which specific connection type is present.

    Possible types
    --------------
    :class:`~flync.model.flync_4_ecu.internal_topology.ECUPortToSwitchPort`
        Connection from an ECU port to a switch port.

    :class:`~flync.model.flync_4_ecu.internal_topology.ECUPortToControllerInterface`
        Connection from an ECU port to a controller interface.

    :class:`~flync.model.flync_4_ecu.internal_topology.SwitchPortToControllerInterface`
        Connection from a switch port to a controller interface.

    :class:`~flync.model.flync_4_ecu.internal_topology.SwitchPortToHostControllerInterface`
        On-die connection from a switch's CPU port to an interface of that switch's own host controller.

    :class:`~flync.model.flync_4_ecu.internal_topology.SwitchPortToSwitchPort`
        Connection between two switch ports on the same ECU.

    :class:`~flync.model.flync_4_ecu.internal_topology.ControllerInterfaceToControllerInterface`
        Connection between two controller interfaces.
    """

    root: _InternalConnection = Field(discriminator="type")


class InternalTopology(FLYNCBaseModel):
    """
    Parameters
    ----------
    connections : list of :class:`InternalConnectionUnion`
        List of internal connections between ECU components.
        Defaults to an empty list.
    """

    connections: List[InternalConnectionUnion] = Field(default_factory=list)
