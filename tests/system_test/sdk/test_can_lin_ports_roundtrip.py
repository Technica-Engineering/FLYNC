"""SDK round trip of ``ports/can_ports.flync.yaml`` / ``ports/lin_ports.flync.yaml`` and the CAN wiring: load -> save -> reload keeps them."""

import shutil
from pathlib import Path

import yaml

from flync.sdk.workspace.flync_workspace import FLYNCWorkspace

CAN_LIN_EXAMPLE = Path(__file__).parents[3] / "examples" / "can_lin_example"


def test_can_and_lin_ports_survive_save_and_reload(tmp_path):
    source = tmp_path / "source"
    shutil.copytree(CAN_LIN_EXAMPLE, source)
    ecu_dir = source / "ecus" / "can_node"
    # The example already carries ports/can_ports.flync.yaml and a port on its CAN interface; add a LIN port file on top.
    (ecu_dir / "ports/lin_ports.flync.yaml").write_text(
        "lin_ports:\n  - name: cn_lin_p1\n    transceiver:\n      max_baud_rate: 10400\n", encoding="utf-8"
    )

    loaded = FLYNCWorkspace.load_workspace("ports_ws", source)
    ecu = loaded.flync_model.ecus[0]
    assert [(p.name, p.transceiver.type, p.transceiver.max_baud_rate) for p in ecu.can_ports] == [("cn_can_p1", "can_fd", 2_000_000)]
    assert [(p.name, p.transceiver.max_baud_rate) for p in ecu.lin_ports] == [("cn_lin_p1", 10_400)]
    assert ecu.controllers[0].can_interfaces[0]._port is ecu.can_ports[0]

    saved_path = tmp_path / "saved"
    saved = FLYNCWorkspace.load_model(flync_model=loaded.flync_model, workspace_name="ports_ws", file_path=saved_path)
    saved.generate_configs()
    saved_ecu_dir = saved_path / "ecus" / "can_node"
    assert yaml.safe_load((saved_ecu_dir / "ports/can_ports.flync.yaml").read_text(encoding="utf-8")) == {
        "can_ports": [{"name": "cn_can_p1", "transceiver": {"type": "can_fd", "max_baud_rate": 2_000_000}}]
    }
    assert yaml.safe_load((saved_ecu_dir / "ports/lin_ports.flync.yaml").read_text(encoding="utf-8")) == {
        "lin_ports": [{"name": "cn_lin_p1", "transceiver": {"max_baud_rate": 10_400}}]
    }
    wiring = "topology/can_topology.flync.yaml"
    assert yaml.safe_load((saved_path / wiring).read_text(encoding="utf-8")) == yaml.safe_load((source / wiring).read_text(encoding="utf-8"))

    reloaded = FLYNCWorkspace.load_workspace("ports_ws", saved_path)
    assert reloaded.flync_model.model_dump(by_alias=False) == loaded.flync_model.model_dump(by_alias=False)
