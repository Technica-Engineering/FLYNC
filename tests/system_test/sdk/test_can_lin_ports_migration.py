"""A 0.15 workspace (Ethernet ``ports``; CAN/LIN interfaces without ports or bus wiring) is migrated on disk to one that loads."""

import shutil
from pathlib import Path

import pytest
import yaml

from flync.core.version_migrators.engine import Migrator
from flync.model.flync_4_metadata.metadata import BaseVersion
from flync.sdk.workspace.flync_workspace import FLYNCWorkspace

EXAMPLES = Path(__file__).parents[3] / "examples"
CAN_LIN_EXAMPLE = EXAMPLES / "can_lin_example"
FLYNC_EXAMPLE = EXAMPLES / "flync_example"
OLD_VERSION = "version:\n  version_schema: pep440\n  version: '0.15.0'\n"

#: The release that ships the migration. Pinned, so the tests do not depend on how the installed package version resolves (a checkout
#: without release tags reports ``0.0.1.dev...``, which would make a workspace stamped 0.15.0 look newer than FLYNC itself).
RELEASE = "0.16.0"


@pytest.fixture(autouse=True)
def _pinned_flync_version(monkeypatch):
    current = BaseVersion(version_schema="pep440", version=RELEASE)
    monkeypatch.setattr("flync.core.version_migrators.engine._get_current_flync_version", lambda: current)
    monkeypatch.setattr("flync.sdk.context.workspace_config._get_current_flync_version", lambda: current)


def _stamp_as_0_15(workspace: Path) -> None:
    config = workspace / ".flync" / "config.yaml"
    config.parent.mkdir(parents=True, exist_ok=True)
    config.write_text(OLD_VERSION, encoding="utf-8")


def _drop_bus_wiring(workspace: Path) -> None:
    """
    0.15 had no system topology for CAN and LIN: a bus was known only from the ``bus_ref`` of each interface.

    Each interface gets back the ``bus_ref`` its port is wired to, read before the wiring is removed.
    """
    bus_of_port = {}
    for kind in ("can", "lin"):
        wiring_file = workspace / "topology" / f"{kind}_topology.flync.yaml"
        if wiring_file.exists():
            for conn in yaml.safe_load(wiring_file.read_text(encoding="utf-8"))["connections"]:
                bus_of_port.update({node["ecu_port"]: conn["id"] for node in conn["nodes"]})
            wiring_file.unlink()
    for topology_file in (workspace / "ecus").glob("*/topology.flync.yaml"):
        for conn in yaml.safe_load(topology_file.read_text(encoding="utf-8")).get("connections") or []:
            bus = bus_of_port.get(conn.get("ecu_port"))
            if conn.get("type") != "ecu_port_to_controller_interface" or bus is None:
                continue
            controller = topology_file.parent / "controllers" / conn["controller"]
            for folder in (controller / "can_interfaces", controller / "lin_interfaces"):
                interface_file = folder / f"{conn['controller_interface']}.flync.yaml"
                if interface_file.exists():
                    interface_file.write_text(f"bus_ref: {bus}\n" + interface_file.read_text(encoding="utf-8"), encoding="utf-8")


def _workspace_without_ports(tmp_path: Path) -> Path:
    """The CAN/LIN example as 0.15 stored it: no CAN port, no topology connecting an interface to one, and no bus wiring."""
    source = tmp_path / "old"
    shutil.copytree(CAN_LIN_EXAMPLE, source)
    _drop_bus_wiring(source)
    ecu_dir = source / "ecus" / "can_node"
    (ecu_dir / "ports/can_ports.flync.yaml").unlink()
    (ecu_dir / "topology.flync.yaml").unlink()
    _stamp_as_0_15(source)
    return source


def test_migrating_adds_the_port_and_the_connection_and_the_workspace_loads(tmp_path):
    source = _workspace_without_ports(tmp_path)
    ecu_dir = source / "ecus" / "can_node"

    result = Migrator().run(source)

    assert "v0_15_to_0_16" in result.applied
    ports = yaml.safe_load((ecu_dir / "ports/can_ports.flync.yaml").read_text(encoding="utf-8"))
    assert [p["name"] for p in ports["can_ports"]] == ["can_node_can_p1"]
    topology = yaml.safe_load((ecu_dir / "topology.flync.yaml").read_text(encoding="utf-8"))
    assert [(c["type"], c["ecu_port"], c["controller_interface"]) for c in topology["connections"]] == [
        ("ecu_port_to_controller_interface", "can_node_can_p1", "diag_can_interface")
    ]
    wiring = yaml.safe_load((source / "topology" / "can_topology.flync.yaml").read_text(encoding="utf-8"))
    assert wiring == {"connections": [{"type": "can_bus", "id": "DiagCAN", "nodes": [{"ecu_port": "can_node_can_p1"}]}]}
    ws = FLYNCWorkspace.load_workspace("migrated", source)
    ecu = ws.flync_model.ecus[0]
    iface = ecu.controllers[0].can_interfaces[0]
    assert iface._port is ecu.can_ports[0]
    assert ecu.can_ports[0]._interface is iface
    assert ecu.can_ports[0].transceiver.type == "can_fd"  # DiagCAN runs CAN FD
    assert ecu.can_ports[0]._bus_connection is ws.flync_model.topology.can_topology.connections[0]


def test_a_second_run_changes_nothing(tmp_path):
    source = _workspace_without_ports(tmp_path)
    Migrator().run(source)
    ecu_dir = source / "ecus" / "can_node"
    files = (ecu_dir / "ports/can_ports.flync.yaml", ecu_dir / "topology.flync.yaml", source / "topology" / "can_topology.flync.yaml")
    before = {path: path.read_text(encoding="utf-8") for path in files}

    Migrator().run(source)

    assert {path: path.read_text(encoding="utf-8") for path in before} == before


def _workspace_as_0_15_stored_it(tmp_path: Path) -> Path:
    """The full example, with its gateway ECU (Ethernet and CAN) as 0.15 stored it: ``ports.flync.yaml``, no CAN port, no CAN connection."""
    source = tmp_path / "old_example"
    shutil.copytree(FLYNC_EXAMPLE, source)
    _drop_bus_wiring(source)
    for power_file in [*(source / "ecus").glob("*/power.flync.yaml"), source / "topology" / "power_planes.flync.yaml"]:
        power_file.unlink()  # power files are new in 0.16
    ecu_dir = source / "ecus" / "zonal_gateway"
    ethernet = yaml.safe_load((ecu_dir / "ports/ethernet_ports.flync.yaml").read_text(encoding="utf-8"))
    (ecu_dir / "ports/ethernet_ports.flync.yaml").unlink()
    (ecu_dir / "ports.flync.yaml").write_text(yaml.safe_dump({"ports": ethernet["ethernet_ports"]}), encoding="utf-8")
    (ecu_dir / "ports/can_ports.flync.yaml").unlink()
    topology = yaml.safe_load((ecu_dir / "topology.flync.yaml").read_text(encoding="utf-8"))
    topology["connections"] = [c for c in topology["connections"] if c["id"] != "zgw_can_p1_to_body_can_interface"]
    (ecu_dir / "topology.flync.yaml").write_text(yaml.safe_dump(topology), encoding="utf-8")
    _stamp_as_0_15(source)
    return source


def test_migrating_renames_the_ethernet_ports_file(tmp_path):
    source = _workspace_as_0_15_stored_it(tmp_path)
    ecu_dir = source / "ecus" / "zonal_gateway"

    result = Migrator().run(source)

    assert "v0_15_to_0_16" in result.applied
    assert "ecus/zonal_gateway/ports.flync.yaml" in result.removed_uris
    assert not (ecu_dir / "ports.flync.yaml").exists()
    renamed = yaml.safe_load((ecu_dir / "ports/ethernet_ports.flync.yaml").read_text(encoding="utf-8"))
    assert [p["name"] for p in renamed["ethernet_ports"]] == ["zgw_p1", "zgw_p2", "zgw_p3"]
    ecu = next(e for e in FLYNCWorkspace.load_workspace("migrated", source).flync_model.ecus if e.name == "zonal_gateway")
    assert [p.name for p in ecu.ethernet_ports] == ["zgw_p1", "zgw_p2", "zgw_p3"]
    assert [p.name for p in ecu.can_ports] == ["zonal_gateway_can_p1"]
    # The generated system topology wires the new port to its interface's bus, next to the ports that were connected already.
    assert ecu.can_ports[0].bus_name == "BodyCAN"
    assert ecu.can_ports[0]._bus_connection is not None
