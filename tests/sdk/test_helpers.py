from pathlib import Path
import pytest

from flync.sdk.helpers.generation_helpers import dump_flync_workspace
from flync.sdk.workspace.flync_workspace import FLYNCWorkspace
from .helper import folders_identical

current_dir = Path(__file__).resolve().parent


@pytest.mark.skip("Not implemented yet")
def test_generate_workspace_from_flync_object(static_flync_object):
    # will create a flync workspace folder
    workspace_name_object = "flync_workspace_from_static_object"
    concrete_static = current_dir / "generated" / workspace_name_object
    dump_flync_workspace(
        static_flync_object, concrete_static, workspace_name_object
    )


def test_load_workspace_from_flync_object(get_flync_example_path):
    workspace_name_object = "flync_workspace_from_folder"
    loaded_ws = FLYNCWorkspace.load_workspace(
        workspace_name_object, get_flync_example_path
    )
    assert loaded_ws is not None
    # To be improved.
    assert loaded_ws.flync_model is not None
    assert loaded_ws.flync_model.ecus
    assert loaded_ws.flync_model.topology
    assert loaded_ws.flync_model.topology.system_topology
    assert loaded_ws.flync_model.general
    assert loaded_ws.flync_model.general.someip_config
    assert loaded_ws.flync_model.general.tcp_profiles
    assert loaded_ws.flync_model.metadata
    assert (
        loaded_ws.flync_model.ecus[0]
        .controllers[0]
        .interfaces[0]
        .virtual_interfaces[0]
        .addresses[0]
        .sockets
    )


@pytest.mark.skip("Not implemented yet")
@pytest.mark.parametrize("load_name", ["flync_example"])
def test_roundtrip_conversion(load_name):
    workspace_name_object = "flync_workspace_from_folder"
    example_path = current_dir / "assets" / load_name
    loaded_ws = FLYNCWorkspace.load_workspace(
        workspace_name_object, example_path
    )
    assert loaded_ws is not None
    assert loaded_ws.flync_model is not None
    output_path = current_dir / "generated" / load_name
    dump_flync_workspace(
        loaded_ws.flync_model,
        output_path,
        workspace_name=workspace_name_object,
    )
    assert folders_identical(example_path, output_path)
