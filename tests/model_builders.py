"""Builders for real, fully-validated FLYNC model objects used as test fixtures.

Building through real Pydantic models (rather than ``MagicMock``) means these fixtures run every
model validator, so a model change that breaks an assumption a caller relies on breaks the tests
that use these builders too - that is the point, not a cost. See AGENTS.md "Writing tests".

Every builder takes keyword-only overrides with a default that a test can assert on verbatim, so
a test only has to name the one value it cares about and let everything else keep its default.

This module is not named ``test_*``, so ``sonar.test.inclusions=**/test_*.py`` correctly excludes
it from test-code metrics (see ``sonar-project.properties``).
"""

from __future__ import annotations

from typing import Any, Iterable, Optional, TypeVar

from flync.model.flync_4_bus import CANBus, LINBus
from flync.model.flync_4_communication.flync_channels import FLYNCChannelConfig
from flync.model.flync_4_communication.flync_communication import FLYNCCommunicationConfig
from flync.model.flync_4_ecu import (
    ECU,
    CANPort,
    ComputeNode,
    Controller,
    EthernetInterface,
    EthernetInterfaceConfig,
    VirtualControllerInterface,
)
from flync.model.flync_4_ecu.can_interface import CANInterface
from flync.model.flync_4_ecu.controller_topology import ControllerTopology
from flync.model.flync_4_ecu.ethernet_port import EthernetPort
from flync.model.flync_4_ecu.internal_topology import ECUPortToControllerInterface, ECUPortToSwitchPort, InternalTopology
from flync.model.flync_4_ecu.lin_interface import LINMasterInterface, LINSlaveInterface
from flync.model.flync_4_ecu.lin_port import LINPort
from flync.model.flync_4_ecu.phy import BASET1, BASET1S
from flync.model.flync_4_ecu.port_extender import PortExtender
from flync.model.flync_4_ecu.socket_container import SocketContainer
from flync.model.flync_4_ecu.sockets import IPv4AddressEndpoint
from flync.model.flync_4_ecu.switch import Switch, SwitchConfig, SwitchPort, VLANEntry
from flync.model.flync_4_metadata.metadata import BaseVersion, ECUMetadata, EmbeddedMetadata, SOMEIPServiceMetadata, SystemMetadata
from flync.model.flync_4_someip import SOMEIPServiceInterface
from flync.model.flync_4_topology.can_topology import CANTopology
from flync.model.flync_4_topology.ethernet_multidrop import EthernetMultidropConnection
from flync.model.flync_4_topology.ethernet_topology import EthernetPointToPointConnection, EthernetTopology
from flync.model.flync_4_topology.flync_topology import FLYNCTopology
from flync.model.flync_4_topology.lin_topology import LINTopology
from flync.model.flync_model import FLYNCModel

FLYNC_VERSION = "0.16.0"


def make_version(version: str = FLYNC_VERSION) -> BaseVersion:
    """Return the FLYNC schema version used by every builder in this module."""
    return BaseVersion(version=version)


def make_system_metadata(*, author: str = "TestTeam") -> SystemMetadata:
    """Return system metadata for a :class:`FLYNCModel`."""
    return SystemMetadata(type="system", release=make_version(), author=author, compatible_flync_version=make_version())


def make_ecu_metadata(*, author: str = "TestTeam") -> ECUMetadata:
    """Return ECU metadata."""
    return ECUMetadata(type="ecu", author=author, compatible_flync_version=make_version())


def make_controller_metadata(*, author: str = "TestTeam", target_system: str = "Device1") -> EmbeddedMetadata:
    """Return embedded metadata, used by both controllers and switches."""
    return EmbeddedMetadata(type="embedded", author=author, target_system=target_system, compatible_flync_version=make_version())


def make_empty_topology() -> FLYNCTopology:
    """Return a system topology with no inter-ECU connections."""
    return FLYNCTopology(ethernet_topology=EthernetTopology(connections=[]))


def make_ethernet_ecu_ports_and_topology(controller_name: str, iface_name: str) -> tuple[list[EthernetPort], InternalTopology]:
    """Build the minimal ECU port and internal topology wiring required for one Ethernet interface."""

    port = EthernetPort(name=f"{controller_name}_{iface_name}_port", mdi_config=BASET1())
    topology = InternalTopology(
        connections=[
            ECUPortToControllerInterface(
                id=f"conn_{controller_name}_{iface_name}",
                ecu_port=port.name,
                controller_interface=iface_name,
                controller=controller_name,
            )
        ]
    )
    return [port], topology


def make_ipv4_address(*, address: str = "10.0.20.5", netmask: str = "255.255.255.0") -> IPv4AddressEndpoint:
    """Return one IPv4 address/netmask pair. The CLI formats this as ``<address>/<prefix>``."""
    return IPv4AddressEndpoint(address=address, ipv4netmask=netmask)


def make_vci(
    *,
    name: str = "vi10",
    vlanid: Optional[int] = 10,
    addresses: Optional[list] = None,
) -> VirtualControllerInterface:
    """Return a virtual controller interface with one IPv4 address by default."""
    return VirtualControllerInterface(name=name, vlanid=vlanid, addresses=addresses if addresses is not None else [make_ipv4_address()])


def make_eth_interface(
    *,
    name: str = "ETH0",
    mac: str = "AA:BB:CC:DD:EE:FF",
    vcis: Optional[list] = None,
    sockets: Optional[list] = None,
) -> EthernetInterface:
    """Return an Ethernet interface with one virtual interface and no sockets by default."""
    return EthernetInterface(
        name=name,
        interface_config=EthernetInterfaceConfig(
            mac_address=mac,
            virtual_interfaces=vcis if vcis is not None else [make_vci()],
        ),
        sockets=sockets or [],
    )


def make_virtual_switch(*, name: str = "br0", port_names: Optional[list] = None, vlan_id: int = 10) -> Switch:
    """Return a virtual switch (a plain :class:`Switch`) with one port per name and a single VLAN spanning them all."""
    port_names = port_names if port_names is not None else ["br0_p1", "br0_p2"]
    return Switch(
        name=name,
        switch_config=SwitchConfig(
            meta=make_controller_metadata(),
            ports=[SwitchPort(name=port, silicon_port_no=index, default_vlan_id=vlan_id) for index, port in enumerate(port_names)],
            vlans=[VLANEntry(name=f"VLAN{vlan_id}", id=vlan_id, default_priority=0, ports=list(port_names))],
        ),
    )


def make_compute_node(
    *,
    name: str = "NODE0",
    ethernet_interfaces: Optional[list] = None,
    compute_nodes: Optional[list] = None,
    virtual_switches: Optional[list] = None,
) -> ComputeNode:
    """Return a compute node with one PHY-less Ethernet interface by default."""
    return ComputeNode(
        name=name,
        ethernet_interfaces=(
            ethernet_interfaces if ethernet_interfaces is not None else [make_eth_interface(name=f"{name}_eth0", mac="AA:BB:CC:DD:EE:01")]
        ),
        compute_nodes=compute_nodes or [],
        virtual_switches=virtual_switches or [],
    )


def make_socket_container(*, vlan_id: Optional[int] = 10, sockets: Optional[list] = None) -> SocketContainer:
    """Return a socket container scoped to one VLAN."""
    return SocketContainer(name=f"container_vlan_{vlan_id}", vlan_id=vlan_id, sockets=sockets or [])


def make_controller(
    *,
    name: str = "CTRL0",
    ethernet_interfaces: Optional[list] = None,
    compute_nodes: Optional[list] = None,
    virtual_switches: Optional[list] = None,
    controller_topology: Optional[ControllerTopology] = None,
) -> Controller:
    """Return a controller with one Ethernet interface and no virtualization by default."""
    return Controller(
        name=name,
        controller_metadata=make_controller_metadata(),
        ethernet_interfaces=ethernet_interfaces if ethernet_interfaces is not None else [make_eth_interface()],
        compute_nodes=compute_nodes or [],
        switches=virtual_switches or [],
        controller_topology=controller_topology,
    )


def make_ethernet_ecu(*, name: str = "ECU1", controllers: Optional[list] = None) -> ECU:
    """Return an ECU with one controller, deriving the ECU ports/topology its Ethernet interfaces need."""
    controllers = controllers if controllers is not None else [make_controller()]
    ports: list[EthernetPort] = []
    connections: list = []
    for controller in controllers:
        for iface in controller.ethernet_interfaces or []:
            iface_ports, iface_topology = make_ethernet_ecu_ports_and_topology(controller.name, iface.name)
            ports.extend(iface_ports)
            connections.extend(iface_topology.connections)
    return ECU(
        name=name,
        controllers=controllers,
        ethernet_ports=ports,
        topology=InternalTopology(connections=connections),
        ecu_metadata=make_ecu_metadata(),
    )


def make_switch_port(*, name: str = "SP0", silicon_port_no: int = 0, default_vlan_id: int = 10) -> SwitchPort:
    """Return a switch port."""
    return SwitchPort(name=name, silicon_port_no=silicon_port_no, default_vlan_id=default_vlan_id)


def make_port_extender(*, name: str = "PE0", uplink: Optional[dict] = None, ports: Optional[list[str]] = None) -> PortExtender:
    """Return a port extender listing the switch ports ``ports``; by default a tagged XFI uplink on the switch port ``UP0`` and no ports."""
    uplink = uplink or {"type": "tagged", "switch_port": "UP0", "tag": {"format": "proprietary"}, "mii_config": {"type": "xfi", "mode": "phy"}}
    return PortExtender(name=name, uplink=uplink, ports=ports or [])


def make_vlan_entry(*, name: str = "vlan10", vlan_id: int = 10, ports: tuple[str, ...] = ("SP0",)) -> VLANEntry:
    """Return a VLAN entry naming the switch ports that belong to it."""
    return VLANEntry(name=name, id=vlan_id, default_priority=0, ports=list(ports))


def make_switch(
    *,
    name: str = "SW0",
    ports: Optional[list] = None,
    vlans: Optional[list] = None,
    host_controller: Optional[Controller] = None,
    port_extenders: Optional[list] = None,
) -> Switch:
    """Return a switch with one port on one VLAN by default."""
    ports = ports if ports is not None else [make_switch_port()]
    vlans = vlans if vlans is not None else [make_vlan_entry(ports=tuple(p.name for p in ports))]
    config = SwitchConfig(meta=make_controller_metadata(), ports=ports, vlans=vlans, port_extenders=port_extenders)
    return Switch(name=name, switch_config=config, host_controller=host_controller)


def make_ecu_with_switch(*, name: str = "ECU1", switch: Optional[Switch] = None) -> ECU:
    """Return an ECU with one switch, wiring an ECU port to each switch port through the internal topology."""
    switch = switch if switch is not None else make_switch()
    connections = []
    ports = []
    for switch_port in switch.switch_config.ports:
        ecu_port = EthernetPort(name=f"{switch_port.name}_port", mdi_config=BASET1())
        ports.append(ecu_port)
        connections.append(
            ECUPortToSwitchPort(id=f"conn_{switch_port.name}", ecu_port=ecu_port.name, switch_port=switch_port.name, switch=switch.name)
        )
    return ECU(
        name=name,
        controllers=[],
        switches=[switch],
        ethernet_ports=ports,
        topology=InternalTopology(connections=connections),
        ecu_metadata=make_ecu_metadata(),
    )


def make_model(
    *,
    ecus: Optional[list] = None,
    topology: Optional[FLYNCTopology] = None,
    communication: Optional[FLYNCCommunicationConfig] = None,
) -> FLYNCModel:
    """Return a minimal, fully-validated :class:`FLYNCModel` wrapping *ecus*, with the CAN and LIN ports wired to their buses."""
    ecus = ecus if ecus is not None else [make_ethernet_ecu()]
    return FLYNCModel(
        ecus=ecus,
        topology=with_bus_wiring(topology if topology is not None else make_empty_topology(), ecus),
        metadata=make_system_metadata(),
        communication=communication if communication is not None else FLYNCCommunicationConfig(),
    )


def make_someip_service_metadata(*, author: str = "TestTeam") -> SOMEIPServiceMetadata:
    """Return metadata for a :class:`SOMEIPServiceInterface`."""
    return SOMEIPServiceMetadata(author=author, compatible_flync_version=make_version())


def make_someip_service(*, name: str = "MyService", service_id: int = 0x0101, major_version: int = 1) -> SOMEIPServiceInterface:
    """Return a standalone SOME/IP service interface declaration.

    This validates independently of any deployment or SD/TCP wiring - it is the "service
    catalog" entry a real workspace would declare under ``communication/someip/services/``, not
    a deployed instance. See ``make_someip_deployed_ecu`` for a deployed provider.
    """
    return SOMEIPServiceInterface(name=name, id=service_id, major_version=major_version, meta=make_someip_service_metadata())


def _make_instrumentation_ecu(
    name: str, port_name: str, mac: str, *, multidrop: bool = False, power: Optional[dict] = None, role: str = "slave"
) -> ECU:
    """One ECU exposing a single Ethernet port, wired to one controller interface, optionally with a power configuration.

    ``BASET1S`` (multidrop) PHYs mark the segment nodes; ``BASET1`` (point-to-point) marks the
    link endpoints. The port name is global - it is what ``FLYNCIndex`` keys ports and links by.
    """
    interface = EthernetInterface(
        name="eth_iface1",
        interface_config=EthernetInterfaceConfig(mac_address=mac, virtual_interfaces=[]),
    )
    controller = Controller(name="ctrl1", controller_metadata=make_controller_metadata(), ethernet_interfaces=[interface])
    mdi = BASET1S(speed=10, duplex="half", topology="multidrop") if multidrop else BASET1(role=role)
    port = EthernetPort(name=port_name, mdi_config=mdi)
    connection = ECUPortToControllerInterface(
        id=f"conn_{port_name}",
        ecu_port=port_name,
        controller_interface="eth_iface1",
    )
    return ECU(
        name=name,
        ethernet_ports=[port],
        controllers=[controller],
        topology=InternalTopology(connections=[connection]),
        ecu_metadata=make_ecu_metadata(),
        power=power,
    )


make_single_port_ecu = _make_instrumentation_ecu
"""Public alias of the single-port ECU builder, used outside the instrumentation tests."""


def make_instrumentation_model() -> FLYNCModel:
    """A minimal model with every medium a measurement point can tap.

    Self-contained - no example workspace - so instrumentation binding can be exercised directly.
    The topology carries one point-to-point link (``zgw_p1`` <-> ``hpc1_p5``) and one multidrop
    segment (``RearLampSegment``); the channels declare CAN buses ``BodyCAN`` and ``DiagCAN`` (FD)
    and a LIN bus ``BodyLIN``.
    """
    link_ecus = [
        _make_instrumentation_ecu("zonal_gateway", "zgw_p1", "00:00:5e:00:53:0a"),
        _make_instrumentation_ecu("hpc", "hpc1_p5", "00:00:5e:00:53:0b"),
    ]
    segment_ecus = [
        _make_instrumentation_ecu("rear_lamp_left", "rear_lamp_left_p1", "00:00:5e:00:53:0c", multidrop=True),
        _make_instrumentation_ecu("rear_lamp_center", "rear_lamp_center_p1", "00:00:5e:00:53:0d", multidrop=True),
    ]
    ecus = link_ecus + segment_ecus

    link = EthernetPointToPointConnection(id="zc_link", ecu1_port="zgw_p1", ecu2_port="hpc1_p5")
    segment = EthernetMultidropConnection(
        id="RearLampSegment",
        plca={"transmit_opportunity_count": 2, "to_timer": 32},
        nodes=[
            {"ecu_port": "rear_lamp_left_p1", "node_id": 0},
            {"ecu_port": "rear_lamp_center_p1", "node_id": 1},
        ],
    )
    topology = FLYNCTopology(ethernet_topology=EthernetTopology(connections=[link, segment]))

    channels = FLYNCChannelConfig(
        can_buses=[
            CANBus(name="BodyCAN", baud_rate=500000),
            CANBus(name="DiagCAN", baud_rate=500000, fd_enabled=True, fd_baud_rate=2000000),
        ],
        lin_buses=[LINBus(name="BodyLIN", baud_rate=19200, lin_protocol_version="2.1", lin_language_version="2.1")],
    )
    communication = FLYNCCommunicationConfig(channels=channels)

    return FLYNCModel(
        ecus=ecus,
        topology=topology,
        metadata=make_system_metadata(),
        communication=communication,
    )


def make_bus_ecu_kwargs(*controllers: Controller, fd: bool = False, connections: Optional[list[dict]] = None) -> dict:
    """
    Return the ``ECU`` keyword arguments that give every CAN and LIN interface of *controllers* a port and a topology connection.

    Each interface gets one port named ``<controller>_<interface>_port`` in ``can_ports`` or ``lin_ports``, and an
    ``ecu_port_to_controller_interface`` or ``ecu_port_to_controller_interface`` connection joins the two. *connections* are extra topology
    connections (e.g. Ethernet ones) to keep next to them. ``fd`` makes the CAN ports CAN FD ports. Use it as ``ECU(..., **make_bus_ecu_kwargs(c))``.
    """
    transceiver = {"type": "can_fd" if fd else "can"}
    can_ports: list[CANPort] = []
    lin_ports: list[LINPort] = []
    wiring: list[dict] = list(connections or [])
    for controller in controllers:
        for kind, interfaces, ports in (("can", controller.can_interfaces or [], can_ports), ("lin", controller.lin_interfaces or [], lin_ports)):
            for iface in interfaces:
                name = f"{controller.name}_{iface.name}_port"
                ports.append(CANPort(name=name, transceiver=transceiver) if kind == "can" else LINPort(name=name))
                wiring.append(
                    {
                        "type": "ecu_port_to_controller_interface",
                        "id": f"{name}_conn",
                        "ecu_port": name,
                        "controller_interface": iface.name,
                        "controller": controller.name,
                    }
                )
    return {"can_ports": can_ports, "lin_ports": lin_ports, "topology": InternalTopology.model_validate({"connections": wiring})}


# --- the bus of a CAN or LIN interface ------------------------------------------------------------------------------------------
#
# An interface does not name its bus: the system topology wires its port, and validating the system fills in ``bus_ref``. A test
# still thinks "this interface is on BodyCAN", so the builders below record that next to the interface, and ``make_bus_wiring``
# turns it into the ``can_bus`` / ``lin_bus`` connections of the system topology.

_BusInterface = TypeVar("_BusInterface", CANInterface, LINMasterInterface, LINSlaveInterface)

_BUS_OF: dict[int, tuple[Any, str]] = {}
"""``id(interface) -> (interface, bus)``; the interface is kept so its id is not reused while the entry lives."""


def on_bus(interface: _BusInterface, bus: str) -> _BusInterface:
    """
    Record that *interface* is on *bus*, for :func:`make_bus_wiring`, and return it.

    ``bus_ref`` reads *bus* right away, so a test can use it before the system is validated; validation then sets it again from the
    wiring.
    """
    _BUS_OF[id(interface)] = (interface, bus)
    interface._bus_ref = bus
    return interface


def make_can_interface(*, bus_ref: str, **fields: Any) -> CANInterface:
    """A :class:`CANInterface` on *bus_ref*; *fields* are its own fields."""
    return on_bus(CANInterface(**fields), bus_ref)


def make_lin_master_interface(*, bus_ref: str, **fields: Any) -> LINMasterInterface:
    """A :class:`LINMasterInterface` on *bus_ref*; *fields* are its own fields."""
    return on_bus(LINMasterInterface(**fields), bus_ref)


def make_lin_slave_interface(*, bus_ref: str, **fields: Any) -> LINSlaveInterface:
    """A :class:`LINSlaveInterface` on *bus_ref*; *fields* are its own fields."""
    return on_bus(LINSlaveInterface(**fields), bus_ref)


def bus_of(interface: Any) -> Optional[str]:
    """The bus a test put *interface* on with :func:`on_bus`, or ``None``."""
    entry = _BUS_OF.get(id(interface))
    return entry[1] if entry is not None and entry[0] is interface else None


def make_bus_wiring(ecus: Iterable[ECU]) -> dict[str, Any]:
    """
    Return the ``can_topology`` / ``lin_topology`` keyword arguments of :class:`FLYNCTopology` that put each CAN and LIN port of *ecus*
    on the bus its interface was given with :func:`on_bus`; a kind without any wired port is left out.
    """
    wiring: dict[str, Any] = {}
    for kind, topology_cls in (("can", CANTopology), ("lin", LINTopology)):
        ports_by_bus: dict[str, list[str]] = {}
        for ecu in ecus:
            for port in getattr(ecu, f"{kind}_ports") or []:
                bus = bus_of(port._interface) if port._interface is not None else None
                if bus is not None:
                    ports_by_bus.setdefault(bus, []).append(port.name)
        if ports_by_bus:
            connections = [{"id": bus, "nodes": [{"ecu_port": name} for name in names]} for bus, names in ports_by_bus.items()]
            wiring[f"{kind}_topology"] = topology_cls.model_validate({"connections": connections})
    return wiring


def with_bus_wiring(topology: Optional[FLYNCTopology], ecus: Iterable[ECU]) -> FLYNCTopology:
    """*topology* (an empty one when ``None``) with the CAN and LIN wiring of :func:`make_bus_wiring` added where it has none."""
    ecus = list(ecus)
    topology = topology if topology is not None else make_empty_topology()
    for field, value in make_bus_wiring(ecus).items():
        if getattr(topology, field) is None:
            setattr(topology, field, value)
    return topology


def make_can_ecu(
    *,
    name: str = "ECU1",
    can_interfaces: tuple[str, ...] = ("can0",),
    power: Optional[dict] = None,
) -> ECU:
    """Return a CAN-only ECU (no Ethernet ports) with one controller and its CAN ports, optionally carrying a power configuration."""
    controller = Controller(
        name="CTRL0",
        controller_metadata=make_controller_metadata(),
        can_interfaces=[make_can_interface(name=iface, bus_ref="BodyCAN") for iface in can_interfaces],
    )
    return ECU(name=name, controllers=[controller], ecu_metadata=make_ecu_metadata(), power=power, **make_bus_ecu_kwargs(controller))
