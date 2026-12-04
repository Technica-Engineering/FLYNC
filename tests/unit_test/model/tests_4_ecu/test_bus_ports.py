"""Unit tests for CAN/LIN ports: :class:`CANPort`, :class:`LINPort`, their transceivers and their connection to interfaces in the ECU topology."""

import pytest
from pydantic import ValidationError

from flync.model.flync_4_ecu import ECU, CANPort, Controller, LINPort
from flync.model.flync_4_ecu.internal_topology import InternalTopology
from tests.error_assertions import assert_single_error
from tests.model_builders import make_can_interface, make_controller_metadata, make_ecu_metadata, make_lin_master_interface, make_lin_slave_interface


def _can(name):
    return make_can_interface(name=name, bus_ref="DiagCAN")


def _lin_master(name):
    return make_lin_master_interface(name=name, bus_ref="BodyLIN", lin_protocol="2.1", p2_min=50.0, st_min=10.0)


def _lin_slave(name):
    return make_lin_slave_interface(name=name, bus_ref="BodyLIN", lin_protocol="2.1", configured_nad=1, initial_nad=1)


def _controller(name, can=(), lin=()):
    return Controller(name=name, controller_metadata=make_controller_metadata(), can_interfaces=list(can), lin_interfaces=list(lin))


def _conn(port, iface, controller=None, conn_id=None):
    """A topology connection joining ``port`` to ``iface``."""
    conn = {"type": "ecu_port_to_controller_interface", "id": conn_id or f"{port}_{iface}", "ecu_port": port, "controller_interface": iface}
    if controller is not None:
        conn["controller"] = controller
    return conn


def _ecu(controllers, can_ports=(), lin_ports=(), connections=()):
    return ECU(
        name="E1",
        controllers=controllers,
        can_ports=[CANPort(**p) if isinstance(p, dict) else p for p in can_ports],
        lin_ports=[LINPort(**p) if isinstance(p, dict) else p for p in lin_ports],
        topology=InternalTopology.model_validate({"connections": list(connections)}),
        ecu_metadata=make_ecu_metadata(),
    )


# --- CANPort / LINPort -------------------------------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("transceiver_type", "rates", "default"),
    [
        pytest.param("can", [500_000, 1_000_000], 1_000_000, id="can"),
        pytest.param("can_fd", [2_000_000, 4_000_000, 5_000_000, 8_000_000], 2_000_000, id="can_fd"),
    ],
)
def test_can_transceiver_rates_and_default(transceiver_type, rates, default):
    assert CANPort(name="P", transceiver={"type": transceiver_type}).transceiver.max_baud_rate == default
    for rate in rates:
        assert CANPort(name="P", transceiver={"type": transceiver_type, "max_baud_rate": rate}).transceiver.max_baud_rate == rate


@pytest.mark.parametrize(
    ("transceiver", "fragment"),
    [
        pytest.param({"type": "can", "max_baud_rate": 2_000_000}, "max_baud_rate", id="classic_at_fd_rate"),
        pytest.param({"type": "can_fd", "max_baud_rate": 1_000_000}, "max_baud_rate", id="fd_at_classic_rate"),
        pytest.param({"type": "can", "wake_up": "remote"}, "wake_up", id="removed_field"),
        pytest.param({"type": "low_speed_ft"}, "low_speed_ft", id="unknown_type"),
    ],
)
def test_can_transceiver_rejects(transceiver, fragment):
    with pytest.raises(ValidationError) as exc:
        CANPort(name="P", transceiver=transceiver)
    assert_single_error(exc, None, fragment)


def test_can_port_needs_a_transceiver():
    with pytest.raises(ValidationError) as exc:
        CANPort(name="P")
    assert_single_error(exc, None, "transceiver")


def test_can_port_fd_capability():
    assert CANPort(name="P", transceiver={"type": "can_fd"}).is_fd_capable
    assert not CANPort(name="P", transceiver={"type": "can"}).is_fd_capable


def test_can_port_has_no_termination():
    """Termination is not modelled: the field is rejected as unknown."""
    with pytest.raises(ValidationError) as exc:
        CANPort(name="P", transceiver={"type": "can"}, termination="full")
    assert_single_error(exc, None, "termination")


def test_lin_port_transceiver_defaults_and_rates():
    assert LINPort(name="P").transceiver.max_baud_rate == 20_000
    assert LINPort(name="P", transceiver={"max_baud_rate": 10_400}).transceiver.max_baud_rate == 10_400


@pytest.mark.parametrize(
    ("transceiver", "fragment"),
    [
        pytest.param({"max_baud_rate": 19_200}, "max_baud_rate", id="off_list_rate"),
        pytest.param({"supply_voltage": 24}, "supply_voltage", id="removed_field"),
    ],
)
def test_lin_transceiver_rejects(transceiver, fragment):
    with pytest.raises(ValidationError) as exc:
        LINPort(name="P", transceiver=transceiver)
    assert_single_error(exc, None, fragment)


def test_unbound_ports_have_no_bus_or_role():
    assert CANPort(name="P", transceiver={"type": "can"}).bus_name is None
    lin_port = LINPort(name="P")
    assert lin_port.bus_name is None
    assert lin_port.role is None


# --- connection and binding --------------------------------------------------------------------------------------------


def test_ports_default_to_empty_lists():
    ecu = _ecu(
        [_controller("C1", can=[_can("c")], lin=[_lin_master("l")])],
        can_ports=[{"name": "CAN_P", "transceiver": {"type": "can"}}],
        lin_ports=[{"name": "LIN_P"}],
        connections=[_conn("CAN_P", "c"), _conn("LIN_P", "l")],
    )
    assert [p.name for p in ecu.can_ports] == ["CAN_P"]
    assert [p.name for p in ecu.lin_ports] == ["LIN_P"]
    slave_only = _ecu([_controller("C1", lin=[_lin_slave("s")])], lin_ports=[{"name": "LIN_P"}], connections=[_conn("LIN_P", "s")])
    assert slave_only.can_ports == []


def test_interfaces_have_no_port_ref_field():
    """The port is no longer named on the interface: the topology connects them."""
    with pytest.raises(ValidationError) as exc:
        make_can_interface(name="c", bus_ref="DiagCAN", port_ref="P")
    assert_single_error(exc, None, "port_ref")


@pytest.mark.parametrize(
    ("controller", "kind"),
    [
        pytest.param(lambda: _controller("C1", can=[_can("c")]), "CAN", id="can"),
        pytest.param(lambda: _controller("C1", lin=[_lin_master("m")]), "LIN", id="lin_master"),
        pytest.param(lambda: _controller("C1", lin=[_lin_slave("s")]), "LIN", id="lin_slave"),
    ],
)
def test_interface_needs_a_port_connection(controller, kind):
    controllers = [controller()]
    with pytest.raises(ValidationError) as exc:
        _ecu(controllers, can_ports=[{"name": "CP", "transceiver": {"type": "can"}}], lin_ports=[{"name": "LP"}])
    assert_single_error(exc, "FLYNC-ECU-MAJ-REQ-443", f"is not connected to a {kind} port")


def test_connection_binds_both_directions():
    can_iface, lin_master, lin_slave = _can("c"), _lin_master("m"), _lin_slave("s")
    ecu = _ecu(
        [_controller("C1", can=[can_iface], lin=[lin_master]), _controller("C2", lin=[lin_slave])],
        can_ports=[{"name": "CAN_DIAG", "transceiver": {"type": "can_fd"}}],
        lin_ports=[{"name": "LIN_BODY"}, {"name": "LIN_SLAVE"}],
        connections=[_conn("CAN_DIAG", "c"), _conn("LIN_BODY", "m"), _conn("LIN_SLAVE", "s")],
    )
    can_port, lin_body, lin_slave_port = ecu.can_ports[0], ecu.lin_ports[0], ecu.lin_ports[1]
    assert can_iface._port is can_port
    assert can_port._interface is can_iface
    assert can_port._ecu is ecu
    assert lin_master._port is lin_body
    assert lin_body._interface is lin_master
    assert lin_body._ecu is ecu
    assert lin_slave._port is lin_slave_port
    assert lin_slave_port._interface is lin_slave
    # The bus of a port comes from the system topology; an ECU on its own has none.
    assert can_port.bus_name is None
    assert lin_body.role == "master"
    assert lin_slave_port.role == "slave"


def test_connection_resolves_its_references():
    can_iface = _can("c")
    ecu = _ecu(
        [_controller("C1", can=[can_iface])],
        can_ports=[{"name": "P", "transceiver": {"type": "can"}}],
        connections=[_conn("P", "c", controller="C1")],
    )
    conn = ecu.topology.connections[0].root
    assert conn.ecu_port is ecu.can_ports[0]
    assert conn.iface is can_iface
    assert conn.controller is ecu.controllers[0]


def test_ports_are_not_ethernet_ports():
    ecu = _ecu([_controller("C1", can=[_can("c")])], can_ports=[{"name": "P", "transceiver": {"type": "can"}}], connections=[_conn("P", "c")])
    assert ecu.get_all_ports() == []


def test_same_port_name_on_can_and_lin_is_rejected():
    """A connection names a port without its kind, so a name is unique among all ports of the ECU."""
    controllers = [_controller("C1", can=[_can("c")], lin=[_lin_master("m")])]
    connections = [_conn("P", "c"), _conn("P", "m")]
    with pytest.raises(ValidationError) as exc:
        _ecu(
            controllers,
            can_ports=[{"name": "P", "transceiver": {"type": "can"}}],
            lin_ports=[{"name": "P"}],
            connections=connections,
        )
    assert_single_error(exc, "FLYNC-CMN-MAJ-UNIQ-009", "ECU port names of ECU 'E1'")


@pytest.mark.parametrize("kind", ["can", "lin"])
def test_duplicate_port_names_in_one_list(kind):
    controllers = [_controller("C1", can=[_can("c")])]
    connections = [_conn("P", "c")]
    kwargs = {"can_ports": [{"name": "P", "transceiver": {"type": "can"}}] * 2} if kind == "can" else {"lin_ports": [{"name": "P"}] * 2}
    with pytest.raises(ValidationError) as exc:
        _ecu(controllers, connections=connections, **kwargs)
    assert_single_error(exc, "FLYNC-CMN-MAJ-UNIQ-009", "ECU port names of ECU 'E1'")


def test_two_ecus_may_use_the_same_port_name():
    for _ in range(2):
        _ecu(
            [_controller("C1", can=[_can("c")])],
            can_ports=[{"name": "CAN_DIAG", "transceiver": {"type": "can_fd"}}],
            connections=[_conn("CAN_DIAG", "c")],
        )


# --- the connection names an unknown port ------------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("controllers", "can_ports", "lin_ports"),
    [
        pytest.param([_controller("C1", can=[_can("c")])], [], [], id="can_no_ports"),
        pytest.param([_controller("C1", can=[_can("c")])], [{"name": "Other", "transceiver": {"type": "can"}}], [], id="can_other_port"),
        pytest.param([_controller("C1", lin=[_lin_slave("s")])], [], [{"name": "Other"}], id="lin_slave"),
    ],
)
def test_connection_names_unknown_port(controllers, can_ports, lin_ports):
    iface = (controllers[0].can_interfaces or controllers[0].lin_interfaces)[0].name
    connection = _conn("Ghost", iface)
    with pytest.raises(ValidationError) as exc:
        _ecu(controllers, can_ports, lin_ports, [connection])
    assert_single_error(exc, "FLYNC-ECU-MAJ-REF-072", "ECU port 'Ghost'")


# --- a port only connects to an interface of its own kind --------------------------------------------------------------


@pytest.mark.parametrize(
    ("controller", "can_ports", "lin_ports", "connection", "fragment"),
    [
        pytest.param(
            lambda: _controller("C1", can=[_can("c")]),
            [],
            [{"name": "LP"}],
            _conn("LP", "c"),
            "joins the LIN port 'LP' to the interface 'c', which is a CAN interface",
            id="lin_port_can_interface",
        ),
        pytest.param(
            lambda: _controller("C1", lin=[_lin_master("m")]),
            [{"name": "CP", "transceiver": {"type": "can"}}],
            [],
            _conn("CP", "m"),
            "joins the CAN port 'CP' to the interface 'm', which is a LIN interface",
            id="can_port_lin_master",
        ),
        pytest.param(
            lambda: _controller("C1", lin=[_lin_slave("s")]),
            [{"name": "CP", "transceiver": {"type": "can"}}],
            [],
            _conn("CP", "s"),
            "which is a LIN interface",
            id="can_port_lin_slave",
        ),
    ],
)
def test_port_and_interface_of_different_kinds(controller, can_ports, lin_ports, connection, fragment):
    controllers = [controller()]
    with pytest.raises(ValidationError) as exc:
        _ecu(controllers, can_ports, lin_ports, [connection])
    assert_single_error(exc, "FLYNC-ECU-MAJ-COMP-487", fragment)


def test_interface_name_shared_by_two_kinds_is_resolved_by_the_port_kind():
    """Two controllers may each call an interface 'x', one CAN and one LIN: the kind of the port tells which one a connection means."""
    ecu = _ecu(
        [_controller("C1", can=[_can("x")]), _controller("C2", lin=[_lin_master("x")])],
        can_ports=[{"name": "CP", "transceiver": {"type": "can"}}],
        lin_ports=[{"name": "LP"}],
        connections=[_conn("CP", "x", conn_id="a"), _conn("LP", "x", conn_id="b")],
    )
    assert ecu.controllers[0].can_interfaces[0]._port is ecu.can_ports[0]
    assert ecu.controllers[1].lin_interfaces[0]._port is ecu.lin_ports[0]


# --- the connection names an unknown or ambiguous interface ------------------------------------------------------------


def test_connection_names_unknown_interface():
    controllers = [_controller("C1", can=[_can("c")])]
    connections = [_conn("P", "ghost")]
    with pytest.raises(ValidationError) as exc:
        _ecu(
            controllers,
            can_ports=[{"name": "P", "transceiver": {"type": "can"}}],
            connections=connections,
        )
    assert_single_error(exc, "FLYNC-ECU-MAJ-REF-078", "interface 'ghost'")


def test_connection_names_unknown_controller():
    controllers = [_controller("C1", can=[_can("c")])]
    connections = [_conn("P", "c", controller="C9")]
    with pytest.raises(ValidationError) as exc:
        _ecu(
            controllers,
            can_ports=[{"name": "P", "transceiver": {"type": "can"}}],
            connections=connections,
        )
    assert_single_error(exc, "FLYNC-ECU-MAJ-REF-076", "Controller 'C9'")


def _two_controllers_one_name():
    return [_controller("C1", can=[_can("a")]), _controller("C2", can=[_can("a")])]


def test_ambiguous_interface_name_needs_a_controller():
    controllers = _two_controllers_one_name()
    connections = [_conn("P1", "a"), _conn("P2", "a", controller="C2")]
    with pytest.raises(ValidationError) as exc:
        _ecu(
            controllers,
            can_ports=[{"name": "P1", "transceiver": {"type": "can"}}, {"name": "P2", "transceiver": {"type": "can"}}],
            connections=connections,
        )
    assert_single_error(exc, "FLYNC-ECU-MAJ-UNIQ-077", "ambiguous")


def test_controller_scopes_an_ambiguous_interface_name():
    ecu = _ecu(
        _two_controllers_one_name(),
        can_ports=[{"name": "P1", "transceiver": {"type": "can"}}, {"name": "P2", "transceiver": {"type": "can"}}],
        connections=[_conn("P1", "a", controller="C1"), _conn("P2", "a", controller="C2")],
    )
    assert ecu.controllers[0].can_interfaces[0]._port is ecu.can_ports[0]
    assert ecu.controllers[1].can_interfaces[0]._port is ecu.can_ports[1]


# --- one interface per port --------------------------------------------------------------------------------------------


@pytest.mark.parametrize(
    "controllers",
    [
        pytest.param([_controller("C1", can=[_can("a"), _can("b")])], id="same_controller"),
        pytest.param([_controller("C1", can=[_can("a")]), _controller("C2", can=[_can("b")])], id="two_controllers"),
    ],
)
def test_port_connected_to_two_interfaces(controllers):
    connections = [_conn("P", "a"), _conn("P", "b")]
    with pytest.raises(ValidationError) as exc:
        _ecu(controllers, can_ports=[{"name": "P", "transceiver": {"type": "can"}}], connections=connections)
    assert_single_error(exc, "FLYNC-ECU-MAJ-UNIQ-488", "is connected to more than one interface")


def test_interface_connected_to_two_ports():
    controllers = [_controller("C1", can=[_can("a")])]
    connections = [_conn("P1", "a"), _conn("P2", "a")]
    with pytest.raises(ValidationError) as exc:
        _ecu(
            controllers,
            can_ports=[{"name": "P1", "transceiver": {"type": "can"}}, {"name": "P2", "transceiver": {"type": "can"}}],
            connections=connections,
        )
    assert_single_error(exc, "FLYNC-ECU-MAJ-UNIQ-442", "is connected to more than one port")


def test_distinct_ports_pass():
    _ecu(
        [_controller("C1", can=[_can("a"), _can("b")])],
        can_ports=[{"name": "P1", "transceiver": {"type": "can"}}, {"name": "P2", "transceiver": {"type": "can_fd"}}],
        connections=[_conn("P1", "a"), _conn("P2", "b")],
    )


# --- a port nobody runs on ---------------------------------------------------------------------------------------------


def test_port_without_interface_is_warned():
    from flync.core.utils.exceptions import _validation_warnings

    token = _validation_warnings.set([])
    try:
        _ecu(
            [_controller("C1", can=[_can("a")])],
            can_ports=[{"name": "P1", "transceiver": {"type": "can"}}, {"name": "SPARE", "transceiver": {"type": "can"}}],
            connections=[_conn("P1", "a")],
        )
        warnings = _validation_warnings.get() or []
    finally:
        _validation_warnings.reset(token)
    spare = [w for w in warnings if w["ctx"]["error_id"] == "FLYNC-ECU-WARN-STRUCT-499"]
    assert len(spare) == 1
    assert spare[0]["ctx"]["port"] == "SPARE"
