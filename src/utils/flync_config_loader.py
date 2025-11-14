"""
Loader to create FLYNC Python Objects from a yaml file (or from a path containing yaml files).
The loader utilizes the FLYNC_CONFIG_SCHEMA to map yaml to Flync Model.
"""

import fnmatch
from pathlib import Path

from rich import print as rprint

from utils.base_utils import get_yaml_paths, read_yaml
from utils.flync_config_schema import FLYNC_CONFIG_SCHEMA

DEBUG = False


def _get_matches(files: list, pattern: str):
    return [f for f in files if fnmatch.fnmatch(f, pattern)]


def load_flync_config(base_path: str):
    rprint(f"Loading flync config from {base_path} ...")
    base_path = Path(base_path)
    all_files = get_yaml_paths(base_path)
    if DEBUG:
        rprint(all_files)
    config = {}

    for entry in FLYNC_CONFIG_SCHEMA.entries:  # TODO loop over files instead of schema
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
            # TODO: Add logic to map Flync class to yaml key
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
                f">> Validated [green]{Path(matched_files[0]).stem}[/green] successfully!"
            )

    return config


if __name__ == "__main__":
    config = load_flync_config(
        Path("examples/flync_basic_example")
    )  # Validate the whole Model
    # config = load_flync_config(Path("examples/mac_sec_config_example")) # Validate the whole Model
    # config = load_flync_config(Path("examples/flync_basic_example/ecus")) # Validate all ECUs
    # config = load_flync_config(Path("examples/flync_basic_example/ecus/ecu1")) # Validate just one ECU
    # config = load_flync_config(Path("examples/flync_basic_example/ecus/ecu1/controllers")) # Validate all controllers of ECU1
    # config = load_flync_config(Path("examples/flync_basic_example/someip")) # Validate SOMEIP config
    # config = load_flync_config(Path("examples/flync_basic_example/ecus/ecu1/switches/switch1.yaml")) # Validate one file
    # config = load_flync_config(Path("examples/flync_basic_example/ecus/ecu1/info.yml")) # Validate another file
    # config = load_flync_config(Path("examples/mac_sec_config_example/ecus/ecu1/controllers/ecu1_controller1.yaml")) # Validate one file
