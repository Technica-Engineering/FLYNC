"""Integration tests for loading a CAN/LIN-only (non-Ethernet) workspace and the wiring of its buses."""

from pathlib import Path

from flync.model.flync_4_ecu.ecu import ECU
from flync.model.flync_4_topology import CANBusConnection, LINBusConnection
from flync.model.flync_model import FLYNCModel
from flync.sdk.workspace.flync_workspace import FLYNCWorkspace

# The can_lin_example is a deliberately non-Ethernet workspace: its single ECU has no ethernet_ports.flync.yaml,
# no internal topology.flync.yaml, and the workspace has no Ethernet topology. It exercises the CAN/LIN
# bus wiring and the optional-Ethernet handling on the load path.
CAN_LIN_EXAMPLE = Path(__file__).parents[3] / "examples" / "can_lin_example"


def test_can_lin_only_workspace_loads():
    """A CAN/LIN-only workspace loads without a fatal error despite having no Ethernet ports/topology."""
    ws = FLYNCWorkspace.load_workspace("can_lin_example", CAN_LIN_EXAMPLE)
    assert ws is not None
    assert ws.flync_model is not None
    assert ws.flync_model.ecus
    assert isinstance(ws, FLYNCWorkspace)
    assert isinstance(ws.flync_model, FLYNCModel)


def test_can_lin_only_ecu_has_no_ethernet_hardware():
    """The CAN/LIN-only ECU loads with no Ethernet ports; its internal topology only connects its CAN port to its CAN interface."""
    ws = FLYNCWorkspace.load_workspace("can_lin_example", CAN_LIN_EXAMPLE)
    ecu = ws.flync_model.ecus[0]
    assert isinstance(ws, FLYNCWorkspace)
    assert isinstance(ecu, ECU)
    assert not ecu.get_all_ports()
    # The only connection is the one joining the CAN port to the CAN interface.
    assert [conn.root.ecu_port_name for conn in ecu.get_internal_topology().connections] == ["cn_can_p1"]


def test_can_lin_workspace_has_no_ethernet_topology():
    """No topology/ folder means the (optional) ethernet topology is absent, but the container still exists."""
    ws = FLYNCWorkspace.load_workspace("can_lin_example", CAN_LIN_EXAMPLE)
    assert ws.flync_model.topology is not None
    assert ws.flync_model.topology.ethernet_topology is None


def test_can_bus_connection_wires_the_ecu():
    """The DiagCAN connection of the system topology puts the ECU's CAN port, and so its interface, on the bus."""
    ws = FLYNCWorkspace.load_workspace("can_lin_example", CAN_LIN_EXAMPLE)
    conn = ws.flync_model.get_can_bus_topology("DiagCAN")
    assert isinstance(conn, CANBusConnection)
    assert len(conn.nodes) >= 1
    assert all(node.interface is not None for node in conn.nodes)


def test_declared_lin_bus_without_a_connection_has_none():
    """The declared BodyLIN bus is wired by no connection, so the lookup finds none."""
    ws = FLYNCWorkspace.load_workspace("can_lin_example", CAN_LIN_EXAMPLE)
    assert ws.flync_model.get_lin_bus_topology("BodyLIN") is None


def test_lin_lookup_finds_a_wired_bus():
    ws = FLYNCWorkspace.load_workspace("flync_example", CAN_LIN_EXAMPLE.parent / "flync_example")
    conn = ws.flync_model.get_lin_bus_topology("BodyLIN")
    assert isinstance(conn, LINBusConnection)
    assert conn.master is not None


def test_unknown_bus_lookup_returns_none():
    ws = FLYNCWorkspace.load_workspace("can_lin_example", CAN_LIN_EXAMPLE)
    assert ws.flync_model.get_can_bus_topology("DoesNotExist") is None


def test_can_port_loads_binds_and_raises_nothing():
    """The example's CAN port is loaded, bound to its interface and checked against DiagCAN without any finding."""
    ws = FLYNCWorkspace.load_workspace("can_lin_example", CAN_LIN_EXAMPLE)
    ecu = ws.flync_model.ecus[0]
    assert [(p.name, p.transceiver.type, p.transceiver.max_baud_rate) for p in ecu.can_ports] == [("cn_can_p1", "can_fd", 2_000_000)]
    assert ecu.can_ports[0].bus_name == "DiagCAN"
    assert ecu.lin_ports == []
    iface = ecu.controllers[0].can_interfaces[0]
    assert iface._port is ecu.can_ports[0]
    connection = ecu.get_internal_topology().connections[0].root
    assert connection.ecu_port is ecu.can_ports[0]
    assert connection.iface is iface
    assert ecu.can_ports[0]._interface is iface
    assert ecu.can_ports[0]._ecu is ecu
    assert ws.flync_model.get_can_bus_topology("DiagCAN").nodes[0].ecu_port is ecu.can_ports[0]
