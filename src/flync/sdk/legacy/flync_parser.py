import argparse
import logging
from pathlib import Path
from typing import Optional

from pydantic import ValidationError

from flync.core.utils.constants import Colors as color
from flync.model.flync_4_ecu.ecu import ECU
from flync.model.flync_4_general_configuration.flync_general import (
    FLYNCGeneralConfig,
)
from flync.core.datatypes.exceptions import err_major
from flync.model.flync_4_metadata.metadata import SystemMetadata
from flync.model.flync_4_topology.system_topology import FLYNCTopology
from flync.model.flync_model import FLYNCModel

logging.basicConfig(level=logging.INFO)


# TODO work on console outputs for validation.


def load_ecus(base_dir) -> tuple[list[ECU], list]:
    """Load all ECU configurations from their respective directories."""
    if not isinstance(
        base_dir, Path
    ):  # FIXME duplicated in all load functions
        base_dir = Path(base_dir)
    ecu_dir = base_dir / "ecus"
    ecus = []
    if not ecu_dir.exists():
        raise ValidationError(
            f"{color.RED.value}Validation error in ECUs: 'ecus' folder "
            f"not found{color.RESET.value}"
        )
    ecu_validation_fails = []
    for ecu_path in ecu_dir.iterdir():
        if ecu_path.is_dir():
            try:
                ecu = ECU.load_from_folder(ecu_path.name, base_dir)
                ecus.append(ecu)
                logging.info(f"Successfully loaded ECU: {ecu.name}")
            except ValueError as e:
                ecu_validation_fails.append(ecu_path.name)
                logging.warning(
                    f"{color.YELLOW.value} "
                    f"Validation error in ECU {ecu_path.name}: {e} "
                    f"{color.RESET.value}"
                )

    return ecus, ecu_validation_fails


def load_flync_topology(base_dir) -> FLYNCTopology:
    """Load the system topology from the Topology directory."""
    flync_topology = None
    if not isinstance(base_dir, Path):
        base_dir = Path(base_dir)
    try:
        flync_topology = FLYNCTopology.load_from_folder(base_dir)
        logging.info("Successfully loaded FLYNC Topology")
    except ValueError as e:
        raise err_major(
            f"{color.RED.value}"
            f"Validation error in System Topology. "
            f"Cannot continue parsing: {e}."
            f"{color.RESET.value}"
        )
    return flync_topology


def load_flync_metadata(base_dir) -> Optional[SystemMetadata]:
    """Load the system metadata from the root directory."""
    if not isinstance(base_dir, Path):
        base_dir = Path(base_dir)
    info = None
    try:
        info = SystemMetadata.load_from_folder(base_dir)
        logging.info("Successfully loaded Metadata")
        return info
    except ValueError as e:
        logging.warning(
            f"{color.RED.value} "
            f"Validation error in Metadata: {e}"
            f"{color.RESET.value}"
        )
    return info


def load_general_config(base_dir):
    """Load the General Config from the root directory."""
    if not isinstance(base_dir, Path):
        base_dir = Path(base_dir)
    general_config = None
    try:
        general_config = FLYNCGeneralConfig.load_from_folder(base_dir)
        logging.info("Successfully loaded General config")
    except (ValueError, FileNotFoundError) as e:
        logging.warning(
            f"{color.RED.value}"
            f"Validation error in General Config: {e} "
            f"{color.RESET.value}"
        )
    return general_config


def parse_arguments():
    parser = argparse.ArgumentParser(description="Parsing FLYNC")
    parser.add_argument("example", help="Example FLYNC path")
    args = parser.parse_args()
    return args


def load_model(base_dir=None, args=None):
    """Main function to load all ECUs and system topology, and validate the
    input model"""

    if base_dir is not None:
        base_dir = Path(base_dir)
    else:
        # FIXME non-existent path is not handled
        base_dir = Path(args.example)

    # First Step: Parse all the general config
    general = load_general_config(base_dir=base_dir)

    # Second Step: Parse all the ECUs.
    ecus, ecu_validation_fails = load_ecus(base_dir=base_dir)
    # FIXME wrong place. this should already be raised in ECU validation
    if len(ecu_validation_fails) != 0:
        raise err_major(
            f"{color.RED.value}"
            f"Validation errors in the following ECUs "
            f"{ecu_validation_fails} cannot continue parsing."
            f"{color.RESET.value}"
        )

    # Third Step: Parse the system topology
    topology = load_flync_topology(base_dir=base_dir)

    # Fourth step: Parse the metadata
    info = load_flync_metadata(base_dir=base_dir)

    # Fifth step: Make the FLYNC model
    conf_model = FLYNCModel.build_model(general, ecus, topology, info)
    return conf_model


if __name__ == "__main__":
    args = parse_arguments()
    load_model(args=args)
