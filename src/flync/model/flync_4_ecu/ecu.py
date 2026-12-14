"""Defines the ECU model for FLYNC."""

from ipaddress import IPv4Network
from typing import Annotated, ClassVar, Iterator, List, Literal, Optional, Self, cast

from pydantic import BeforeValidator, Field, model_validator

from flync.core.annotations import (
    External,
    Implied,
    ImpliedStrategy,
    NamingStrategy,
    OutputStrategy,
)
from flync.core.base_models import FLYNCBaseModel
from flync.core.datatypes.ipaddress import IPv4AddressEntry
from flync.core.datatypes.macaddress import FLYNCMacAddress
from flync.core.utils.base_utils import find_all
from flync.core.utils.exceptions import Category, err_major, err_minor, warn
from flync.core.validators.connection_compatibility import validate_mii_subports
from flync.core.validators.generic import none_to_empty_list, validate_list_items_unique, validate_or_remove
from flync.model.flync_4_app.ipc import IPCChannel
from flync.model.flync_4_ecu.can_port import CANPort
from flync.model.flync_4_ecu.controller import (
    Controller,
    EthernetInterface,
    EthernetInterfaceConfig,
)
from flync.model.flync_4_ecu.ethernet_port import EthernetPort
from flync.model.flync_4_ecu.flexray_port import FlexRayPort
from flync.model.flync_4_ecu.internal_topology import (
    ECUPortToControllerInterface,
    InternalConnection,
    InternalTopology,
    SwitchPortToControllerInterface,
    SwitchPortToXConnection,
)
from flync.model.flync_4_ecu.lin_port import LINPort
from flync.model.flync_4_ecu.mac_multicast_endpoint import (
    AVTPMulticastEndpoint,
    MACMulticastEndpoints,
)
from flync.model.flync_4_ecu.multicast_groups import MulticastGroupMembership
from flync.model.flync_4_ecu.port import ECUPort
from flync.model.flync_4_ecu.port_extender import bind_port_extenders
from flync.model.flync_4_ecu.socket_container import SocketContainer
from flync.model.flync_4_ecu.sockets import Socket, SocketTCP, SocketUDP
from flync.model.flync_4_ecu.switch import Switch, SwitchPort
from flync.model.flync_4_metadata import ECUMetadata
from flync.model.flync_4_nm import StateMembershipRef
from flync.model.flync_4_nm.state_management import EffectiveMember
from flync.model.flync_4_power import ECUPower, validate_ecu_power
from flync.model.flync_4_someip import (  # noqa: F401
    SOMEIPServiceConsumer,
    SOMEIPServiceConsumerInfo,
    SOMEIPServiceDeployment,
    SOMEIPServiceInterface,
    SOMEIPServiceProvider,
    SOMEIPServiceProviderInfo,
)

#: Folder inside an ECU folder that holds the port files: ``ethernet_ports``, ``can_ports``, ``lin_ports``, and ``flexray_ports``.
PORTS_FOLDER = "ports"

#: ``(protocol, endpoint_type, service, major_version, instance_id)`` of a SOME/IP deployment.
SOMEIPDeploymentIdentity = tuple[str, str | None, int, int, int]


class ECU(FLYNCBaseModel):
    """
    Represents an Electronic Control Unit (ECU) in the network.

    Parameters
    ----------
    name : str
        Name of the ECU.

    ethernet_ports : list of :class:`~flync.model.flync_4_ecu.ethernet_port.EthernetPort`, optional
        Physical Ethernet ports of the ECU. May be empty for a CAN/LIN-only ECU, but at least one port is required
        as soon as the ECU declares any Ethernet interface or switch. Stored in ``ports/ethernet_ports.flync.yaml`` inside the ECU folder.

    can_ports : list of :class:`~flync.model.flync_4_ecu.can_port.CANPort`, optional
        Physical CAN ports of the ECU, each recording the highest bit rate its transceiver supports. A CAN interface runs on one through
        an ``ecu_port_to_controller_interface`` connection of the internal topology. Stored in ``ports/can_ports.flync.yaml`` inside the ECU folder.

    lin_ports : list of :class:`~flync.model.flync_4_ecu.lin_port.LINPort`, optional
        Physical LIN ports of the ECU, each recording the highest bit rate its transceiver supports. A LIN interface runs on one through
        an ``ecu_port_to_controller_interface`` connection of the internal topology. Stored in ``ports/lin_ports.flync.yaml`` inside the ECU folder.

    flexray_ports : list of :class:`~flync.model.flync_4_ecu.flexray_port.FlexRayPort`, optional
        Physical FlexRay ports of the ECU, one per channel a FlexRay controller is attached to, each with its bus driver. A FlexRay interface
        runs on one or two of them (channels A and B) through ``ecu_port_to_controller_interface`` connections of the internal topology.
        Stored in ``ports/flexray_ports.flync.yaml`` inside the ECU folder.

    controllers : list of :class:`~flync.model.flync_4_ecu.controller.Controller`
        Controllers associated with this ECU.

    switches : list of :class:`~flync.model.flync_4_ecu.switch.Switch`, optional
        Switches integrated within the ECU. If not provided, the ECU contains no internal switches.

    topology : :class:`~flync.model.flync_4_ecu.internal_topology.InternalTopology`, optional
        Internal topology defining the connectivity between ECU components. May be omitted for a CAN/LIN-only ECU,
        but is required as soon as the ECU declares any Ethernet interface or switch.

    multicast_groups : list of :class:`~flync.model.flync_4_ecu.multicast_groups.MulticastGroupMembership`, optional
        Multicast group memberships of the ECU. This field is populated automatically internally.

    mac_multicast_endpoints : :class:`~flync.model.flync_4_ecu.mac_multicast_endpoint.MACMulticastEndpoints`, optional
        MAC multicast endpoints configuration for the ECU.

    ecu_metadata : :class:`~flync.model.flync_4_metadata.metadata.ECUMetadata`
        Metadata information describing the ECU.

    state_memberships : list of \
    :class:`~flync.model.flync_4_nm.StateMembershipRef`, optional
        Assignments of this ECU to state management groups (whole-ECU granularity).
        Stored in ``state_memberships.flync.yaml`` inside the ECU folder.

    ipc_channels : list of :class:`~flync.model.flync_4_app.ipc.IPCChannel`, optional
        ECU-internal IPC channels between the applications bound to this ECU. Stored in
        ``ipc_channels.flync.yaml`` inside the ECU folder.

    power : :class:`~flync.model.flync_4_power.power.ECUPower`, optional
        Power inputs and outputs, wake inputs and wake outputs of the ECU. Stored in ``power.flync.yaml`` inside the
        ECU folder. Optional.
    """

    PRESENCE_DOCUMENT: ClassVar[str] = "ecu_metadata"
    """
    Document whose root ``variant_condition`` decides which product variants the ECU is part of.

    It is the only variation point an ECU may have: an ECU is the same in every variant it is part of.
    """

    name: Annotated[
        str,
        Implied(
            strategy=ImpliedStrategy.FOLDER_NAME,
        ),
    ] = Field()
    ethernet_ports: Annotated[
        Optional[List[EthernetPort]],
        External(
            output_structure=OutputStrategy.SINGLE_FILE,
            naming_strategy=NamingStrategy.FIXED_PATH,
            path=f"{PORTS_FOLDER}/ethernet_ports",
        ),
    ] = Field(default_factory=list)
    can_ports: Annotated[
        Optional[List[CANPort]],
        External(
            output_structure=OutputStrategy.SINGLE_FILE,
            naming_strategy=NamingStrategy.FIXED_PATH,
            path=f"{PORTS_FOLDER}/can_ports",
        ),
        BeforeValidator(none_to_empty_list),
    ] = Field(default_factory=list)
    lin_ports: Annotated[
        Optional[List[LINPort]],
        External(
            output_structure=OutputStrategy.SINGLE_FILE,
            naming_strategy=NamingStrategy.FIXED_PATH,
            path=f"{PORTS_FOLDER}/lin_ports",
        ),
        BeforeValidator(none_to_empty_list),
    ] = Field(default_factory=list)
    flexray_ports: Annotated[
        Optional[List[FlexRayPort]],
        External(
            output_structure=OutputStrategy.SINGLE_FILE,
            naming_strategy=NamingStrategy.FIXED_PATH,
            path=f"{PORTS_FOLDER}/flexray_ports",
        ),
        BeforeValidator(none_to_empty_list),
    ] = Field(default_factory=list)
    controllers: Annotated[
        List[Controller],
        External(
            output_structure=OutputStrategy.FOLDER,
            naming_strategy=NamingStrategy.FIELD_NAME,
        ),
    ] = Field()
    switches: Annotated[
        Optional[List[Switch]],
        External(
            output_structure=OutputStrategy.FOLDER,
            naming_strategy=NamingStrategy.FIELD_NAME,
        ),
    ] = Field(default_factory=list)
    topology: Annotated[
        Optional[InternalTopology],
        External(
            output_structure=OutputStrategy.SINGLE_FILE | OutputStrategy.OMMIT_ROOT,
            naming_strategy=NamingStrategy.FIELD_NAME,
        ),
        BeforeValidator(validate_or_remove("internal topology", InternalTopology, severity="major")),
    ] = Field(default=None)
    ecu_metadata: Annotated[
        ECUMetadata,
        External(output_structure=OutputStrategy.SINGLE_FILE | OutputStrategy.OMMIT_ROOT),
    ] = Field()
    mac_multicast_endpoints: Annotated[
        Optional[MACMulticastEndpoints],
        External(output_structure=OutputStrategy.SINGLE_FILE | OutputStrategy.OMMIT_ROOT),
    ] = Field(exclude=True, default=None)
    multicast_groups: Annotated[List[MulticastGroupMembership], BeforeValidator(none_to_empty_list)] = Field(default_factory=list, exclude=True)
    state_memberships: Annotated[
        Optional[List[StateMembershipRef]],
        External(output_structure=OutputStrategy.SINGLE_FILE),
        BeforeValidator(validate_or_remove("state memberships", List[StateMembershipRef])),
        BeforeValidator(none_to_empty_list),
    ] = Field(
        default=[],
        description="Assignments of this ECU to state management groups (whole-ECU granularity).",
    )
    ipc_channels: Annotated[
        Optional[List[IPCChannel]],
        External(output_structure=OutputStrategy.SINGLE_FILE),
        BeforeValidator(none_to_empty_list),
    ] = Field(default_factory=list, description="ECU-internal IPC channels between the applications of this ECU.")
    power: Annotated[
        Optional[ECUPower],
        External(output_structure=OutputStrategy.SINGLE_FILE | OutputStrategy.OMMIT_ROOT),
    ] = Field(default=None, description="Power inputs and outputs, wake inputs and wake outputs of this ECU.")
    _state_effective_members: List[EffectiveMember] = []

    _connectivity_check_done: bool = False

    def model_post_init(self, context: object) -> None:
        """
        Perform post-initialization processing after the model is created.

        Following steps are performed:
        1. Reference the ECU in child components to allow access to ECU-level information.

        2. Bind sockets (defined per ethernet interface) to their corresponding IP addresses in the virtual interfaces, ensuring each socket is
           associated with the correct ECU IP.

        3. Populate multicast group memberships based on socket configurations and virtual interface settings.
        """

        self.__reference_ecu_in_children()
        self.__bind_sockets_to_ip()
        self.__populate_multicast_tx_groups_from_socket()
        self.__populate_multicast_rx_groups_from_interfaces()
        self._populate_multicast_tx_groups_from_mac_multicast_endpoints()
        self.__populate_state_memberships()

    @model_validator(mode="before")
    @classmethod
    def skip_on_broken_controllers(cls, data: object) -> object:
        """
        Skip ECU validation when controllers or switches failed to load.

        When a controller or switch cannot be parsed, the workspace places None in the respective list.
        Attempting to validate the ECU in that state produces a cascade of unhelpful errors,
        instead report a single major error so that per-component errors remain the focus.
        """

        if isinstance(data, dict):
            controllers = data.get("controllers") or []
            switches = data.get("switches") or []
            broken_controllers = isinstance(controllers, list) and any(c is None for c in controllers)
            broken_switches = isinstance(switches, list) and any(s is None for s in switches)
            if broken_controllers or broken_switches:
                raise err_major(
                    "ECU has invalid components. Check controller and switch errors for details.", category=Category.STRUCTURAL, error_number="068"
                )
        return data

    @model_validator(mode="after")
    def validate_unique_ipc_channel_names(self) -> Self:
        """IPC channel names must be unique within the ECU."""
        validate_list_items_unique([channel.name for channel in self.ipc_channels or []], f"IPC channel names of ECU '{self.name}'")
        return self

    @model_validator(mode="after")
    def validate_unique_port_names(self) -> Self:
        """Port names must be unique among all the ports of the ECU, whatever their kind: a connection names a port without its kind."""
        validate_list_items_unique([port.name for port in self.get_all_ecu_ports()], f"ECU port names of ECU '{self.name}'")
        return self

    @model_validator(mode="after")
    def validate_power(self) -> Self:
        """Check the Ethernet, CAN and LIN wake inputs and outputs of the ECU against its ports."""

        if self.power is not None:
            validate_ecu_power(self)
        return self

    @model_validator(mode="after")
    def validate_ethernet_hw_requires_ports_and_topology(self) -> Self:
        """Ethernet interfaces and switches only make sense wired to physical ports through an internal topology."""

        has_ethernet_hw = bool(self.switches) or any(c.ethernet_interfaces for c in self.controllers)
        if has_ethernet_hw and not self.ethernet_ports:
            raise err_major(
                f"ECU '{self.name}' declares Ethernet interfaces or switches but has no Ethernet ports defined (ports/ethernet_ports.flync.yaml).",
                category=Category.REQUIRED,
                error_number="227",
            )
        if has_ethernet_hw and self.topology is None:
            raise err_major(
                f"ECU '{self.name}' declares Ethernet interfaces or switches but has no internal topology (topology.flync.yaml).",
                category=Category.REQUIRED,
                error_number="228",
            )
        return self

    @model_validator(mode="after")
    def resolve_topology_connections(self) -> Self:
        connections: List[InternalConnection] = [conn_union.root for conn_union in self.topology.connections] if self.topology else []

        self.__reset_internal_links()
        self.__reset_bus_port_bindings()
        for conn in connections:
            conn._ecu = self
            conn.bind(self.switches or [], self.controllers, self.ethernet_ports or [])

        self.__validate_switch_port_connections(connections)
        self.__validate_single_physical_connection_per_interface(connections)
        self.__validate_bus_port_connections(connections)

        for conn in connections:
            conn.validate_compatibility()
        return self

    def __reset_internal_links(self) -> None:
        """
        Clear the links of every port, switch port and interface of the ECU, then link its switches' extenders and its
        controllers' own topologies again.

        An incremental reload revalidates the ECU around the instances of its unchanged controllers and switches, which still
        hold the links of the previous validation. The links to other ECUs are cleared too: the root model links them again.
        """

        controllers = list(self.iter_controllers_and_switch_hosts())
        switches = [*(self.switches or []), *(switch for ctrl in controllers for switch in ctrl.iter_subtree_switches())]
        for port in self.ethernet_ports or []:
            port._connected_components = []
        for switch in switches:
            for switch_port in switch.ports:
                if switch_port is not None:
                    switch_port._connected_component = None
            bind_port_extenders(switch)
        for ctrl in controllers:
            for iface in ctrl.iter_subtree_interfaces():
                iface._connected_component = []
            ctrl.bind_controller_topology()

    def __reset_bus_port_bindings(self) -> None:
        """Forget earlier CAN, LIN, and FlexRay port bindings, so objects reused by another ECU object cannot carry a stale link."""
        bus_ports: List[CANPort | LINPort | FlexRayPort] = [*(self.can_ports or []), *(self.lin_ports or []), *(self.flexray_ports or [])]
        for bus_port in bus_ports:
            bus_port._ecu = self
            bus_port._interface = None
        for controller in self.controllers:
            for bus_iface in [*(controller.can_interfaces or []), *(controller.lin_interfaces or [])]:
                bus_iface._port = None
            for flexray_iface in controller.flexray_interfaces or []:
                flexray_iface._ports = []

    def __validate_bus_port_connections(self, connections: List[InternalConnection]) -> None:
        """
        Every CAN and LIN interface runs on exactly one port, every FlexRay interface on one port per channel it is attached to, and every
        port serves exactly one interface.

        Raises ``err_major`` if a port is connected to more than one interface (488), a CAN or LIN interface to more than one port (442), a
        FlexRay interface to two ports of the same channel (554), or a bus interface to no port at all (443).
        """
        ports_seen: dict[int, str] = {}
        ifaces_seen: dict[int, str] = {}
        flexray_channels_seen: dict[tuple[int, str], str] = {}
        for conn in connections:
            if not isinstance(conn, ECUPortToControllerInterface) or not isinstance(conn.ecu_port, (CANPort, LINPort, FlexRayPort)):
                continue
            if isinstance(conn.ecu_port, FlexRayPort):
                self.__record_flexray_port_connection(conn, ports_seen, flexray_channels_seen)
                ifaces_seen[id(conn.iface)] = conn.id
            else:
                self.__record_bus_port_connection(conn, ports_seen, ifaces_seen)
        self.__validate_every_bus_interface_has_a_port(ifaces_seen)
        self.__validate_flexray_wakeup_channels()

    def __record_flexray_port_connection(
        self, conn: ECUPortToControllerInterface, ports_seen: dict[int, str], channels_seen: dict[tuple[int, str], str]
    ) -> None:
        """Record a FlexRay port connection, rejecting a port used twice or a second port of the same channel for one interface."""
        self.__record_port_once(conn, "FlexRay", ports_seen)
        port = cast(FlexRayPort, conn.ecu_port)
        key = (id(conn.iface), port.channel.value)
        if key in channels_seen:
            raise err_major(
                "FlexRay interface '{iface}' of ECU '{ecu}' is connected to two ports of channel {channel} (connections '{first}' and "
                "'{second}'). A FlexRay interface runs on at most one port per channel.",
                iface=conn.iface.name,
                ecu=self.name,
                channel=port.channel.value,
                first=channels_seen[key],
                second=conn.id,
                category=Category.UNIQUENESS,
                error_number="557",
            )
        channels_seen[key] = conn.id

    def __validate_flexray_wakeup_channels(self) -> None:
        """Require the wake-up channel of a FlexRay interface to be one of the channels its ports are on."""
        for controller in self.controllers:
            for iface in controller.flexray_interfaces or []:
                if iface.wakeup_channel is not None and iface.wakeup_channel not in iface.channels:
                    raise err_major(
                        "FlexRay interface '{iface}' of ECU '{ecu}' uses wakeup_channel {wakeup} but has no port on that channel "
                        "(ports on: {channels}).",
                        iface=iface.name,
                        ecu=self.name,
                        wakeup=iface.wakeup_channel.value,
                        channels=[channel.value for channel in iface.channels],
                        category=Category.CONSISTENCY,
                        error_number="537",
                    )

    def __record_port_once(self, conn: ECUPortToControllerInterface, kind: str, ports_seen: dict[int, str]) -> None:
        """Record that a bus port is used by *conn*, rejecting a port that is already connected to an interface."""
        if id(conn.ecu_port) in ports_seen:
            raise err_major(
                "{kind} port '{port}' of ECU '{ecu}' is connected to more than one interface (connections '{first}' and '{second}'). A "
                "port serves one interface.",
                kind=kind,
                port=conn.ecu_port.name,
                ecu=self.name,
                first=ports_seen[id(conn.ecu_port)],
                second=conn.id,
                category=Category.UNIQUENESS,
                error_number="488",
            )
        ports_seen[id(conn.ecu_port)] = conn.id

    def __record_bus_port_connection(self, conn: ECUPortToControllerInterface, ports_seen: dict[int, str], ifaces_seen: dict[int, str]) -> None:
        """Record that a CAN or LIN port connection uses its port and interface once, rejecting a second use."""
        kind = "CAN" if isinstance(conn.ecu_port, CANPort) else "LIN"
        self.__record_port_once(conn, kind, ports_seen)
        if id(conn.iface) in ifaces_seen:
            raise err_major(
                "{kind} interface '{iface}' of ECU '{ecu}' is connected to more than one port (connections '{first}' and '{second}'). An "
                "interface runs on one port.",
                kind=kind,
                iface=conn.iface.name,
                ecu=self.name,
                first=ifaces_seen[id(conn.iface)],
                second=conn.id,
                category=Category.UNIQUENESS,
                error_number="442",
            )
        ifaces_seen[id(conn.iface)] = conn.id

    def __validate_every_bus_interface_has_a_port(self, ifaces_seen: dict[int, str]) -> None:
        """Raise if a CAN, LIN, or FlexRay interface is not connected to a port of its own kind."""
        for controller in self.controllers:
            for kind, interfaces in (
                ("CAN", controller.can_interfaces or []),
                ("LIN", controller.lin_interfaces or []),
                ("FlexRay", controller.flexray_interfaces or []),
            ):
                for iface in interfaces:
                    if id(iface) not in ifaces_seen:
                        raise err_major(
                            "{kind} interface '{iface}' (controller '{controller}') of ECU '{ecu}' is not connected to a {kind} port in the "
                            "internal topology (topology.flync.yaml). Every {kind} interface runs on a port.",
                            kind=kind,
                            iface=iface.name,
                            controller=controller.name,
                            ecu=self.name,
                            category=Category.REQUIRED,
                            error_number="443",
                        )

    def __validate_switch_port_connections(self, connections: List[InternalConnection]) -> None:
        """Validate that switch ports are not self-connected and not connected to more than one component."""
        seen_switch_ports: set[int] = set()
        uplinks = {(switch.name, name) for switch in self.switches or [] for name in switch.extender_uplink_ports}
        for conn in connections:
            if not isinstance(conn, SwitchPortToXConnection):
                continue
            switch_ports = conn.get_switch_port_refs()
            self.__validate_not_self_connected(switch_ports)
            for switch_port in switch_ports:
                if (switch_port.get_switch().name, switch_port.name) in uplinks:
                    raise err_major(
                        "switch port '{port}' on switch '{switch}' is the uplink of a port extender and cannot also be wired in the internal "
                        "topology (connection '{connection}'). The uplink is declared by the extender.",
                        port=switch_port.name,
                        switch=switch_port.get_switch().name,
                        connection=conn.id,
                        category=Category.COMPATIBILITY,
                        error_number="399",
                    )
                if id(switch_port) in seen_switch_ports:
                    raise err_major(
                        f"switch port '{switch_port.name}' on switch '{switch_port.get_switch().name}' is connected to more than one component. "
                        f"Each switch port in the internal topology may only be connected to a single other component.",
                        category=Category.COMPATIBILITY,
                        error_number="210",
                    )
                seen_switch_ports.add(id(switch_port))

    @staticmethod
    def __validate_not_self_connected(switch_ports: list[SwitchPort]) -> None:
        """Raise if both ends of a connection are the same switch port."""
        if len(switch_ports) == 2 and switch_ports[0] is switch_ports[1]:
            sp = switch_ports[0]
            raise err_major(
                "switch port '{port}' on switch '{switch}' is connected to itself. A component cannot be connected to itself.",
                port=sp.name,
                switch=sp.get_switch().name,
                category=Category.COMPATIBILITY,
                error_number="209",
            )

    def __validate_single_physical_connection_per_interface(self, connections: List[InternalConnection]) -> None:
        """Raise if the same physical controller interface is connected to more than one switch port."""
        seen: dict[tuple[Optional[str], str], str] = {}
        for conn in connections:
            if not isinstance(conn, SwitchPortToControllerInterface):
                continue
            key = (conn.controller_name, conn.iface_name)
            if key in seen:
                raise err_major(
                    "Physical controller interface '{iface}' is connected more than once in the internal topology",
                    category=Category.UNIQUENESS,
                    error_number="250",
                    iface=conn.iface_name,
                )
            seen[key] = conn.id

    @model_validator(mode="after")
    def validate_mii_subports(self) -> Self:
        """Validate mii_subport_of/mii_subport_id references between this ECU's ports."""
        validate_mii_subports(self.ethernet_ports or [], "ECU Ports")
        return self

    @model_validator(mode="after")
    def validate_no_unconnected_components(self) -> Self:
        if self._connectivity_check_done:
            return self
        self._connectivity_check_done = True

        self.__warn_unconnected_ports()
        self.__warn_unconnected_bus_ports()
        self.__warn_unconnected_switch_ports()
        self.__warn_unconnected_controller_interfaces()
        self.__warn_unconnected_host_controller_interfaces()
        for switch in self.switches or []:
            for extender in switch.port_extenders or []:
                extender.validate_not_oversubscribed()

        return self

    def __warn_unconnected_ports(self) -> None:
        """Warn about ECU ports that are not connected in the internal topology."""
        for port in self.ethernet_ports or []:
            if not port._connected_components:
                warn(
                    f"ECU port '{port.name}' is not connected in the internal topology.",
                    category=Category.STRUCTURAL,
                    error_number="211",
                )

    def __warn_unconnected_bus_ports(self) -> None:
        """Warn about CAN, LIN, and FlexRay ports that no interface runs on."""
        for kind, bus_ports in (("CAN", self.can_ports or []), ("LIN", self.lin_ports or []), ("FlexRay", self.flexray_ports or [])):
            for bus_port in bus_ports:
                if bus_port._interface is None:
                    warn(
                        "{kind} port '{port}' of ECU '{ecu}' is not connected to an interface in the internal topology.",
                        kind=kind,
                        port=bus_port.name,
                        ecu=self.name,
                        category=Category.STRUCTURAL,
                        error_number="499",
                    )

    def __warn_unconnected_switch_ports(self) -> None:
        """Warn about switch ports that are not connected in the internal topology."""
        for switch_port in self.get_all_switch_ports():
            if switch_port._connected_component is None:
                warn(
                    f"Switch port '{switch_port.name}' (switch: '{switch_port.get_switch().name}') is not connected in the internal topology.",
                    category=Category.STRUCTURAL,
                    error_number="212",
                )

    def __warn_unconnected_controller_interfaces(self) -> None:
        """Warn about controller interfaces that are not connected in the internal topology."""
        for iface in self.get_all_interfaces():
            if not iface._connected_component:
                warn(
                    f"Controller interface '{iface.name}' (controller: '{iface.get_controller().name}') is not connected in the internal topology.",
                    category=Category.STRUCTURAL,
                    error_number="213",
                )

    def __warn_unconnected_host_controller_interfaces(self) -> None:
        """Warn about switch host-controller interfaces that are not connected to their switch's CPU port."""
        for switch in self.switches or []:
            if switch.host_controller is None:
                continue
            for iface in switch.host_controller.get_interfaces():
                if not iface._connected_component:
                    warn(
                        f"Host controller interface '{iface.name}' (switch: '{switch.name}') is not connected to its switch's CPU port "
                        "in the internal topology.",
                        category=Category.STRUCTURAL,
                        error_number="238",
                    )

    @model_validator(mode="after")
    def validate_vlans_in_sockets(self) -> Self:
        """
        Validate that the VLAN IDs specified in the socket containers of each ethernet interface are configured in a virtual interface of that same
        ethernet interface."""

        for controller in self.controllers:
            for eth_iface in controller.iter_subtree_interfaces():
                iface_config = eth_iface.interface_config
                vlan_ids_in_sockets = {sc.vlan_id for sc in (eth_iface.sockets or [])}
                if not vlan_ids_in_sockets:
                    continue
                vlan_ids_in_interface = {vi.vlanid for vi in iface_config.virtual_interfaces or []}
                missing_vlans = vlan_ids_in_sockets - vlan_ids_in_interface
                if missing_vlans:
                    raise err_minor(
                        "Error in socket configuration:\n"
                        "The following VLAN IDs are specified in the socket containers "
                        "but not configured in any virtual interface of ethernet interface "
                        f"{iface_config.name}: {missing_vlans}.",
                        category=Category.REFERENCE,
                        error_number="069",
                    )
        return self

    def __bind_sockets_to_ip(self) -> Self:
        """
        Associate each socket with the matching IP address on the same ethernet interface where the socket is defined.

        Sockets are scoped to the ethernet interface that owns them, so a socket is only bound to addresses belonging to that interface — not
        to identically-addressed interfaces elsewhere in the ECU.

        Raises:
            err_minor: If a socket's endpoint address does not belong to any virtual interface of the ethernet interface that defines the socket.
        """

        for eth_iface in self.__get_all_ethernet_interfaces():
            self.__bind_iface_sockets_to_ip(eth_iface)
        return self

    def __get_all_ethernet_interfaces(self) -> list[EthernetInterface]:
        """Return all ethernet interfaces of all controllers of the ECU, including those of their compute nodes."""
        return [eth_iface for controller in self.controllers for eth_iface in controller.iter_subtree_interfaces()]

    def __bind_iface_sockets_to_ip(self, eth_iface: EthernetInterface) -> None:
        """Bind every socket defined on ``eth_iface`` to its matching IP address on that same interface."""
        iface_config = eth_iface.interface_config
        iface_ips = set(iface_config.get_all_ips())
        for vi in iface_config.virtual_interfaces or []:
            for ip in vi.addresses:
                ip.sockets.clear()
        for socket_container in eth_iface.sockets or []:
            for socket in socket_container.sockets or []:
                if socket.endpoint_type != "multicast":
                    self.__bind_socket_to_ip(socket, iface_config, iface_ips)

    def __bind_socket_to_ip(self, socket: SocketTCP | SocketUDP, iface_config: EthernetInterfaceConfig, iface_ips: set[str]) -> None:
        """Bind a single unicast socket to the virtual-interface IP address matching its endpoint address."""
        endpoint_ip = str(socket.endpoint_address)
        if endpoint_ip not in iface_ips:
            raise err_minor(
                f"Error in socket {socket.name}:\n"
                f"The IP {endpoint_ip} is not configured in any virtual interface of ethernet "
                f"interface {iface_config.name} in ECU {self.name}.",
                category=Category.REFERENCE,
                error_number="070",
            )
        for vi in iface_config.virtual_interfaces or []:
            for ip in vi.addresses:
                if ip.address == socket.endpoint_address:
                    ip.sockets.append(socket)

    def __reference_ecu_in_children(self) -> Self:
        """
        allows the children attributes to access ._ecu
        """

        for port in self.ethernet_ports or []:
            port._ecu = self
        for conn_union in self.topology.connections if self.topology else []:
            conn_union.root._ecu = self
        return self

    def __populate_multicast_tx_groups_from_socket(self) -> Self:
        """
        Add Multicast TX entries from sockets (defined per ethernet interface) to multicast group memberships.
        """

        for eth_iface in self.__get_all_ethernet_interfaces():
            for socket_container in eth_iface.sockets or []:
                for socket in socket_container.sockets or []:
                    if socket.endpoint_type == "multicast":
                        self.__add_multicast_tx_groups_for_socket(socket, socket_container)
        return self

    def __add_multicast_tx_groups_for_socket(self, socket: SocketTCP | SocketUDP, socket_container: SocketContainer) -> None:
        """Create and register one multicast TX group membership per multicast address of ``socket``."""
        interface = self.get_interface_for_ip(str(socket.endpoint_address))
        for multicast_addr in socket.multicast_tx:
            group = MulticastGroupMembership(
                group=multicast_addr,
                description=socket.name,
                mode="tx",
                vlan=socket_container.vlan_id,
                src_ip=socket.endpoint_address,
            )
            group._interface = interface
            self.multicast_groups.append(group)

    def __populate_multicast_rx_groups_from_interfaces(self) -> Self:
        """
        Add Multicast RX entries from virtual interfaces to multicast group memberships.
        """

        for interface in find_all(self.controllers, EthernetInterface):
            for viface in interface.interface_config.virtual_interfaces or []:
                for multicast_addr in viface.multicast or []:
                    group = MulticastGroupMembership(
                        group=multicast_addr,
                        description="",
                        mode="rx",
                        vlan=viface.vlanid,
                        src_ip=None,
                    )
                    group._interface = interface
                    self.multicast_groups.append(group)
        return self

    def _populate_multicast_tx_groups_from_mac_multicast_endpoints(self) -> Self:
        """
        Add Multicast TX entries from MAC multicast endpoints to multicast group memberships.
        """
        if self.mac_multicast_endpoints is None:
            return self
        for endpoint_union in self.mac_multicast_endpoints.endpoints:
            self.__add_mac_multicast_tx_groups(endpoint_union.root)
        return self

    def __add_mac_multicast_tx_groups(self, endpoint: AVTPMulticastEndpoint) -> None:
        """Register one multicast TX group per multicast address of ``endpoint``."""
        if not endpoint.multicast_tx:
            return
        interface = self.get_interface_for_mac(str(endpoint.mac_address))
        if not interface:
            raise err_minor(
                f"Error in MAC multicast:\nendpoints. Could not find an interface for address {endpoint.mac_address}. ECU {self.name}",
                category=Category.REFERENCE,
                error_number="071",
            )
        for multicast_addr in endpoint.multicast_tx:
            group = MulticastGroupMembership(
                group=multicast_addr,
                description=endpoint.name,
                mode="tx",
                vlan=endpoint.vlan_id or None,
                src_ip=None,
            )
            group._interface = interface
            self.multicast_groups.append(group)

    def __populate_state_memberships(self) -> Self:
        """Resolve this ECU's and its controllers' state_memberships into EffectiveMember entries."""
        for ref in self.state_memberships or []:
            self.__add_effective_state_member(ref, "ecu", self.name, self.name)
        for ctrl in self.controllers:
            for ref in ctrl.state_memberships or []:
                self.__add_effective_state_member(ref, "controller", f"{self.name}/{ctrl.name}", self.name)
        return self

    def __add_effective_state_member(
        self, ref: StateMembershipRef, kind: Literal["ecu", "controller", "app", "bus"], path: str, ecu_name: str
    ) -> None:
        """Append one or more EffectiveMember entries for a single state_membership ref."""
        if ref.role == "observer":
            self._state_effective_members.append(EffectiveMember(ref.group, kind, path, ecu_name, ref.role, None))
            return
        bits = ref.relevance_bits or [path.rsplit("/", 1)[-1]]
        for bit in bits:
            self._state_effective_members.append(EffectiveMember(ref.group, kind, path, ecu_name, ref.role, bit))

    def get_all_controllers(self) -> List[Controller]:
        """Return a list of all controllers of the ECU."""
        return self.controllers

    def iter_controllers_and_switch_hosts(self) -> Iterator[Controller]:
        """Yield the ECU's own controllers, then the host controller inside each switch."""

        yield from self.controllers
        for switch in self.switches or []:
            if switch.host_controller is not None:
                yield switch.host_controller

    def get_all_ecu_ports(self) -> List[ECUPort]:
        """Every port of the ECU, whatever its kind: the Ethernet ports first, then the CAN, the LIN, and the FlexRay ports."""
        return [*(self.ethernet_ports or []), *(self.can_ports or []), *(self.lin_ports or []), *(self.flexray_ports or [])]

    def get_all_ports(self) -> List[EthernetPort]:
        """Return a list of all ports of the ECU."""
        return self.ethernet_ports or []

    def get_all_switches(self) -> List[Switch] | None:
        """Return a list of all switches of the ECU."""
        return self.switches

    def get_internal_topology(self) -> InternalTopology | None:
        """Return the ECU's internal topology, or ``None`` if none is defined."""
        return self.topology

    def get_all_interfaces(self) -> List[EthernetInterface]:
        """Return a list of all Ethernet interfaces of the ECU's controllers, compute node interfaces included."""

        return [i for c in self.controllers for i in c.iter_subtree_interfaces()]

    def get_all_switch_ports(self) -> List[SwitchPort]:
        """Return a list of all ports of the ECU switch."""
        ports = []
        if self.switches is not None:
            for switch in self.switches:
                for port in switch.ports:
                    if port:
                        ports.append(port)
        return ports

    def get_switch_by_name(self, switch_name: str) -> Switch | None:
        """Retrieve a Switch of the ECU by name."""
        if self.switches is not None:
            for switch in self.switches:
                if switch.name == switch_name:
                    return switch
        return None  # Return None if not found

    def get_all_ips(self) -> list[str]:
        """
        Get all IPs in a ECU
        """

        return [ip for ctrl in self.iter_controllers_and_switch_hosts() for ip in ctrl.get_all_ips()]

    def get_all_macs(self) -> list[FLYNCMacAddress]:
        """
        Get all MAC addresses in a ECU
        """

        return [mac for ctrl in self.iter_controllers_and_switch_hosts() for mac in ctrl.get_all_macs()]

    def __iter_socket_containers(self) -> Iterator[SocketContainer]:
        """
        Yield every socket container across all ethernet interfaces of the ECU.

        Yields
        ------
        SocketContainer
            Each socket container of each ethernet interface of each controller of the ECU.
        """

        for controller in self.controllers:
            for eth_iface in controller.iter_subtree_interfaces():
                yield from eth_iface.sockets or []

    def __iter_sockets_with_interface(self) -> Iterator[tuple[SocketTCP | SocketUDP, EthernetInterface]]:
        """
        Yield ``(socket, ethernet_interface)`` for every socket and its owning ethernet interface.

        Yields
        ------
        tuple[SocketTCP | SocketUDP, EthernetInterface]
            Each socket paired with the ethernet interface (IP stack) that owns it.
        """

        for eth_iface in self.__get_all_ethernet_interfaces():
            for socket_container in eth_iface.sockets or []:
                for socket in socket_container.sockets or []:
                    yield socket, eth_iface

    def get_all_sockets(self) -> dict[int | None, List[Socket]]:
        """
        Get all sockets across all ethernet interfaces of the ECU, grouped by VLAN ID.
        """

        all_socket_containers = list(self.__iter_socket_containers())
        return {
            vlan_id: [
                socket
                for socket_container in all_socket_containers
                if socket_container.vlan_id == vlan_id
                for socket in socket_container.sockets or []
            ]
            for vlan_id in {socket_container.vlan_id for socket_container in all_socket_containers}
        }

    def get_interface_for_ip(self, ip: str) -> EthernetInterface | None:
        for iface in self.get_all_interfaces():
            if ip in iface.interface_config.get_all_ips():
                return iface
        return None

    def get_interface_for_mac(self, mac: FLYNCMacAddress | str) -> EthernetInterface | None:
        for iface in self.get_all_interfaces():
            macs = [iface.interface_config.mac_address]
            if mac in macs:
                return iface
        return None

    def get_consumed_services(self) -> list[SOMEIPServiceConsumerInfo]:
        """
        Return endpoint information for all SOME/IP consumer deployments.

        Returns
        -------
        list[SOMEIPServiceConsumerInfo]
            Consumer deployments with their referenced service, ECU/controller/interface names, transport, VLAN, IP address, and port.
        """

        services: list[SOMEIPServiceConsumerInfo] = []
        seen_controllers: set[int] = set()
        for controller in self.iter_controllers_and_switch_hosts():
            if id(controller) in seen_controllers:
                continue
            seen_controllers.add(id(controller))
            for eth_iface in controller.iter_subtree_interfaces():
                owner = eth_iface.get_controller()
                for container in eth_iface.sockets or []:
                    for socket, deployment in container.iter_deployments_of_type(SOMEIPServiceConsumer):
                        services.append(
                            SOMEIPServiceConsumerInfo(
                                service=deployment._service_ref,
                                deployment=deployment,
                                ecu_name=self.name,
                                controller_name=owner.name,
                                interface_name=eth_iface.name,
                                protocol=socket.protocol,
                                endpoint_type=socket.endpoint_type,
                                vlan_id=container.vlan_id,
                                ip_address=self.__format_socket_ip(socket, eth_iface.interface_config, container.vlan_id),
                                port=socket.port_no,
                            )
                        )
        return services

    @staticmethod
    def __format_socket_ip(socket: Socket, iface_config: EthernetInterfaceConfig, vlan_id: int | None) -> str:
        """Return the socket's local IP address for display, including the subnet
        prefix when it is available from the configured virtual interface."""
        for vci in iface_config.virtual_interfaces or []:
            if vci.vlanid != vlan_id:
                continue
            for address in vci.addresses or []:
                if str(address.address) != str(socket.endpoint_address):
                    continue
                if isinstance(address, IPv4AddressEntry):
                    prefix = IPv4Network(f"0.0.0.0/{address.ipv4netmask}").prefixlen
                else:
                    prefix = address.ipv6prefix
                return f"{address.address}/{prefix}"
        return str(socket.endpoint_address)

    def get_provided_services(self) -> list[SOMEIPServiceProviderInfo]:
        """
        Return endpoint information for all SOME/IP provider deployments.

        Returns
        -------
        list[SOMEIPServiceProviderInfo]
            Provider deployments with their referenced service, ECU/controller/interface names, transport, VLAN, IP address, and port.
        """

        services: list[SOMEIPServiceProviderInfo] = []
        seen_controllers: set[int] = set()
        for controller in self.iter_controllers_and_switch_hosts():
            if id(controller) in seen_controllers:
                continue
            seen_controllers.add(id(controller))
            for eth_iface in controller.iter_subtree_interfaces():
                owner = eth_iface.get_controller()
                for container in eth_iface.sockets or []:
                    for socket, deployment in container.iter_deployments_of_type(SOMEIPServiceProvider):
                        services.append(
                            SOMEIPServiceProviderInfo(
                                service=deployment._service_ref,
                                deployment=deployment,
                                ecu_name=self.name,
                                controller_name=owner.name,
                                interface_name=eth_iface.name,
                                protocol=socket.protocol,
                                endpoint_type=socket.endpoint_type,
                                vlan_id=container.vlan_id,
                                ip_address=self.__format_socket_ip(socket, eth_iface.interface_config, container.vlan_id),
                                port=socket.port_no,
                            )
                        )
        return services

    @model_validator(mode="after")
    def validate_unique_someip_service_instances(self) -> Self:
        """
        Flag repeated ``(protocol, endpoint_type, service, major_version, instance_id)`` deployments.

        Protocol and endpoint type are part of the identity: offering the same instance over both UDP and TCP is
        a normal dual-transport setup, and a UDP consumer commonly splits across a unicast socket (regular
        eventgroups) and a separate multicast socket (multicast-only eventgroups) - neither is a conflict.

        A provider instance repeated anywhere on the ECU is warned about (server role), while a consumer
        instance is only flagged when it is repeated on the *same Ethernet interface* (IP stack): two different
        controllers or IP stacks of one ECU each consuming the same service instance independently is legitimate,
        not a conflict. Providing the same Service Instance twice may become an error in the future.
        """

        seen_providers: set[SOMEIPDeploymentIdentity] = set()
        # Scope consumers per Ethernet interface (IP stack), keyed by the interface's identity.
        seen_consumers: dict[int, set[SOMEIPDeploymentIdentity]] = {}
        for deployment, key, eth_iface in self.iter_someip_deployment_identities():
            if isinstance(deployment, SOMEIPServiceProvider):
                if key in seen_providers:
                    # Only a warning while FLYNC has no variant handling. This becomes an
                    # error once variants can express that two of those never coexist.
                    warn(
                        self.__duplicate_deployment_message("provider", deployment),
                        category=Category.UNIQUENESS,
                        error_number="243",
                    )
                seen_providers.add(key)
            else:
                seen_on_iface = seen_consumers.setdefault(id(eth_iface), set())
                if key in seen_on_iface:
                    warn(
                        self.__duplicate_deployment_message("consumer", deployment),
                        category=Category.UNIQUENESS,
                        error_number="241",
                    )
                else:
                    seen_on_iface.add(key)
        return self

    def iter_someip_deployment_identities(
        self,
    ) -> Iterator[tuple[SOMEIPServiceConsumer | SOMEIPServiceProvider, SOMEIPDeploymentIdentity, EthernetInterface]]:
        """
        Yield ``(deployment, identity, ethernet_interface)`` for every SOME/IP provider or consumer deployment
        across the ECU's sockets.

        The identity is the ``(protocol, endpoint_type, service, major_version, instance_id)`` tuple that decides
        whether two deployments describe the very same service instance on the very same transport. The
        ``ethernet_interface`` is the :class:`~flync.model.flync_4_ecu.controller.EthernetInterface` (IP stack)
        that owns the socket, used to scope the consumer-uniqueness rule.
        """

        for socket, eth_iface in self.__iter_sockets_with_interface():
            for dep_root in socket.deployments or []:
                deployment = dep_root.root
                if isinstance(deployment, (SOMEIPServiceConsumer, SOMEIPServiceProvider)):
                    identity = (
                        socket.protocol,
                        socket.endpoint_type,
                        deployment.service,
                        deployment.major_version,
                        deployment.instance_id,
                    )
                    yield deployment, identity, eth_iface

    def __duplicate_deployment_message(self, role: str, deployment: SOMEIPServiceDeployment) -> str:
        """Return the message naming the service instance *deployment* repeats in the given *role*."""

        return (
            f"ECU '{self.name}': duplicate {role} deployment for service instance "
            f"(service={deployment.service:#06x}, major_version={deployment.major_version}, "
            f"instance_id={deployment.instance_id})"
        )
