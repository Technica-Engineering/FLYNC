"""
The internal tooling of FLYNC provides a loader that collects a
YAML-configuration directory or file as well as all available models of FLYNC
and returns FLYNC objects.
Based on the FLYNC_CONFIG_SCHEMA the directory structure of the
AML-configuration is mapped to the correct Pydantic classes.
"""

import fnmatch
from pathlib import Path

from rich import print as rprint

from flync.model.flync_model import FLYNCModel
from flync.core.utils.base_utils import get_yaml_paths, read_yaml
from flync.core.utils.flync_config_schema import FLYNC_CONFIG_SCHEMA

DEBUG = False


def _get_matches(files: list, pattern: str) -> dict[str, FLYNCModel]:
    return [f for f in files if fnmatch.fnmatch(f, pattern)]


def load_flync_config(base_path: str):
    """Load the FLYNC Configuration YAML from a path.

    Args:
        base_path (str):
            path to a directory of FLYNC configurations or to one FLYNC file.

    Returns:
        dict[str, FLYNCModel]: Dictionary of name + FLYNC Object.
    """
    rprint(f"Loading flync config from {base_path} ...")
    base_path = Path(base_path)
    all_files = get_yaml_paths(base_path)
    if DEBUG:
        rprint(all_files)
    config = {}

    # TODO loop over files instead of schema
    for entry in FLYNC_CONFIG_SCHEMA.entries:
        pattern = entry.pattern
        model = entry.model
        multiple = entry.multiple
        mandatory = entry.mandatory
        yaml_key = entry.yaml_key

        matched_files = _get_matches(all_files, pattern)
        if DEBUG:
            rprint(f"Found {len(matched_files)} matches for {model.__name__}!")

        if not matched_files:
            continue

        if yaml_key:
            if DEBUG:
                rprint(f"key: {yaml_key}")
            # TODO: Add logic to map FLYNC class to yaml key
            # if its a list, break it down. If not map directly
            continue

        if mandatory:
            pass

        if multiple:
            group = []
            for rel_path in matched_files:
                file_path = base_path / rel_path
                name = Path(rel_path).stem
                data = read_yaml(str(file_path))
                obj = model(**data)
                group.append(obj)
                model.model_validate(obj)
                rprint(f">> Validated [green]{name}[/green] successfully!")
            config[model.__name__] = group
        else:
            file_path = base_path / matched_files[0]
            data = read_yaml(str(file_path))
            config[model.__name__] = entry.model(**data)
            rprint(
                f">> Validated [green]{Path(matched_files[0]).stem}"
                f"[/green] successfully!"
            )

    return config


if __name__ == "__main__":
    config = load_flync_config(
        Path("examples/flync_basic_example")
    )  # Validate the whole Model
    # config = load_flync_config(
    #     Path("examples/mac_sec_config_example")
    # )  # Validate the whole Model
    # config = load_flync_config(
    #     Path("examples/flync_basic_example/ecus")
    # )  # Validate all ECUs
    # config = load_flync_config(Path(
    #     "examples/flync_basic_example/ecus/ecu1")
    # )  # Validate just one ECU
    # config = load_flync_config(Path(
    #     "examples/flync_basic_example/ecus/ecu1/controllers")
    # )  # Validate all controllers of ECU1
    # config = load_flync_config(
    #     Path("examples/flync_basic_example/someip")
    # )  # Validate SOMEIP config
    # config = load_flync_config(Path(
    #     "examples/flync_basic_example/ecus/ecu1/switches/switch1.yaml")
    # )  # Validate one file
    # config = load_flync_config(Path(
    #     "examples/flync_basic_example/ecus/ecu1/info.yml")
    # )  # Validate another file
    # config = load_flync_config(Path(
    #     "examples/mac_sec_config_example/ecus/ecu1/controllers/"
    #     "ecu1_controller1.yaml")
    # )  # Validate one file
