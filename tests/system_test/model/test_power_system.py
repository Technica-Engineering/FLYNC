"""System tests of the power and wake-up checks that need a complete system: NM groups, relevance bits, and CAN buses and their frames."""

import shutil

import pytest
import yaml

from flync.sdk.workspace.flync_workspace import FLYNCWorkspace
from tests.example_paths import FLYNC_EXAMPLE_EXPERIMENTAL


def _finding_ids(workspace_path):
    """Load *workspace_path* and return ``(model_built, ids of all errors and warnings)``."""
    output = FLYNCWorkspace.safe_load_workspace("power", workspace_path)
    return output.flync_model is not None, sorted(
        finding["ctx"]["error_id"] for finding in output.load_errors if "error_id" in finding.get("ctx", {})
    )


@pytest.fixture
def workspace(tmp_path):
    """A private copy of the experimental example, so a test can edit its power files."""
    target = tmp_path / "workspace"
    shutil.copytree(FLYNC_EXAMPLE_EXPERIMENTAL, target)
    return target


def _edit_power(workspace, ecu, edit):
    """Apply *edit* to the parsed ``power.flync.yaml`` of *ecu* and write it back."""
    path = workspace / "ecus" / ecu / "power.flync.yaml"
    data = yaml.safe_load(path.read_text())
    edit(data)
    path.write_text(yaml.safe_dump(data, sort_keys=False))


def test_example_has_no_power_findings(workspace):
    built, ids = _finding_ids(workspace)
    assert built
    assert not [error_id for error_id in ids if "-PWR-" in error_id]


def test_active_in_relevance_bit_must_be_a_flag_of_the_nm_pdu(workspace):
    def edit(data):
        data["power_outputs"][0]["active_in"]["relevance_bits"] = ["NotABit"]
        data["power_outputs"][0]["default_state"] = "off"

    _edit_power(workspace, "zonal_gateway", edit)
    _, ids = _finding_ids(workspace)
    assert "FLYNC-PWR-MAJ-REF-516" in ids


def _can_wake(data, name):
    """Return the CAN wake input or output called *name* of a parsed power file."""
    return next(wake for wake in [*data["wake_inputs"], *data["wake_outputs"]] if wake["name"] == name)


def test_can_wake_port_must_be_a_can_port_of_the_ecu(workspace):
    _edit_power(workspace, "zonal_gateway", lambda data: _can_wake(data, "wake_can").update(port="body_can"))
    _, ids = _finding_ids(workspace)
    assert "FLYNC-PWR-MAJ-REF-520" in ids


def test_lin_wake_port_must_be_a_lin_port_of_the_ecu(workspace):
    _edit_power(workspace, "body_ecu", lambda data: _can_wake(data, "wake_lin").update(port="zgw_can_p1"))
    _, ids = _finding_ids(workspace)
    assert "FLYNC-PWR-MAJ-REF-520" in ids


def test_can_wake_output_frame_must_be_a_frame_of_the_bus(workspace):
    _edit_power(workspace, "zonal_gateway", lambda data: _can_wake(data, "wake_can_out")["wake_frames"][0].update(frame_ref=0x7FF))
    _, ids = _finding_ids(workspace)
    assert "FLYNC-PWR-MAJ-REF-523" in ids


def test_can_wake_filter_must_match_a_frame_of_the_bus(workspace):
    _edit_power(workspace, "can_node_1", lambda data: _can_wake(data, "wake_can")["wake_filters"][0].update(can_id=0x7FF))
    _, ids = _finding_ids(workspace)
    assert "FLYNC-PWR-MAJ-REF-524" in ids
