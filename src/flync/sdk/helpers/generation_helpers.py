import pathlib

from flync.model.flync_model import FlyncModel
from flync.sdk.workspace.flync_workspace import FlyncWorkspace


def dump_flync_workspace(
    flync_model: FlyncModel,
    output_path: str | pathlib.Path,
    workspace_name: str | None,
) -> None:
    """Generate a Flync workspace from a Flync object.

    Args:
        flync_object (FlyncModel):
            The Flync object to generate the workspace from.
        output_path (str | pathlib.Path):
            The path where the workspace will be created.

    Returns:
        None
    """

    ws = FlyncWorkspace.load_from_model(
        flync_model, workspace_name, output_path
    )
    ws.save_to_disk()
