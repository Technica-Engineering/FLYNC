""" Base Utils that can be useful throughout the whole Flync Library and toolchain. """

from pathlib import Path

import yaml
from rich import print as rprint

from flync.flync_model import FlyncModel


def read_yaml(path:str ):
    """Read a YAML file.

    Args:
        path (str): Path to the YAML file

    Raises:
        ValueError: If path is not for YAML file.

    Returns:
        Any: Retrieved data from YAML.
    """
    if not (path.endswith(".yaml") or path.endswith(".yml")):
        raise ValueError ("Not a YAML file!")
    try: 
        with open(path, "r") as yml:
            return yaml.safe_load(yml)
    except Exception as e:
        rprint(f"[red]{e}[/red]")
        
        
def write_to_file(data, outfile: str = "exports/generated.yaml"):
    """Simply write some data to a file.

    Args:
        data (Any): Data to write to the file
        outfile (str, optional): Path to the file. Defaults to "exports/generated.yaml".
    """

    try: 
        with open(outfile, 'w') as f:
            f.write(data)
    except Exception as e:
        rprint(f"[red]{e}[/red]")


def get_yaml_paths(base_path: str):
    base_path = Path(base_path)
    path_list = []
    if base_path.is_dir():
        for ending in ["*.yaml", "*.yml"]:
            path_list += [f.resolve().as_posix() for f in base_path.rglob(ending)]
    elif base_path.is_file() and base_path.suffix in [".yaml", ".yml"]:
        path_list.append(base_path.absolute().as_posix())

    return path_list


def yamlconfig_to_model(flync_config_path:str) -> FlyncModel:
    """ Method to get a Flync Model as a python object from a config path containing the yaml files.

    Args:
        flync_config_path (str): _description_

    Returns:
        FlyncModel: _description_
    """
    ...

if __name__ == "__main__":
    rprint(len(get_yaml_paths("examples/flync_basic_example")))