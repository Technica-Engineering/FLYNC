"""Base Utils that can be useful throughout the whole Flync Library and toolchain."""

from pathlib import Path

import yaml
from typing import Union
import os
from rich import print as rprint


def read_yaml(path: Union[str, os.PathLike, Path]):
    """Read a YAML file.

    Args:
        path (str): Path to the YAML file

    Raises:
        ValueError: If path is not for YAML file.

    Returns:
        Any: Retrieved data from YAML.
    """
    if not isinstance(path, Path):
        path = Path(path)
    if not path.exists():
        raise FileNotFoundError(f"{path} not existent!")

    if not path.suffix in [".yaml", ".yml"]:
        raise ValueError("Not a YAML file!")
    try:
        with open(path, "r", encoding="utf-8") as yml:
            file = yaml.safe_load(yml)
            rprint(f"[green]File Loaded: {path}[/green]")
            return file
    except Exception as e:
        rprint(f"[red]{e}[/red]")


def write_to_file(data, outfile: str = "exports/generated.yaml"):
    """Simply write some data to a file.

    Args:
        data (Any): Data to write to the file
        outfile (str, optional): Path to the file. Defaults to "exports/generated.yaml".
    """

    try:
        with open(outfile, "w") as f:
            f.write(data)
    except Exception as e:
        rprint(f"[red]{e}[/red]")


def get_yaml_paths(base_path: Union[str, os.PathLike]) -> list:
    """Collect absolute paths to yaml files from a base_path.

    Args:
        base_path (Union[str, os.PathLike]): Base Path to Flync Config.

    Returns:
        list: List of absolute file paths to yaml files.
    """
    base_path = Path(base_path)
    path_list = []
    if base_path.is_dir():
        for ending in ["*.yaml", "*.yml"]:
            path_list += [f.resolve().as_posix() for f in base_path.rglob(ending)]
    elif base_path.is_file() and base_path.suffix in [".yaml", ".yml"]:
        path_list.append(base_path.absolute().as_posix())

    return path_list


if __name__ == "__main__":
    rprint(len(get_yaml_paths("examples/flync_basic_example")))
