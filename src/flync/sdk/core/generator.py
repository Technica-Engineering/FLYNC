import pathlib

from flync.core.annotations.external import External
from flync.core.base_models.base_model import FLYNCBaseModel
from flync.sdk.core.utils import get_metadata


def dump_flync_object(
    flync_object: FLYNCBaseModel, output_path: str | pathlib.Path
) -> None:
    """Generate a FLYNC workspace from a FLYNC object.

    Args:
        flync_object (FLYNCModel):
            The FLYNC object to generate the workspace from.
        output_path (str | pathlib.Path):
            The path where the workspace will be created.

    Returns:
        None
    """
    for field_name, field_info in flync_object.model_fields.items():
        external: External | None = get_metadata(field_info.metadata, External)
        if external is not None:
            # field will need to be added to to a new separate document
            # external.path =
            dump_flync_object(
                getattr(flync_object, field_name), output_path / external.path
            )
        else:
            # field will be added to the current object and exported in
            # the current document
            pass
