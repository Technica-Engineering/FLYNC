"""Tests for the 0.15 -> 0.16 migration."""

import copy
import logging

import pytest

from flync.core.version_migrators._base import MigrationRegistry, migration_registry
from flync.core.version_migrators.engine import MigrationEngine
from flync.core.version_migrators.migrations.v0_15_to_0_16 import Migration016
from flync.model.flync_4_ecu.can_interface import CANInterface
from flync.model.flync_4_ecu.can_port import CANPort
from flync.model.flync_4_ecu.internal_topology import InternalTopology
from flync.model.flync_4_ecu.lin_interface import LINMasterInterface
from flync.model.flync_4_ecu.lin_port import LINPort
from flync.model.flync_4_metadata.metadata import BaseVersion

V = lambda v: BaseVersion(version_schema="pep440", version=v)  # noqa: E731

BUS_URI = "communication/channels/can/j1939_can.flync.yaml"
IFACE_URI = "ecus/ecu1/controllers/c1/can_interfaces/j1939_can_interface.flync.yaml"


def j1939_frame(name: str, pdu_format: int, pdu_specific: int, data_page: int = 0) -> dict:
    return {
        "name": name,
        "type": "j1939",
        "priority": 6,
        "pdu_format": pdu_format,
        "pdu_specific": pdu_specific,
        "data_page": data_page,
        "extended_data_page": 0,
        "destination_type": "global" if pdu_format >= 240 else "specific",
    }


BUS = {
    "name": "J1939BusCAN",
    "baud_rate": 250000,
    "frames": [
        j1939_frame("Frame_EBC1", 0xF0, 0x01),
        j1939_frame("Frame_PropA", 0xEF, 0x21),
    ],
}


def migrate(documents: dict) -> dict:
    """Migrate ``documents`` from 0.15, asserting a second run changes nothing."""
    registry = MigrationRegistry.new()
    registry.register(Migration016())
    engine = MigrationEngine(registry=registry)
    _, working, _ = engine.apply(documents, V("0.15.1"), V("0.16.0"))
    _, again, changed = engine.apply(copy.deepcopy(working), V("0.15.1"), V("0.16.0"))
    assert again == working
    assert not changed
    return working


def interface(*refs: dict) -> dict:
    return {"bus_ref": "J1939BusCAN", "j1939_name": 1, "j1939_sender_frames": [dict(ref) for ref in refs]}


def test_registered_in_default_registry():
    assert migration_registry.get("v0_15_to_0_16").target_version == "0.16.0"


@pytest.mark.parametrize(
    "ref, expected",
    [
        pytest.param({"pgn": 0xF001}, {"frame_ref": "Frame_EBC1"}, id="pdu2"),
        pytest.param({"pgn": 0xEF00}, {"frame_ref": "Frame_PropA"}, id="pdu1-destination-not-in-pgn"),
        pytest.param({"frame_ref": "Frame_EBC1"}, {"frame_ref": "Frame_EBC1"}, id="already-migrated"),
    ],
)
def test_pgn_reference_becomes_the_frame_name(ref, expected):
    migrated = migrate({BUS_URI: copy.deepcopy(BUS), IFACE_URI: interface(ref)})[IFACE_URI]

    assert migrated["j1939_sender_frames"] == [expected]
    CANInterface.model_validate({"name": "j1939_can_interface", **migrated})


@pytest.mark.parametrize(
    "pgn, message",
    [
        pytest.param(0x1234, "no J1939 frame has PGN 0x1234", id="unknown"),
        pytest.param(0xF001, "several J1939 frames share PGN 0xf001", id="shared"),
    ],
)
def test_unresolvable_pgn_is_left_unchanged(caplog, pgn, message):
    bus = copy.deepcopy(BUS)
    bus["frames"].append(j1939_frame("Frame_EBC1_Copy", 0xF0, 0x01))
    with caplog.at_level(logging.WARNING):
        migrated = migrate({BUS_URI: bus, IFACE_URI: interface({"pgn": pgn})})[IFACE_URI]

    assert migrated["j1939_sender_frames"] == [{"pgn": pgn}]
    assert message in caplog.text


def test_pgn_is_resolved_on_the_interface_bus():
    other = copy.deepcopy(BUS)
    other["name"] = "OtherCAN"
    other["frames"] = [j1939_frame("Other_EBC1", 0xF0, 0x01)]
    documents = {
        BUS_URI: copy.deepcopy(BUS),
        "communication/channels/can/other_can.flync.yaml": other,
        IFACE_URI: interface({"pgn": 0xF001}),
    }

    assert migrate(documents)[IFACE_URI]["j1939_sender_frames"] == [{"frame_ref": "Frame_EBC1"}]


LIN_URI = "ecus/ecu1/controllers/c1/lin_interfaces/body_lin_interface.flync.yaml"


def lin_master(*refs: dict) -> dict:
    return {
        "node_type": "master",
        "bus_ref": "BodyLIN",
        "lin_protocol": "2.2A",
        "p2_min": 0.5,
        "st_min": 0.0,
        "sender_frames": [dict(r) for r in refs],
    }


@pytest.mark.parametrize(
    "ref",
    [
        pytest.param({"bus_ref": "BodyLIN", "frame_ref": 0x10}, id="with-bus-ref"),
        pytest.param({"frame_ref": 0x10}, id="already-migrated"),
    ],
)
def test_lin_frame_ref_drops_bus_ref(ref):
    migrated = migrate({LIN_URI: lin_master(ref)})[LIN_URI]

    assert migrated["sender_frames"] == [{"frame_ref": 0x10}]
    assert "bus_ref" not in migrated
    LINMasterInterface.model_validate({"name": "body_lin_interface", **migrated})


def test_inline_lin_interface_frame_ref_drops_bus_ref():
    controller_uri = "ecus/ecu1/controllers/c1.flync.yaml"
    documents = {controller_uri: {"name": "c1", "lin_interfaces": [lin_master({"bus_ref": "BodyLIN", "frame_ref": 0x10})]}}

    assert migrate(documents)[controller_uri]["lin_interfaces"][0]["sender_frames"] == [{"frame_ref": 0x10}]


# --- the ECU's ports are called ethernet_ports ----------------------------------------------------------------------------

ETH_PORT = {"name": "p1", "mdi_config": {"mode": "base_t1", "speed": 100}}
ECU1_CONTROLLER = "ecus/ecu1/controllers/c1/controller.flync.yaml"


def test_ecu_ports_file_becomes_ethernet_ports():
    migrated = migrate({"ecus/ecu1/ports.flync.yaml": {"ports": [ETH_PORT]}, ECU1_CONTROLLER: {"name": "c1"}})

    assert "ecus/ecu1/ports.flync.yaml" not in migrated
    assert migrated["ecus/ecu1/ports/ethernet_ports.flync.yaml"] == {"ethernet_ports": [ETH_PORT]}


def test_inline_ecu_ports_are_renamed():
    ecu = "ecus/ecu1/ecu.flync.yaml"
    migrated = migrate({ecu: {"ports": [ETH_PORT], "controllers": []}, ECU1_CONTROLLER: {"name": "c1"}})[ecu]

    assert migrated == {"ethernet_ports": [ETH_PORT], "controllers": []}


def test_ports_of_other_components_are_untouched():
    switch_ports = "ecus/ecu1/switches/sw1/ports.flync.yaml"
    switch = "ecus/ecu1/switches/sw1/switch.flync.yaml"
    documents = {switch_ports: {"ports": [{"name": "sp1"}]}, switch: {"name": "sw1", "ports": []}, ECU1_CONTROLLER: {"name": "c1"}}

    assert migrate(documents) == documents


def test_ethernet_ports_file_of_an_ecu_at_the_workspace_root():
    migrated = migrate({"ports.flync.yaml": {"ports": [ETH_PORT]}, "controllers/c1/controller.flync.yaml": {"name": "c1"}})

    assert "ports.flync.yaml" not in migrated
    assert migrated["ports/ethernet_ports.flync.yaml"] == {"ethernet_ports": [ETH_PORT]}


def test_existing_ethernet_ports_file_is_kept():
    documents = {
        "ecus/ecu1/ports/ethernet_ports.flync.yaml": {"ethernet_ports": [ETH_PORT]},
        "ecus/ecu1/ports.flync.yaml": {"ports": [{"name": "stale"}]},
        ECU1_CONTROLLER: {"name": "c1"},
    }

    assert migrate(documents) == documents


# --- CAN and LIN interfaces connect to a port ----------------------------------------------------------------------------------


def _can_bus(**fields):
    return {"name": "BodyCAN", "baud_rate": 500_000, "fd_enabled": False, "fd_baud_rate": None, **fields}


LIN_BUS = {"name": "BodyLIN", "baud_rate": 19_200, "lin_protocol_version": "2.1", "lin_language_version": "2.1"}
CAN_IFACE_A = "ecus/ecu1/controllers/c1/can_interfaces/a.flync.yaml"
CAN_IFACE_B = "ecus/ecu1/controllers/c1/can_interfaces/b.flync.yaml"
LIN_IFACE = "ecus/ecu1/controllers/c1/lin_interfaces/l.flync.yaml"
TOPOLOGY = "ecus/ecu1/topology.flync.yaml"


def _connection(kind, port, iface, controller="c1"):
    return {
        "type": "ecu_port_to_controller_interface",
        "id": f"{port}_to_{iface}",
        "ecu_port": port,
        "controller_interface": iface,
        "controller": controller,
    }


def test_interfaces_get_a_port_and_a_connection_each_derived_from_their_bus():
    documents = {
        "communication/channels/can/body.flync.yaml": _can_bus(),
        "communication/channels/can/diag.flync.yaml": _can_bus(name="DiagCAN", baud_rate=500_000, fd_enabled=True, fd_baud_rate=4_000_000),
        "communication/channels/lin/body.flync.yaml": copy.deepcopy(LIN_BUS),
        CAN_IFACE_A: {"bus_ref": "BodyCAN"},
        CAN_IFACE_B: {"bus_ref": "DiagCAN"},
        LIN_IFACE: {"bus_ref": "BodyLIN"},
    }
    migrated = migrate(documents)

    assert migrated["ecus/ecu1/ports/can_ports.flync.yaml"] == {
        "can_ports": [
            {"name": "ecu1_can_p1", "transceiver": {"type": "can", "max_baud_rate": 500_000}},
            {"name": "ecu1_can_p2", "transceiver": {"type": "can_fd", "max_baud_rate": 4_000_000}},
        ]
    }
    assert migrated["ecus/ecu1/ports/lin_ports.flync.yaml"] == {"lin_ports": [{"name": "ecu1_lin_p1", "transceiver": {"max_baud_rate": 20_000}}]}
    assert migrated[TOPOLOGY] == {
        "connections": [
            _connection("can", "ecu1_can_p1", "a"),
            _connection("can", "ecu1_can_p2", "b"),
            _connection("lin", "ecu1_lin_p1", "l"),
        ]
    }
    # The topology carries the link and the bus; the interface files keep nothing of either.
    assert all(migrated[uri] == {} for uri in (CAN_IFACE_A, CAN_IFACE_B, LIN_IFACE))


@pytest.mark.parametrize(
    ("bus", "expected"),
    [
        pytest.param(_can_bus(baud_rate=250_000), ("can", 500_000), id="slow-classic"),
        pytest.param(_can_bus(baud_rate=1_000_000), ("can", 1_000_000), id="fast-classic"),
        pytest.param(_can_bus(fd_enabled=True, fd_baud_rate=2_000_000), ("can_fd", 2_000_000), id="fd-2m"),
        pytest.param(_can_bus(fd_enabled=True, fd_baud_rate=3_000_000), ("can_fd", 4_000_000), id="fd-rounds-up"),
        pytest.param(None, ("can", 1_000_000), id="unknown-bus"),
    ],
)
def test_can_transceiver_follows_the_bus(bus, expected):
    documents = {CAN_IFACE_A: {"bus_ref": "BodyCAN"}}
    if bus is not None:
        documents["communication/channels/can/body.flync.yaml"] = bus
    transceiver = migrate(documents)["ecus/ecu1/ports/can_ports.flync.yaml"]["can_ports"][0]["transceiver"]
    actual = (transceiver["type"], transceiver["max_baud_rate"])
    assert actual == expected


def test_lin_transceiver_follows_the_bus():
    slow = migrate({LIN_IFACE: {"bus_ref": "BodyLIN"}, "communication/channels/lin/body.flync.yaml": {**LIN_BUS, "baud_rate": 9_600}})
    assert slow["ecus/ecu1/ports/lin_ports.flync.yaml"]["lin_ports"][0]["transceiver"]["max_baud_rate"] == 10_400


def test_existing_ethernet_connections_and_ports_are_kept():
    ethernet = {"type": "ecu_port_to_controller_interface", "id": "conn1", "ecu_port": "p1", "controller_interface": "eth0"}
    migrated = migrate(
        {
            "ecus/ecu1/ports/can_ports.flync.yaml": {"can_ports": [{"name": "ecu1_can_p1", "transceiver": {"type": "can"}}]},
            TOPOLOGY: {"connections": [ethernet, _connection("can", "ecu1_can_p1", "b")]},
            CAN_IFACE_A: {"bus_ref": "BodyCAN"},
            CAN_IFACE_B: {"bus_ref": "BodyCAN"},
        }
    )
    ports = migrated["ecus/ecu1/ports/can_ports.flync.yaml"]["can_ports"]
    assert [port["name"] for port in ports] == ["ecu1_can_p1", "ecu1_can_p2"]
    assert migrated[TOPOLOGY]["connections"] == [ethernet, _connection("can", "ecu1_can_p1", "b"), _connection("can", "ecu1_can_p2", "a")]


def test_an_already_connected_interface_gets_nothing():
    documents = {
        "ecus/ecu1/ports/can_ports.flync.yaml": {"can_ports": [{"name": "mine", "transceiver": {"type": "can"}}]},
        TOPOLOGY: {"connections": [_connection("can", "mine", "a")]},
        CAN_IFACE_A: {"bus_ref": "BodyCAN"},
    }
    # No second port or connection; only the interface's bus_ref goes.
    assert migrate(copy.deepcopy(documents)) == {**documents, CAN_IFACE_A: {}}


def test_each_ecu_gets_its_own_port_and_topology_file():
    other = "ecus/ecu2/controllers/c1/can_interfaces/a.flync.yaml"
    migrated = migrate({CAN_IFACE_A: {"bus_ref": "BodyCAN"}, other: {"bus_ref": "BodyCAN"}})
    assert [p["name"] for p in migrated["ecus/ecu1/ports/can_ports.flync.yaml"]["can_ports"]] == ["ecu1_can_p1"]
    assert [p["name"] for p in migrated["ecus/ecu2/ports/can_ports.flync.yaml"]["can_ports"]] == ["ecu2_can_p1"]
    assert migrated["ecus/ecu2/topology.flync.yaml"]["connections"] == [_connection("can", "ecu2_can_p1", "a")]


def test_inline_interface_in_a_controller_document_is_migrated():
    controller = "ecus/ecu1/controllers/c1/controller.flync.yaml"
    migrated = migrate({controller: {"name": "c1", "can_interfaces": [{"name": "a", "bus_ref": "BodyCAN"}]}})
    assert migrated[TOPOLOGY]["connections"] == [_connection("can", "ecu1_can_p1", "a")]


def test_ecu_at_the_workspace_root_is_migrated():
    migrated = migrate({"controllers/c1/can_interfaces/a.flync.yaml": {"bus_ref": "BodyCAN"}})
    assert [p["name"] for p in migrated["ports/can_ports.flync.yaml"]["can_ports"]] == ["ecu_can_p1"]
    assert migrated["topology.flync.yaml"]["connections"] == [_connection("can", "ecu_can_p1", "a")]


def test_interface_outside_an_ecu_folder_is_left_alone(caplog):
    uri = "somewhere/can_interfaces/a.flync.yaml"
    with caplog.at_level(logging.WARNING):
        migrated = migrate({uri: {"bus_ref": "BodyCAN"}})
    assert list(migrated) == [uri]
    assert "no ECU port or topology file" in caplog.text


def test_migrated_workspace_documents_load_into_the_model():
    migrated = migrate({CAN_IFACE_A: {"bus_ref": "BodyCAN"}, LIN_IFACE: {"bus_ref": "BodyLIN"}})
    CANPort.model_validate(migrated["ecus/ecu1/ports/can_ports.flync.yaml"]["can_ports"][0])
    LINPort.model_validate(migrated["ecus/ecu1/ports/lin_ports.flync.yaml"]["lin_ports"][0])
    topology = InternalTopology.model_validate(migrated[TOPOLOGY])
    assert [conn.root.type for conn in topology.connections] == ["ecu_port_to_controller_interface", "ecu_port_to_controller_interface"]


# --- the port files of an ECU sit in its ports/ folder -----------------------------------------------------------------------


@pytest.mark.parametrize("kind", ["ethernet", "can", "lin"])
def test_port_file_of_a_development_release_moves_into_the_ports_folder(kind):
    content = {f"{kind}_ports": [{"name": "p1"}]}
    migrated = migrate({f"ecus/ecu1/{kind}_ports.flync.yaml": content, ECU1_CONTROLLER: {"name": "c1"}})

    assert f"ecus/ecu1/{kind}_ports.flync.yaml" not in migrated
    assert migrated[f"ecus/ecu1/ports/{kind}_ports.flync.yaml"] == content


def test_port_file_whose_place_is_taken_stays():
    documents = {
        "ecus/ecu1/can_ports.flync.yaml": {"can_ports": [{"name": "stale"}]},
        "ecus/ecu1/ports/can_ports.flync.yaml": {"can_ports": [{"name": "p1"}]},
        ECU1_CONTROLLER: {"name": "c1"},
    }

    assert migrate(documents) == documents


# --- the system topology wires CAN and LIN ports to their bus ----------------------------------------------------------------

SYSTEM = {"system_metadata.flync.yaml": {"type": "system"}}
CAN_WIRING = "topology/can_topology.flync.yaml"
LIN_WIRING = "topology/lin_topology.flync.yaml"


def _bus_wiring(kind, bus, *ports):
    return {"type": f"{kind}_bus", "id": bus, "nodes": [{"ecu_port": port} for port in ports]}


def test_bus_wiring_follows_the_bus_ref_of_each_interface():
    migrated = migrate(
        {
            **SYSTEM,
            CAN_IFACE_A: {"bus_ref": "BodyCAN"},
            CAN_IFACE_B: {"bus_ref": "DiagCAN"},
            LIN_IFACE: {"bus_ref": "BodyLIN"},
            "ecus/ecu2/controllers/c1/can_interfaces/a.flync.yaml": {"bus_ref": "BodyCAN"},
        }
    )

    assert migrated[CAN_WIRING] == {
        "connections": [_bus_wiring("can", "BodyCAN", "ecu1_can_p1", "ecu2_can_p1"), _bus_wiring("can", "DiagCAN", "ecu1_can_p2")]
    }
    assert migrated[LIN_WIRING] == {"connections": [_bus_wiring("lin", "BodyLIN", "ecu1_lin_p1")]}


def test_bus_wiring_uses_the_port_an_interface_is_connected_to_already():
    migrated = migrate(
        {
            **SYSTEM,
            "ecus/ecu1/ports/can_ports.flync.yaml": {"can_ports": [{"name": "mine", "transceiver": {"type": "can"}}]},
            TOPOLOGY: {"connections": [_connection("can", "mine", "a")]},
            CAN_IFACE_A: {"bus_ref": "BodyCAN"},
        }
    )

    assert migrated[CAN_WIRING] == {"connections": [_bus_wiring("can", "BodyCAN", "mine")]}


@pytest.mark.parametrize(
    "documents",
    [
        pytest.param({**SYSTEM, CAN_IFACE_A: {"bus_ref": "BodyCAN"}, CAN_WIRING: {"connections": []}}, id="wiring-exists"),
        pytest.param({CAN_IFACE_A: {"bus_ref": "BodyCAN"}}, id="not-a-system-workspace"),
        pytest.param({**SYSTEM, CAN_IFACE_A: {"name": "a"}}, id="interface-without-bus-ref"),
    ],
)
def test_bus_wiring_is_not_written(documents):
    migrated = migrate(copy.deepcopy(documents))

    assert migrated.get(CAN_WIRING) == documents.get(CAN_WIRING)


# --- CAN and LIN interfaces drop bus_ref ---------------------------------------------------------------------------------------


def test_interfaces_drop_bus_ref_once_the_wiring_holds_it():
    egress = {"egress_type": "can_frame", "bus_ref": "DiagCAN", "id_format": "standard_11bit", "frame_ref": 0x100}
    forwarding = {"bus_ref": "BodyCAN", "forwarder_frames": [{"frame_ref": 0x100, "id_format": "standard_11bit", "egresses": [egress]}]}
    controller = "ecus/ecu2/controllers/c1/controller.flync.yaml"
    migrated = migrate(
        {
            **SYSTEM,
            CAN_IFACE_A: copy.deepcopy(forwarding),
            LIN_IFACE: {"bus_ref": "BodyLIN"},
            controller: {"name": "c1", "can_interfaces": [{"name": "a", "bus_ref": "BodyCAN"}]},
        }
    )

    assert "bus_ref" not in migrated[CAN_IFACE_A]
    assert "bus_ref" not in migrated[LIN_IFACE]
    assert migrated[controller]["can_interfaces"] == [{"name": "a"}]
    # The egress names the bus a frame is forwarded to: a field of its own, which stays.
    assert migrated[CAN_IFACE_A]["forwarder_frames"][0]["egresses"] == [egress]
    # The bus is now in the wiring.
    assert migrated[CAN_WIRING] == {"connections": [_bus_wiring("can", "BodyCAN", "ecu1_can_p1", "ecu2_can_p1")]}
    CANInterface.model_validate({"name": "a", **migrated[CAN_IFACE_A]})


def test_dropping_bus_ref_outside_a_system_is_logged(caplog):
    with caplog.at_level(logging.WARNING):
        migrated = migrate({CAN_IFACE_A: {"bus_ref": "BodyCAN"}})

    assert migrated[CAN_IFACE_A] == {}
    assert "removed bus_ref 'BodyCAN'" in caplog.text
