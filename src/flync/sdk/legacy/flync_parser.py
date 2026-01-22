import argparse
import logging
from pathlib import Path

from pydantic import ValidationError

from flync.model.flync_4_ecu.ecu import Ecu
from flync.model.flync_4_general_configuration.flync_general import (
    FlyncGeneralConfig,
)
from flync.model.flync_4_metadata.metadata import SystemMetadata
from flync.model.flync_4_topology.system_topology import (
    FlyncTopology,
    SystemTopology,
)
from flync.model.flync_model import FlyncModel
from flync.core.utils.constants import Colors as color

logging.basicConfig(level=logging.INFO)


# TODO work on console outputs for validation.


def load_ecus(base_dir) -> list[Ecu]:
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
                ecu = Ecu.load_from_folder(ecu_path.name, base_dir)
                ecus.append(ecu)
                logging.info(f"Successfully loaded ECU: {ecu.name}")
            except (ValueError, ValidationError) as e:
                ecu_validation_fails.append(ecu_path.name)
                logging.warning(
                    f"{color.YELLOW.value} "
                    f"Validation error in ECU {ecu_path.name}: {e} "
                    f"{color.RESET.value}"
                )

    return ecus, ecu_validation_fails


def load_flync_topology(base_dir) -> SystemTopology:
    """Load the system topology from the Topology directory."""
    flync_topology = None
    if not isinstance(base_dir, Path):
        base_dir = Path(base_dir)
    try:
        flync_topology = FlyncTopology.load_from_folder(base_dir)
        logging.info("Successfully loaded Flync Topology")
    except Exception as e:
        raise ValueError(
            f"{color.RED.value}"
            f"Validation error in System Topology. "
            f"Cannot continue parsing: {e}."
            f"{color.RESET.value}"
        )
    return flync_topology


def load_flync_metadata(base_dir) -> SystemMetadata:
    if not isinstance(base_dir, Path):
        base_dir = Path(base_dir)
    info = None
    try:
        info = SystemMetadata.load_from_folder(base_dir)
        logging.info("Successfully loaded Metadata")
    except Exception as e:
        logging.warning(
            f"{color.RED.value} "
            f"Validation error in Metadata: {e}"
            f"{color.RESET.value}"
        )
    return info


def load_general_config(base_dir):
    if not isinstance(base_dir, Path):
        base_dir = Path(base_dir)
    general_config = None
    try:
        general_config = FlyncGeneralConfig.load_from_folder(base_dir)
        logging.info("Successfully loaded General config")
    except (ValueError, ValidationError) as e:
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


def get_vsm_config(ecus):
    vsm_master_config = []
    power_distributor_config = []
    for ecu in ecus:  # FIXME too much nesting: bad coding style
        for controller in ecu.controllers:
            for interface in controller.interfaces:
                for v_int in interface.virtual_interfaces:
                    for address in v_int.addresses:
                        for socket in address.sockets:
                            for deployment in socket.deployments:
                                if (
                                    deployment.deployment_type
                                    == "power_distributor"
                                ):
                                    key = (
                                        ecu.name
                                        + "."
                                        + controller.name
                                        + "."
                                        + interface.name
                                        + "."
                                        + v_int.name
                                        + "."
                                        + str(address.address)
                                        + "."
                                        + socket.name
                                    )
                                    value = deployment
                                    value = deployment
                                    power_distributor_config.append(
                                        {key: value}
                                    )

            for interface in controller.interfaces:
                for v_int in interface.virtual_interfaces:
                    for address in v_int.addresses:
                        for socket in address.sockets:
                            for deployment in socket.deployments:
                                if (
                                    deployment.deployment_type
                                    == "vsm_consumer"
                                ):
                                    key = (
                                        ecu.name
                                        + "."
                                        + controller.name
                                        + "."
                                        + interface.name
                                        + "."
                                        + v_int.name
                                        + "."
                                        + str(address.address)
                                        + "."
                                        + socket.name
                                    )
                                    value = deployment
                                    vsm_master_config.append({key: value})
    power_distributor = {"power_distributor": power_distributor_config}
    vsm_master_config.append(power_distributor)
    for ecu in ecus:
        for controller in ecu.controllers:
            for interface in controller.interfaces:
                for vint in interface.virtual_interfaces:
                    for address in vint.addresses:
                        for socket in address.sockets:
                            for deployment in socket.deployments:
                                if deployment.deployment_type == "vsm_master":
                                    interface._vsm_master_config = (
                                        vsm_master_config
                                    )
                            for deployment in socket.deployments:
                                if deployment.deployment_type == "vsm_master":
                                    interface._vsm_master_config = (
                                        vsm_master_config
                                    )
    return ecus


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
        raise ValueError(
            f"{color.RED.value}"
            f"Validation errors in the following ECUs "
            f"{ecu_validation_fails} cannot continue parsing."
            f"{color.RESET.value}"
        )

    ecus = get_vsm_config(ecus)

    # Third Step: Parse the system topology
    topology = load_flync_topology(base_dir=base_dir)

    # Fourth step: Parse the metadata
    info = load_flync_metadata(base_dir=base_dir)

    # Fifth step: Make the FLYNC model
    conf_model = FlyncModel.build_model(general, ecus, topology, info)
    return conf_model


if __name__ == "__main__":
    args = parse_arguments()
    load_model(args=args)
