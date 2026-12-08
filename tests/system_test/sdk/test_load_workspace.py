import asyncio
import shutil
from pathlib import Path

import pytest
from pydantic import ValidationError

from flync.model.flync_model import FLYNCModel
from flync.sdk.workspace.flync_workspace import FLYNCWorkspace

from .helper import (
    append_yaml_content,
    entry_named,
    model_has_socket,
    patch_yaml,
    update_yaml_content,
)

# Verify loading workspace multiple times
absolute_path = Path(__file__).parents[3] / "examples" / "flync_example"


def test_load_workspace_multiple_times(tmpdir):
    for i in range(1, 4):
        destination_folder = Path(tmpdir) / f"copy{i}"
        shutil.copytree(absolute_path, destination_folder)
        workspace = FLYNCWorkspace.load_workspace("flync_example", destination_folder)
        assert workspace is not None
        assert isinstance(workspace, FLYNCWorkspace)
        if destination_folder.exists():
            shutil.rmtree(destination_folder)


# Verify workspace loads with valid absolute path
def test_load_workspace_valid_absolute_path():
    workspace = FLYNCWorkspace.load_workspace("flync_example", absolute_path)
    assert workspace is not None
    assert workspace.flync_model is not None
    assert workspace.flync_model.ecus
    assert workspace.flync_model.topology
    assert workspace.flync_model.topology.ethernet_topology
    assert workspace.flync_model.communication
    assert workspace.flync_model.communication.someip_config
    assert workspace.flync_model.communication.tcp_profiles
    assert workspace.flync_model.metadata
    assert model_has_socket(workspace)
    assert isinstance(workspace, FLYNCWorkspace)
    assert isinstance(workspace.flync_model, FLYNCModel)


# Verify workspace loads with valid relative path
relative_path = Path(Path(__file__).parent, "..", "..", "..", "examples", "flync_example")


def test_load_workspace_valid_relative_path():
    workspace = FLYNCWorkspace.load_workspace("flync_example", relative_path)
    assert workspace is not None
    assert workspace.flync_model is not None
    assert workspace.flync_model.ecus
    assert workspace.flync_model.topology
    assert workspace.flync_model.topology.ethernet_topology
    assert workspace.flync_model.communication
    assert workspace.flync_model.communication.someip_config
    assert workspace.flync_model.communication.tcp_profiles
    assert workspace.flync_model.metadata
    assert model_has_socket(workspace)
    assert isinstance(workspace, FLYNCWorkspace)
    assert isinstance(workspace.flync_model, FLYNCModel)


def test_load_workspace_valid_str_path():
    workspace = FLYNCWorkspace.load_workspace("flync_example", str(absolute_path))
    assert workspace is not None
    assert workspace.flync_model is not None
    assert workspace.flync_model.ecus
    assert workspace.flync_model.topology
    assert workspace.flync_model.topology.ethernet_topology
    assert workspace.flync_model.communication
    assert workspace.flync_model.communication.someip_config
    assert workspace.flync_model.communication.tcp_profiles
    assert workspace.flync_model.metadata
    assert model_has_socket(workspace)
    assert isinstance(workspace, FLYNCWorkspace)
    assert isinstance(workspace.flync_model, FLYNCModel)


# Verify the existence of attributes
required_attributes = [
    "name",
    "configuration",
    "documents",
    "documents_diags",
    "objects",
    "sources",
    "flync_model",
    "workspace_root",
]


@pytest.mark.parametrize("attribute", required_attributes)
def test_load_workspace_exsistence_attribute(attribute):
    workspace = FLYNCWorkspace.load_workspace("flync_example", absolute_path)
    assert hasattr(workspace, attribute), f"Workspace is missing attribute: {attribute}"


# Verify handling invalid workspace directory path
def test_load_workspace_invalid_yaml_path():
    with pytest.raises(FileNotFoundError) as exc_info:
        FLYNCWorkspace.load_workspace(
            "flync_example",
            "/path/to/nonexistent/directory",
        )

    # The loader lets the OS FileNotFoundError propagate; it references the
    # unresolved (nonexistent) workspace path.
    assert "nonexistent" in str(exc_info.value).lower()


def test_load_workspace_empty_name():
    with pytest.raises(ValueError) as exc_info:
        FLYNCWorkspace.load_workspace("", absolute_path)

    assert "workspace name" in str(exc_info.value)
    assert "invalid value" in str(exc_info.value)


def test_load_workspace_empty_path():
    with pytest.raises(ValueError) as exc_info:
        FLYNCWorkspace.load_workspace("flync_example", "")

    error_message = str(exc_info.value).lower()
    assert "workspace root" in error_message
    assert "invalid value" in error_message


# Verify handling missing mandatory directory
subfolders = [
    Path(absolute_path, "ecus"),
    *Path(absolute_path).glob("ecus/*/controllers"),
]


@pytest.mark.parametrize("subfolder", subfolders)
def test_load_workspace_missing_mandatory_folder(tmpdir, subfolder):
    destination_folder = Path(tmpdir) / "copy"
    shutil.copytree(absolute_path, destination_folder)
    shutil.rmtree(destination_folder / subfolder.relative_to(absolute_path))
    with pytest.raises(FileNotFoundError) as exc_info:
        FLYNCWorkspace.load_workspace("flync_example", destination_folder)
    # The OS FileNotFoundError propagates and references the removed mandatory folder.
    assert subfolder.name in str(exc_info.value)
    if destination_folder.exists():
        shutil.rmtree(destination_folder)


# Verify handling missing mandatory file
files = [
    Path(absolute_path, "system_metadata.flync.yaml"),
    *Path(absolute_path).glob("ecus/*/ports/ethernet_ports.flync.yaml"),
    *Path(absolute_path).glob("ecus/*/topology.flync.yaml"),
    *Path(absolute_path).glob("ecus/*/ecu_metadata.flync.yaml"),
    *Path(absolute_path).glob("ecus/*/controllers/*/ethernet_interfaces/*/interface_config.flync.yaml"),
    *Path(absolute_path).glob("ecus/*/controllers/*/controller_metadata.flync.yaml"),
]


@pytest.mark.parametrize("file", files)
def test_load_workspace_missing_mandatory_file(tmpdir, file):
    destination_folder = Path(tmpdir) / "copy"
    shutil.copytree(absolute_path, destination_folder)
    path_to_remove = destination_folder / file.relative_to(absolute_path)
    path_to_remove.unlink()
    try:
        loaded_ws = FLYNCWorkspace.load_workspace("flync_example", destination_folder)
        assert loaded_ws.load_errors != [], (
            f"Removed mandatory file '{path_to_remove.relative_to(destination_folder)}' but the "
            f"workspace still loaded with no errors. The file is not actually required for this ECU."
        )
    except ValidationError:
        pass
    if destination_folder.exists():
        shutil.rmtree(destination_folder)


# Verify handling unsupported file format
files = [
    Path(absolute_path, "system_metadata.flync.yaml"),
    *Path(absolute_path).glob("ecus/*/ports/ethernet_ports.flync.yaml"),
    *Path(absolute_path).glob("ecus/*/topology.flync.yaml"),
    *Path(absolute_path).glob("ecus/*/ecu_metadata.flync.yaml"),
    *Path(absolute_path).glob("ecus/*/controllers/*/ethernet_interfaces/*/interface_config.flync.yaml"),
    *Path(absolute_path).glob("ecus/*/controllers/*/controller_metadata.flync.yaml"),
]


@pytest.mark.parametrize("file", files)
def test_load_workspace_invalid_format(tmpdir, file):
    destination_folder = Path(tmpdir) / "copy"
    shutil.copytree(absolute_path, destination_folder)
    file_to_rename = destination_folder / file.relative_to(absolute_path)
    new_file_name = file_to_rename.name[: -len(".flync.yaml")] + "yaml"
    new_file_path = file_to_rename.with_name(new_file_name)
    file_to_rename.rename(new_file_path)
    try:
        loaded_ws = FLYNCWorkspace.load_workspace("flync_example", destination_folder)
        assert loaded_ws.load_errors != []
    except ValidationError:
        pass
    if destination_folder.exists():
        shutil.rmtree(destination_folder)


# Verify workspace loading with added image (schema/diagram)
directories = [absolute_path] + [path for path in absolute_path.rglob("*") if path.is_dir()]


# Verify handling case sensitivity for keys
def test_load_workspace_upper_key(tmpdir):
    destination_folder = Path(tmpdir) / "copy"
    shutil.copytree(absolute_path, destination_folder)
    file_to_update = (
        destination_folder
        / "ecus"
        / "eth_ecu"
        / "controllers"
        / "eth_ecu_controller1"
        / "ethernet_interfaces"
        / "eth_ecu_c1_iface1"
        / "interface_config.flync.yaml"
    )
    update_yaml_content(file_to_update, "name", "NAME")
    workspace = FLYNCWorkspace.load_workspace("flync_example", destination_folder)
    assert "Field required" in str(workspace.load_errors)
    if destination_folder.exists():
        shutil.rmtree(destination_folder)


# Malformed YAML in one interface config: each case patches the same file a different way.


@pytest.fixture
def workspace_copy(tmpdir):
    """A private copy of the example workspace, removed again after the test."""
    destination_folder = Path(tmpdir) / "copy"
    shutil.copytree(absolute_path, destination_folder)
    yield destination_folder
    if destination_folder.exists():
        shutil.rmtree(destination_folder)


def _eth_iface_config(workspace_root):
    """Path of the interface config every malformed-YAML case patches."""
    return (
        workspace_root
        / "ecus"
        / "eth_ecu"
        / "controllers"
        / "eth_ecu_controller1"
        / "ethernet_interfaces"
        / "eth_ecu_c1_iface1"
        / "interface_config.flync.yaml"
    )


@pytest.mark.parametrize(
    "mutate, messages",
    [
        pytest.param(
            lambda path: append_yaml_content(path, "\nnew_value: something\n"),
            ["new_value\n  Extra inputs are not permitted"],
            id="extra_key_value",
        ),
        pytest.param(
            lambda path: update_yaml_content(path, "  mode: mac", "mode: mac"),
            ["mii_config.sgmii.mode\n  Field required", "mode\n  Extra inputs are not permitted"],
            id="key_value_misplaced",
        ),
        pytest.param(
            # the multicast list lives on the compute node's interface, a sibling of the controller's ethernet_interfaces
            lambda path: update_yaml_content(
                path.parents[2] / "compute_nodes" / "eth_ecu_node1" / "ethernet_interfaces" / "eth_ecu_node1_eth0" / "interface_config.flync.yaml",
                "    multicast:\n      - 224.0.0.1",
                "    multicast:\n      224.0.0.1",
            ),
            ["multicast\n  Input should be a valid list"],
            id="missing_dash_in_list_item",
        ),
        pytest.param(
            lambda path: update_yaml_content(path, "name: eth_ecu_c1_iface1_viface1", "name:"),
            ["name\n  Input should be a valid string"],
            id="missing_key_value",
        ),
    ],
)
def test_load_workspace_malformed_interface_config(workspace_copy, mutate, messages):
    """A malformed interface config is reported, either through load_errors or as a raised ValidationError."""
    mutate(_eth_iface_config(workspace_copy))

    try:
        loaded_ws = FLYNCWorkspace.load_workspace("flync_example", workspace_copy)
        assert loaded_ws.load_errors != []
    except ValidationError as exc_info:
        for message in messages:
            assert message in str(exc_info)


def _assert_workspace_valid(ws: FLYNCWorkspace):
    assert ws is not None
    assert ws.flync_model is not None
    assert isinstance(ws, FLYNCWorkspace)
    # Only verify core attributes that should always be present.
    assert len(ws.flync_model.ecus) > 0, "No ECUs loaded in the workspace"
    assert ws.flync_model.topology
    assert ws.flync_model.topology.ethernet_topology
    assert ws.flync_model.communication
    assert ws.flync_model.communication.someip_config
    assert ws.flync_model.communication.tcp_profiles
    assert ws.flync_model.metadata
    # Model loaded successfully. Note: workspace may have warnings/diagnostics
    # in load_errors, but the model is still considered valid if it loads.
    assert isinstance(ws.flync_model, FLYNCModel)


# Verify loading multiple independent workspace copies sequentially
def test_load_multiple_workspaces_sync(tmpdir):
    workspaces = []
    for i in range(1, 4):
        destination = Path(tmpdir) / f"copy{i}"
        shutil.copytree(absolute_path, destination)
        ws = FLYNCWorkspace.load_workspace(f"flync_example_{i}", destination)
        workspaces.append(ws)

    for ws in workspaces:
        _assert_workspace_valid(ws)


# Verify loading multiple independent workspace copies concurrently
def test_load_multiple_workspaces_async(tmpdir):
    paths = []
    for i in range(1, 4):
        destination = Path(tmpdir) / f"copy{i}"
        shutil.copytree(absolute_path, destination)
        paths.append((f"flync_example_{i}", destination))

    async def load_all():
        tasks = [asyncio.to_thread(FLYNCWorkspace.load_workspace, name, path) for name, path in paths]
        return await asyncio.gather(*tasks)

    workspaces = asyncio.run(load_all())

    for ws in workspaces:
        _assert_workspace_valid(ws)


# Regression for the union-type diagnostics swallow:
# __try_load_union_type used to delete diagnostics whenever a union member
# returned None, including for legitimate semantic errors raised by
# @model_validator on the matched type. With Optional[FLYNCChannelConfig]
# wrapping the channels field, the cross-PDU-reference major error from
# FLYNCChannelConfig.validate_pdu_refs disappeared entirely from the result.
def test_validate_workspace_surfaces_unknown_pdu_ref(tmpdir):
    from flync.sdk.helpers.validation_helpers import validate_workspace

    destination_folder = Path(tmpdir) / "copy"
    shutil.copytree(absolute_path, destination_folder)
    diag_can = destination_folder / "communication" / "channels" / "can" / "diag_can.flync.yaml"
    with patch_yaml(diag_can) as channel:
        entry_named(channel["frames"], "Frame_EngineDiagResponse")["packed_pdus"][0]["pdu_ref"] = "nonexistent_pdu"

    result = validate_workspace(destination_folder)

    surfaced = [e for errs in result.errors.values() for e in errs if e.get("type") == "major" and "nonexistent_pdu" in (e.get("msg") or "")]
    assert surfaced, f"Expected major error about unknown PDU 'nonexistent_pdu', got: {dict(result.errors)}"

    if destination_folder.exists():
        shutil.rmtree(destination_folder)


def _set_last_multidrop_node_id(topology):
    segment = next(c for c in topology["connections"] if c.get("type") == "ethernet_multidrop")
    segment["nodes"][-1]["node_id"] = 300


def _add_unknown_key(topology):
    topology["connections"][0]["unknown_key"] = 1


# Regression for the Optional[Model] diagnostics swallow: a schema mismatch inside an existing document of an
# Optional[Model] field made __try_load_union_type treat the document as "the wrong union member", although the
# union has no other member. The field silently became None, and only the consequences (unconnected ports, a missing
# topology) were reported, never the mistake itself.
@pytest.mark.parametrize(
    "document, patch, written",
    [
        pytest.param("topology/ethernet_topology.flync.yaml", _set_last_multidrop_node_id, "node_id: 300", id="system-topology"),
        pytest.param("ecus/eth_ecu/topology.flync.yaml", _add_unknown_key, "unknown_key: 1", id="internal-topology"),
    ],
)
def test_validate_workspace_surfaces_a_schema_error_in_an_optional_document(tmpdir, document, patch, written):
    from flync.sdk.helpers.validation_helpers import validate_workspace

    destination_folder = Path(tmpdir) / "copy"
    shutil.copytree(absolute_path, destination_folder)
    with patch_yaml(destination_folder / document) as data:
        patch(data)
    line = next(number for number, text in enumerate((destination_folder / document).read_text().splitlines(), 1) if written in text)

    result = validate_workspace(destination_folder)

    assert not result.passed
    reported = [err for err in result.errors.get(document, []) if err.get("type") != "warning"]
    assert reported, f"expected the schema error of {document}, got: {dict(result.errors)}"
    assert line in [(err.get("ctx") or {}).get("line") for err in reported]


def test_load_with_object_mapping_survives_a_rejected_list_item(tmpdir):
    from flync.sdk.context.workspace_config import WorkspaceConfiguration

    destination_folder = Path(tmpdir) / "copy"
    shutil.copytree(absolute_path, destination_folder)
    node_file = destination_folder / "ecus" / "j1939_brake" / "controllers" / "jb1_controller" / "can_interfaces" / "j1939_brake_node.flync.yaml"
    with patch_yaml(node_file) as node:
        node["j1939_receiver_frames"] = [{**node["j1939_receiver_frames"][0], "unknown_key": 1}]

    config = WorkspaceConfiguration(map_objects=True, migration_mode="off")
    workspace = FLYNCWorkspace.safe_load_workspace("flync_example", destination_folder, workspace_config=config)

    doc_id = node_file.relative_to(destination_folder).as_posix()
    assert workspace.documents_diags[doc_id], "the rejected frame reference must be reported"
    ecu = next(e for e in workspace.flync_model.ecus if e.name == "j1939_brake")
    iface = next(i for c in ecu.controllers for i in c.can_interfaces if i.name == "j1939_brake_node")
    assert iface.j1939_receiver_frames == []
