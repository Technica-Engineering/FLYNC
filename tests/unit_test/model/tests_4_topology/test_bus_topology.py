"""Unit tests for the system-wide CAN/LIN bus checks, which run on the wiring of the system topology (:mod:`flync.model.flync_4_topology.bus_topology`)."""

import pytest
from pydantic_core import PydanticCustomError

from flync.core.utils.exceptions import _validation_warnings
from flync.model.flync_4_bus.can_bus import CANBus
from flync.model.flync_4_bus.lin_bus import LINBus, LINScheduleEntry, LINScheduleTable
from flync.model.flync_4_ecu.can_interface import CANInterface
from flync.model.flync_4_ecu.can_port import CANPort
from flync.model.flync_4_ecu.controller import Controller
from flync.model.flync_4_ecu.ecu import ECU
from flync.model.flync_4_ecu.lin_interface import LINFrameRef, LINMasterInterface, LINSlaveInterface
from flync.model.flync_4_ecu.lin_port import LINPort
from flync.model.flync_4_signal.frame import LINFrame
from flync.model.flync_4_topology.bus_topology import bind_bus_connections, reset_bus_port_wiring, validate_bus_connections
from flync.model.flync_4_topology.can_topology import CANTopology
from flync.model.flync_4_topology.lin_topology import LINTopology
from tests.error_assertions import assert_bind_error
from tests.model_builders import make_bus_ecu_kwargs, make_controller_metadata, make_ecu_metadata

# ---------------------------------------------------------------------------
# Helpers: real ECUs, wired to real buses the way the system topology wires them.
# ---------------------------------------------------------------------------


def _can(name):
    return CANInterface(name=name)


def _j1939(name):
    return CANInterface(name=name, j1939_name=1, source_address=0)


def _lin_master(name, **frames):
    return LINMasterInterface(name=name, lin_protocol="2.1", p2_min=50.0, st_min=10.0, **frames)


def _lin_slave(name, **frames):
    return LINSlaveInterface(name=name, lin_protocol="2.1", configured_nad=0x20, initial_nad=0x20, **frames)


def _port(ecu, iface):
    """Name of the port ``make_bus_ecu_kwargs`` gives the interface *iface* of the ECU *ecu*."""
    return f"{ecu}_c_{iface}_port"


def _ecu(name, *interfaces, can_transceiver=None, lin_transceiver=None):
    """An ECU with one controller holding *interfaces*, each on a port of its own; *_transceiver* replaces the default transceiver."""
    controller = Controller(
        name=f"{name}_c",
        controller_metadata=make_controller_metadata(),
        can_interfaces=[i for i in interfaces if isinstance(i, CANInterface)],
        lin_interfaces=[i for i in interfaces if isinstance(i, (LINMasterInterface, LINSlaveInterface))],
    )
    kwargs = make_bus_ecu_kwargs(controller)
    if can_transceiver is not None:
        kwargs["can_ports"] = [CANPort(name=port.name, transceiver=can_transceiver) for port in kwargs["can_ports"]]
    if lin_transceiver is not None:
        kwargs["lin_ports"] = [LINPort(name=port.name, transceiver=lin_transceiver) for port in kwargs["lin_ports"]]
    return ECU(name=name, controllers=[controller], ecu_metadata=make_ecu_metadata(), **kwargs)


def _lin_bus(frames=(), scheduled=(), tables=True, name="BodyLIN", baud_rate=19200):
    """A LIN bus declaring *frames* as ``(name, lin_id)``, with one schedule table covering the *scheduled* names."""
    entries = [LINScheduleEntry(frame_name=frame_name, period=10.0) for frame_name in scheduled]
    return LINBus(
        name=name,
        lin_protocol_version="2.1",
        lin_language_version="2.1",
        baud_rate=baud_rate,
        frames=[LINFrame(name=frame_name, lin_id=lin_id, length=2) for frame_name, lin_id in frames],
        schedule_tables=[LINScheduleTable(name="Main", entries=entries)] if tables else [],
    )


def _wire(ecus, can=None, lin=None, can_buses=None, lin_buses=None):
    """
    Wire ports to buses and bind the wiring to *ecus*, then return the arguments of :func:`validate_bus_connections`.

    *can* and *lin* map a bus name to the ``(ecu, interface)`` pairs on it; a bus is declared when it is in *can_buses* / *lin_buses*,
    which are ``None`` for a workspace that declares no bus of the kind.
    """
    topologies = {}
    for kind, wiring, topology_cls in (("can", can, CANTopology), ("lin", lin, LINTopology)):
        connections = [{"id": bus, "nodes": [{"ecu_port": _port(*node)} for node in nodes]} for bus, nodes in (wiring or {}).items()]
        topologies[kind] = topology_cls.model_validate({"connections": connections}) if wiring is not None else None
    defs = {
        "can": {bus.name: bus for bus in can_buses} if can_buses is not None else None,
        "lin": {bus.name: bus for bus in lin_buses} if lin_buses is not None else None,
    }
    reset_bus_port_wiring(ecus)
    for kind in ("can", "lin"):
        if topologies[kind] is not None:
            bind_bus_connections(topologies[kind].connections, ecus, defs[kind])
    return topologies["can"], topologies["lin"], defs["can"], defs["lin"]


def _validate(*args):
    validate_bus_connections(*args)


def _warnings_of(args):
    """The warnings :func:`validate_bus_connections` emits for *args*."""
    token = _validation_warnings.set([])
    try:
        validate_bus_connections(*args)
        return _validation_warnings.get() or []
    finally:
        _validation_warnings.reset(token)


def _ids(warnings):
    return sorted(w["ctx"]["error_id"] for w in warnings)


# ---------------------------------------------------------------------------
# What a bound connection tells about the interfaces on it
# ---------------------------------------------------------------------------


def test_nodes_know_their_interface_controller_and_ecu():
    ci1, ci2 = _can("ci1"), _can("ci2")
    ecus = [_ecu("E1", ci1), _ecu("E2", ci2)]
    can_topology, _, _, _ = _wire(ecus, can={"DiagCAN": [("E1", "ci1"), ("E2", "ci2")]}, can_buses=[CANBus(name="DiagCAN", baud_rate=500000)])

    nodes = can_topology.connections[0].nodes
    assert [node.interface for node in nodes] == [ci1, ci2]
    assert [node.controller_name for node in nodes] == ["E1_c", "E2_c"]
    assert [node.ecu_name for node in nodes] == ["E1", "E2"]


def test_lin_connection_tells_master_and_slaves():
    master, slave1, slave2 = _lin_master("m"), _lin_slave("s1"), _lin_slave("s2")
    ecus = [_ecu("E1", master, slave1), _ecu("E2", slave2)]
    _, lin_topology, _, _ = _wire(ecus, lin={"BodyLIN": [("E1", "m"), ("E1", "s1"), ("E2", "s2")]}, lin_buses=[_lin_bus()])

    connection = lin_topology.connections[0]
    assert connection.master.interface is master
    assert [node.interface for node in connection.slaves] == [slave1, slave2]
    assert [node.role for node in connection.nodes] == ["master", "slave", "slave"]


def test_lin_connection_has_no_master_when_none_runs_on_its_ports():
    ecus = [_ecu("E1", _lin_slave("s"))]
    _, lin_topology, _, _ = _wire(ecus, lin={"BodyLIN": [("E1", "s")]}, lin_buses=[_lin_bus()])

    assert lin_topology.connections[0].master is None
    assert len(lin_topology.connections[0].slaves) == 1


# ---------------------------------------------------------------------------
# LIN master cardinality
# ---------------------------------------------------------------------------


def test_two_lin_masters_are_rejected():
    ecus = [_ecu("E1", _lin_master("m1")), _ecu("E2", _lin_master("m2"))]
    args = _wire(ecus, lin={"BodyLIN": [("E1", "m1"), ("E2", "m2")]}, lin_buses=[_lin_bus()])

    with pytest.raises(PydanticCustomError) as exc_info:
        _validate(*args)
    assert_bind_error(exc_info, "FLYNC-TOP-MAJ-CONS-223", "has 2 master interfaces")


def test_one_lin_master_with_slaves_is_accepted():
    ecus = [_ecu("E1", _lin_master("m")), _ecu("E2", _lin_slave("s"))]
    assert _warnings_of(_wire(ecus, lin={"BodyLIN": [("E1", "m"), ("E2", "s")]}, lin_buses=[_lin_bus()])) == []


# ---------------------------------------------------------------------------
# Unused and singly-attached buses
# ---------------------------------------------------------------------------


def test_declared_bus_without_a_connection_is_unused():
    ecus = [_ecu("E1", _can("ci1")), _ecu("E2", _can("ci2"))]
    args = _wire(
        ecus,
        can={"DiagCAN": [("E1", "ci1"), ("E2", "ci2")]},
        can_buses=[CANBus(name="DiagCAN", baud_rate=500000), CANBus(name="UnusedCAN", baud_rate=500000)],
    )

    warnings = _warnings_of(args)
    assert _ids(warnings) == ["FLYNC-TOP-WARN-CONS-226"]
    assert "'UnusedCAN' is defined but no ECU interface attaches to it" in warnings[0]["msg"]


def test_declared_bus_without_any_wiring_is_unused():
    args = _wire([_ecu("E1", _can("ci"))], can_buses=[CANBus(name="DiagCAN", baud_rate=500000)])

    assert _ids(_warnings_of(args)) == ["FLYNC-TOP-WARN-CONS-226"]


def test_a_single_attached_node_is_reported():
    ecus = [_ecu("E1", _can("ci"))]
    warnings = _warnings_of(_wire(ecus, can={"DiagCAN": [("E1", "ci")]}, can_buses=[CANBus(name="DiagCAN", baud_rate=500000)]))

    assert _ids(warnings) == ["FLYNC-TOP-WARN-CONS-230"]
    assert "only a single attached node (ci)" in warnings[0]["msg"]


def test_a_multi_node_bus_is_not_reported():
    ecus = [_ecu("E1", _can("ci1")), _ecu("E2", _can("ci2"))]
    args = _wire(ecus, can={"DiagCAN": [("E1", "ci1"), ("E2", "ci2")]}, can_buses=[CANBus(name="DiagCAN", baud_rate=500000)])

    assert _warnings_of(args) == []


def test_a_j1939_bus_with_nodes_is_not_reported_as_unused():
    """A J1939 node is a CAN interface on a wired port, so its bus has a connection with nodes: nothing to exempt."""
    ecus = [_ecu("E1", _j1939("j1")), _ecu("E2", _j1939("j2"))]
    args = _wire(ecus, can={"J1939BusCAN": [("E1", "j1"), ("E2", "j2")]}, can_buses=[CANBus(name="J1939BusCAN", baud_rate=250000)])

    assert _warnings_of(args) == []


def test_a_wired_port_without_an_interface_does_not_count_as_attached():
    """The port is on the bus, but nothing talks on it: the bus is unused."""
    controller = Controller(name="c", controller_metadata=make_controller_metadata(), can_interfaces=[_can("ci")])
    kwargs = make_bus_ecu_kwargs(controller)
    kwargs["can_ports"] = [*kwargs["can_ports"], CANPort(name="spare", transceiver={"type": "can"})]
    ecu = ECU(name="E1", controllers=[controller], ecu_metadata=make_ecu_metadata(), **kwargs)
    can_topology = CANTopology.model_validate({"connections": [{"id": "DiagCAN", "nodes": [{"ecu_port": "spare"}]}]})
    defs = {"DiagCAN": CANBus(name="DiagCAN", baud_rate=500000)}
    reset_bus_port_wiring([ecu])
    bind_bus_connections(can_topology.connections, [ecu], defs)

    assert _ids(_warnings_of((can_topology, None, defs, None))) == ["FLYNC-TOP-WARN-CONS-226"]


def test_a_wired_bus_cannot_be_verified_without_bus_definitions():
    ecus = [_ecu("E1", _can("ci1")), _ecu("E2", _can("ci2"))]
    warnings = _warnings_of(_wire(ecus, can={"DiagCAN": [("E1", "ci1"), ("E2", "ci2")]}))

    assert _ids(warnings) == ["FLYNC-TOP-WARN-REF-222"]
    assert "'DiagCAN' of the system topology cannot be verified: no CAN bus definitions are loaded" in warnings[0]["msg"]


# ---------------------------------------------------------------------------
# LIN schedule tables: every frame a node sends or receives must be covered (error 490)
# ---------------------------------------------------------------------------

SCHEDULED_FRAME = ("Frame_Scheduled", 0x01)
UNSCHEDULED_FRAME = ("Frame_Unscheduled", 0x02)
_UNSCHEDULED_REF = [LINFrameRef(frame_ref=UNSCHEDULED_FRAME[1])]
_SCHEDULED_REF = [LINFrameRef(frame_ref=SCHEDULED_FRAME[1])]


def _body_lin():
    """``BodyLIN`` declaring one scheduled and one unscheduled frame."""
    return _lin_bus([SCHEDULED_FRAME, UNSCHEDULED_FRAME], scheduled=[SCHEDULED_FRAME[0]])


def _validate_lin(interfaces, bus):
    """Wire *interfaces*, one ECU each, to *bus* and run the checks."""
    ecus = [_ecu(f"E{i}", iface) for i, iface in enumerate(interfaces)]
    args = _wire(ecus, lin={bus.name: [(ecu.name, iface.name) for ecu, iface in zip(ecus, interfaces)]}, lin_buses=[bus])
    _validate(*args)


def _interfaces(frames_field, refs):
    """The four ways a frame is listed: a master or a slave, sending or receiving."""
    return {
        "master": [_lin_master("m", **{frames_field: refs})],
        "slave": [_lin_master("m"), _lin_slave("s", **{frames_field: refs})],
    }


@pytest.mark.parametrize("who", ["master", "slave"])
@pytest.mark.parametrize("frames_field", ["sender_frames", "receiver_frames"])
def test_lin_frame_missing_from_schedule_is_rejected(who, frames_field):
    ifaces = _interfaces(frames_field, _UNSCHEDULED_REF)[who]
    bus = _body_lin()
    with pytest.raises(PydanticCustomError) as exc_info:
        _validate_lin(ifaces, bus)
    assert_bind_error(exc_info, "FLYNC-TOP-MAJ-CONS-490", "appears in none of the bus's schedule tables")


@pytest.mark.parametrize("who", ["master", "slave"])
@pytest.mark.parametrize("frames_field", ["sender_frames", "receiver_frames"])
def test_lin_frame_covered_by_schedule_is_accepted(who, frames_field):
    _validate_lin(_interfaces(frames_field, _SCHEDULED_REF)[who], _body_lin())


def test_lin_frame_scheduled_by_any_table_is_accepted():
    """A frame may be covered by any schedule table of the bus, not just the first."""
    bus = _lin_bus([SCHEDULED_FRAME], scheduled=[])
    bus.schedule_tables.append(LINScheduleTable(name="Second", entries=[LINScheduleEntry(frame_name=SCHEDULED_FRAME[0], period=10.0)]))

    _validate_lin([_lin_master("m", receiver_frames=_SCHEDULED_REF)], bus)


def test_lin_master_without_schedule_table_reports_315_not_frame_coverage():
    bus = _lin_bus([UNSCHEDULED_FRAME], tables=False)
    iface = _lin_master("m", sender_frames=_UNSCHEDULED_REF)

    with pytest.raises(PydanticCustomError) as exc_info:
        _validate_lin([iface], bus)
    assert_bind_error(exc_info, "FLYNC-TOP-MAJ-CONS-315", "declares no schedule table")


def test_masterless_lin_bus_reports_316_not_frame_coverage():
    iface = _lin_slave("s", sender_frames=_UNSCHEDULED_REF)
    bus = _body_lin()
    with pytest.raises(PydanticCustomError) as exc_info:
        _validate_lin([iface], bus)
    assert_bind_error(exc_info, "FLYNC-TOP-MAJ-CONS-316", "no master interface attached")


def test_lin_bus_with_slaves_but_no_master_and_no_table_only_warns():
    ecus = [_ecu("E1", _lin_slave("s"))]
    warnings = _warnings_of(_wire(ecus, lin={"BodyLIN": [("E1", "s")]}, lin_buses=[_lin_bus(tables=False)]))

    assert "FLYNC-TOP-WARN-CONS-224" in _ids(warnings)


def test_lin_frame_coverage_is_skipped_when_no_bus_is_declared():
    """A partial model without bus definitions has nothing to check the references against."""
    ecus = [_ecu("E1", _lin_master("m", sender_frames=_UNSCHEDULED_REF))]
    args = _wire(ecus, lin={"BodyLIN": [("E1", "m")]})

    assert args[3] is None
    _validate(*args)


# ---------------------------------------------------------------------------
# Bus speed against the transceiver of the wired ports
# ---------------------------------------------------------------------------

_CLASSIC_500K = {"baud_rate": 500_000, "fd_enabled": False, "fd_baud_rate": None}
_FD_2M = {"baud_rate": 500_000, "fd_enabled": True, "fd_baud_rate": 2_000_000}
_TRANSCEIVER_TYPE_BY_RATE = {1_000_000: "can", 2_000_000: "can_fd", 5_000_000: "can_fd"}


def _validate_can_speed(port_rate, bus):
    """Wire one CAN port with a transceiver of *port_rate* to the bus described by *bus* and run the checks."""
    transceiver = {"type": _TRANSCEIVER_TYPE_BY_RATE[port_rate], "max_baud_rate": port_rate}
    ecus = [_ecu("E1", _can("ci"), can_transceiver=transceiver), _ecu("E2", _can("ci"))]
    can_bus = CANBus(name="DiagCAN", **bus)
    _validate(*_wire(ecus, can={"DiagCAN": [("E1", "ci")]}, can_buses=[can_bus]))


@pytest.mark.parametrize(
    ("port_rate", "bus"),
    [
        pytest.param(1_000_000, _CLASSIC_500K, id="classic_bus_slower_than_port"),
        pytest.param(1_000_000, {**_CLASSIC_500K, "baud_rate": 1_000_000}, id="port_at_exactly_bus_rate"),
        pytest.param(2_000_000, _FD_2M, id="fd_port_at_exactly_data_rate"),
        pytest.param(5_000_000, _FD_2M, id="fd_port_faster_than_data_rate"),
    ],
)
def test_can_port_speed_accepted(port_rate, bus):
    _validate_can_speed(port_rate, bus)


@pytest.mark.parametrize(
    ("port_rate", "bus", "error_id", "fragment"),
    [
        pytest.param(1_000_000, _FD_2M, "FLYNC-TOP-MAJ-COMP-441", "is a classic CAN port", id="classic_port_on_fd_bus"),
        pytest.param(
            2_000_000,
            {**_FD_2M, "fd_baud_rate": 5_000_000},
            "FLYNC-TOP-MAJ-COMP-498",
            "supports at most 2000000 bit/s",
            id="port_below_5m_data_rate",
        ),
    ],
)
def test_can_port_cannot_run_bus(port_rate, bus, error_id, fragment):
    with pytest.raises(PydanticCustomError) as exc_info:
        _validate_can_speed(port_rate, bus)
    assert_bind_error(exc_info, error_id, fragment)


def test_can_speed_check_names_the_port_and_its_ecu():
    with pytest.raises(PydanticCustomError) as exc_info:
        _validate_can_speed(1_000_000, _FD_2M)
    assert exc_info.value.context["port"] == _port("E1", "ci")
    assert exc_info.value.context["ecu"] == "E1"


def test_can_ports_without_an_interface_are_checked_too():
    """A port on the bus has to run it, whether or not an interface runs on the port yet."""
    controller = Controller(name="c", controller_metadata=make_controller_metadata(), can_interfaces=[_can("ci")])
    kwargs = make_bus_ecu_kwargs(controller)
    kwargs["can_ports"] = [*kwargs["can_ports"], CANPort(name="spare", transceiver={"type": "can"})]
    ecu = ECU(name="E1", controllers=[controller], ecu_metadata=make_ecu_metadata(), **kwargs)
    can_topology = CANTopology.model_validate({"connections": [{"id": "DiagCAN", "nodes": [{"ecu_port": "spare"}]}]})
    defs = {"DiagCAN": CANBus(name="DiagCAN", **_FD_2M)}
    reset_bus_port_wiring([ecu])
    bind_bus_connections(can_topology.connections, [ecu], defs)

    with pytest.raises(PydanticCustomError) as exc_info:
        _validate(can_topology, None, defs, None)
    assert_bind_error(exc_info, "FLYNC-TOP-MAJ-COMP-441", "is a classic CAN port")


def _validate_lin_speed(port_rate, baud_rate):
    ecus = [_ecu("E1", _lin_slave("s"), lin_transceiver={"max_baud_rate": port_rate})]
    _validate(*_wire(ecus, lin={"BodyLIN": [("E1", "s")]}, lin_buses=[_lin_bus(baud_rate=baud_rate, tables=False)]))


@pytest.mark.parametrize(
    ("port_rate", "baud_rate"),
    [
        pytest.param(10_400, 9_600, id="low_slope_port_slower_bus"),
        pytest.param(10_400, 10_400, id="port_at_exactly_bus_rate"),
        pytest.param(20_000, 19_200, id="normal_slope_port_on_19200"),
    ],
)
def test_lin_port_speed_accepted(port_rate, baud_rate):
    _validate_lin_speed(port_rate, baud_rate)


def test_lin_port_slower_than_bus():
    with pytest.raises(PydanticCustomError) as exc_info:
        _validate_lin_speed(10_400, 19_200)
    assert_bind_error(exc_info, "FLYNC-TOP-MAJ-COMP-439", "supports at most 10400 bit/s")


def test_fd_port_slower_than_the_bus_data_phase_is_rejected_by_rate():
    with pytest.raises(PydanticCustomError) as exc_info:
        _validate_can_speed(2_000_000, {**_FD_2M, "fd_baud_rate": 8_000_000})
    assert exc_info.value.context["error_id"] == "FLYNC-TOP-MAJ-COMP-498"
    message = exc_info.value.message_template.format(**exc_info.value.context)
    assert "supports at most 2000000 bit/s" in message
    assert "8000000" in message
