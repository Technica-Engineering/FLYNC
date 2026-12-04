"""The CAN and LIN wiring of the system topology (:mod:`~flync.model.flync_4_topology.can_topology`, :mod:`~flync.model.flync_4_topology.lin_topology`), checked on a whole system."""

from typing import Optional

import pytest
from pydantic import ValidationError

from flync.core.utils.exceptions_handling import validate_with_policy
from flync.model.flync_4_bus.can_bus import CANBus
from flync.model.flync_4_bus.lin_bus import LINBus, LINScheduleTable
from flync.model.flync_4_communication.flync_channels import FLYNCChannelConfig
from flync.model.flync_4_communication.flync_communication import FLYNCCommunicationConfig
from flync.model.flync_4_ecu.can_interface import CANInterface
from flync.model.flync_4_ecu.controller import Controller
from flync.model.flync_4_ecu.ecu import ECU
from flync.model.flync_4_ecu.lin_interface import LINMasterInterface, LINSlaveInterface
from flync.model.flync_4_topology import CANTopology, FLYNCTopology, LINTopology
from flync.model.flync_model import FLYNCModel
from tests.error_assertions import assert_no_findings, assert_single_error, assert_warnings
from tests.model_builders import (
    make_bus_ecu_kwargs,
    make_controller_metadata,
    make_ecu_metadata,
    make_system_metadata,
)

# make_bus_ecu_kwargs names each port <controller>_<interface>_port.
CAN_A, CAN_B, LIN_MASTER, LIN_SLAVE = "a_can_port", "b_can_port", "m_lin_port", "s_lin_port"


def _ecu(name: str, controller: Controller) -> ECU:
    return ECU(name=name, controllers=[controller], ecu_metadata=make_ecu_metadata(), **make_bus_ecu_kwargs(controller))


def _controller(name: str, **interfaces: list) -> Controller:
    return Controller(name=name, controller_metadata=make_controller_metadata(), **interfaces)


def _ecus(controller_b: str = "b") -> list[ECU]:
    """Two CAN nodes on BodyCAN, and a LIN master and slave on BodyLIN, one ECU each."""
    return [
        _ecu("ecu_a", _controller("a", can_interfaces=[CANInterface(name="can")])),
        _ecu("ecu_b", _controller(controller_b, can_interfaces=[CANInterface(name="can")])),
        _ecu(
            "ecu_m",
            _controller("m", lin_interfaces=[LINMasterInterface(name="lin", lin_protocol="2.1", p2_min=50.0, st_min=10.0)]),
        ),
        _ecu(
            "ecu_s",
            _controller("s", lin_interfaces=[LINSlaveInterface(name="lin", lin_protocol="2.1", configured_nad=1, initial_nad=1)]),
        ),
    ]


def _channels(*extra_can_buses: str) -> FLYNCCommunicationConfig:
    can_buses = [CANBus(name=name, baud_rate=500000) for name in ("BodyCAN", *extra_can_buses)]
    lin_bus = LINBus(
        name="BodyLIN",
        lin_protocol_version="2.1",
        lin_language_version="2.1",
        baud_rate=19200,
        schedule_tables=[LINScheduleTable(name="st", entries=[])],
    )
    return FLYNCCommunicationConfig(channels=FLYNCChannelConfig(can_buses=can_buses, lin_buses=[lin_bus]))


def _wiring(bus: str, *ports: str) -> dict:
    return {"id": bus, "nodes": [{"ecu_port": port} for port in ports]}


CAN_WIRING = [_wiring("BodyCAN", CAN_A, CAN_B)]
LIN_WIRING = [_wiring("BodyLIN", LIN_MASTER, LIN_SLAVE)]


def _model_data(can: Optional[list[dict]] = CAN_WIRING, lin: Optional[list[dict]] = LIN_WIRING, extra_can_buses: tuple = ()) -> dict:
    topology = FLYNCTopology(
        can_topology=CANTopology.model_validate({"connections": can}) if can is not None else None,
        lin_topology=LINTopology.model_validate({"connections": lin}) if lin is not None else None,
    )
    return {"ecus": _ecus(), "topology": topology, "metadata": make_system_metadata(), "communication": _channels(*extra_can_buses)}


def test_wired_ports_sit_on_their_bus():
    result = validate_with_policy(FLYNCModel, _model_data(), path=None)
    assert_no_findings(result)

    model, _ = result
    can_conn = model.topology.can_topology.connections[0]
    lin_conn = model.topology.lin_topology.connections[0]
    ports = {port.name: port for ecu in model.ecus for port in ecu.get_all_ecu_ports()}
    assert [node.ecu_port for node in can_conn.nodes] == [ports[CAN_A], ports[CAN_B]]
    assert [node.label for node in can_conn.nodes] == [f"ecu_a/{CAN_A}", f"ecu_b/{CAN_B}"]
    assert can_conn._bus is model.communication.channels.can_buses[0]
    assert ports[CAN_A]._bus_connection is can_conn
    assert ports[CAN_A].bus_name == "BodyCAN"
    assert lin_conn.master.ecu_port_name == LIN_MASTER
    assert [node.ecu_port_name for node in lin_conn.slaves] == [LIN_SLAVE]


@pytest.mark.parametrize(
    "can, extra_can_buses, error_id, fragment",
    [
        pytest.param(
            [_wiring("BodyCAN", CAN_A, CAN_B, "ghost")], (), "FLYNC-TOP-MAJ-REF-491", "ECU port 'ghost' in CAN bus connection", id="unknown-port"
        ),
        pytest.param(
            [_wiring("BodyCAN", CAN_A, CAN_B, LIN_MASTER)],
            (),
            "FLYNC-TOP-MAJ-COMP-492",
            f"'{LIN_MASTER}' of ECU 'ecu_m' is a LIN port",
            id="wrong-kind",
        ),
        pytest.param([_wiring("BodyCAN", CAN_A, CAN_B, CAN_A)], (), "FLYNC-TOP-MAJ-UNIQ-493", f"Port '{CAN_A}' is wired to", id="port-twice"),
        pytest.param(
            [_wiring("BodyCAN", CAN_A), _wiring("BodyCAN", CAN_B)], (), "FLYNC-TOP-MAJ-UNIQ-494", "more than one connection", id="bus-twice"
        ),
        pytest.param([_wiring("NoSuchCAN", CAN_A, CAN_B)], (), "FLYNC-TOP-MAJ-REF-495", "'NoSuchCAN' of the system topology", id="unknown-bus"),
    ],
)
def test_broken_can_wiring_is_rejected(can, extra_can_buses, error_id, fragment):
    data = _model_data(can=can, extra_can_buses=extra_can_buses)
    with pytest.raises(ValidationError) as exc_info:
        FLYNCModel(**data)
    assert_single_error(exc_info, error_id, fragment)


def test_broken_lin_wiring_is_rejected():
    data = _model_data(lin=[_wiring("BodyLIN", LIN_MASTER, LIN_SLAVE, CAN_A)])
    with pytest.raises(ValidationError) as exc_info:
        FLYNCModel(**data)
    assert_single_error(exc_info, "FLYNC-TOP-MAJ-COMP-492", f"'{CAN_A}' of ECU 'ecu_a' is a CAN port and cannot sit on LIN bus")


@pytest.mark.parametrize(
    "can, lin, fragment, unwired_ecu, bus_warning",
    [
        # The bus loses the unwired nodes, so it also warns that it has none (226) or only one (230).
        pytest.param(None, LIN_WIRING, f"ecu_a: '{CAN_A}'", "ecu_a", "FLYNC-TOP-WARN-CONS-226", id="no-can-topology"),
        pytest.param([_wiring("BodyCAN", CAN_A)], LIN_WIRING, f"ecu_b: '{CAN_B}'", "ecu_b", "FLYNC-TOP-WARN-CONS-230", id="port-left-out"),
        pytest.param(CAN_WIRING, None, f"ecu_s: '{LIN_SLAVE}'", "ecu_s", "FLYNC-TOP-WARN-CONS-226", id="no-lin-topology"),
    ],
)
def test_unwired_ports_are_reported_and_their_interface_is_on_no_bus(can, lin, fragment, unwired_ecu, bus_warning):
    result = validate_with_policy(FLYNCModel, _model_data(can=can, lin=lin), path=None)
    assert_warnings(result, "FLYNC-TOP-WARN-STRUCT-497", bus_warning)
    assert any(fragment in finding["msg"] for finding in result[1])

    assert _interfaces(result[0])[unwired_ecu].bus_ref is None


def test_port_names_are_unique_across_ecus_whatever_their_kind():
    data = _model_data()
    data["ecus"] = _ecus(controller_b="a")  # both CAN ports are now called a_can_port

    with pytest.raises(ValidationError) as exc_info:
        FLYNCModel(**data)
    assert_single_error(exc_info, "FLYNC-CMN-MAJ-UNIQ-009", f"ECU port names:['{CAN_A}']")


def test_connection_type_is_optional_and_written_back():
    raw = {"connections": [{"id": "BodyLIN", "nodes": [{"ecu_port": LIN_MASTER}]}]}

    assert LINTopology.model_validate(raw).model_dump() == {
        "connections": [{"type": "lin_bus", "id": "BodyLIN", "nodes": [{"ecu_port": LIN_MASTER}]}]
    }


# --- bus_ref filled in from the wiring ------------------------------------------------------------------------------------------


def _interfaces(model: FLYNCModel) -> dict[str, object]:
    return {ecu.name: (ecu.controllers[0].can_interfaces or ecu.controllers[0].lin_interfaces)[0] for ecu in model.ecus}


def test_bus_ref_is_filled_in_from_the_wiring():
    result = validate_with_policy(FLYNCModel, _model_data(), path=None)
    assert_no_findings(result)

    interfaces = _interfaces(result[0])
    assert {name: iface.bus_ref for name, iface in interfaces.items()} == {
        "ecu_a": "BodyCAN",
        "ecu_b": "BodyCAN",
        "ecu_m": "BodyLIN",
        "ecu_s": "BodyLIN",
    }
    assert interfaces["ecu_a"].bus == "BodyCAN"


def test_bus_ref_is_not_written_back():
    """The bus is derived from the wiring, the way the multicast groups of a switch are: saving writes only what the author wrote."""
    model, _ = validate_with_policy(FLYNCModel, _model_data(), path=None)

    for iface in _interfaces(model).values():
        assert "bus_ref" not in iface.model_dump()
        assert "bus_ref" not in iface.model_dump(exclude_unset=True)


@pytest.mark.parametrize("cls", [CANInterface, LINMasterInterface, LINSlaveInterface])
def test_bus_ref_cannot_be_authored(cls):
    fields = {"name": "x", "bus_ref": "BodyCAN"}
    if cls is LINMasterInterface:
        fields.update(lin_protocol="2.1", p2_min=50.0, st_min=10.0)
    elif cls is LINSlaveInterface:
        fields.update(lin_protocol="2.1", configured_nad=1, initial_nad=1)
    with pytest.raises(ValidationError) as exc_info:
        cls.model_validate(fields)
    assert exc_info.value.errors()[0]["type"] == "extra_forbidden"
    assert exc_info.value.errors()[0]["loc"] == ("bus_ref",)


def test_interface_outside_a_system_has_no_bus():
    interface = CANInterface(name="can")
    assert interface.bus_ref is None
    with pytest.raises(RuntimeError, match="has no bus yet"):
        interface.bus


def test_bus_ref_follows_a_change_of_the_wiring():
    """An incremental reload revalidates around the same interface objects: the bus from the old wiring must not survive."""
    model, _ = validate_with_policy(FLYNCModel, _model_data(extra_can_buses=("OtherCAN",)), path=None)
    assert _interfaces(model)["ecu_b"].bus_ref == "BodyCAN"

    model.topology.can_topology = CANTopology.model_validate({"connections": [_wiring("BodyCAN", CAN_A), _wiring("OtherCAN", CAN_B)]})
    FLYNCModel.resolve_bus_connections(model)
    assert _interfaces(model)["ecu_b"].bus_ref == "OtherCAN"
