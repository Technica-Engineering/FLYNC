import os
import logging
import argparse
from pathlib import Path
import pydantic_yaml
from pydantic import ValidationError
from flync.flync_4_ecu.ecu import Ecu
from flync.flync_4_topology.system_topology import SystemTopology
from flync.flync_model import FlyncModel
from flync.flync_4_someip.service_interface import FireAndForgetMethod
from flync.flync_4_general_configuration.flync_general import FlyncGeneralConfig
from flync.flync_4_general_configuration.flync_general import FlyncGeneralConfig
from flync.flync_4_metadata.info import MetadataFlync
from flync.flync_4_vsm.vsm import States
from flync.flync_4_topology.system_topology import FlyncTopology
import logging, yaml

RED = "\033[91m"  # bright red ( validation error in one of the system level directory while loading the model)
YELLOW = "\033[93m"  # bright yellow( Details about the validation error in any of the component. For e.g. ecu or controloller)
GREEN = "\033[92m"  # bright green
ORANGE = "\033[38;5;208m"  # orange (256‑color mode) (Validation error that are warnings and skip the parsing of that component and skips to the next without actually breaking the model)
RESET = "\033[0m"  # reset to default terminal colour
logging.basicConfig(level=logging.INFO)


def load_ecus(base_dir) -> list[Ecu]:
    """Load all ECU configurations from their respective directories."""
    if not isinstance(base_dir, Path):
        base_dir = Path(base_dir)
    ecu_dir = base_dir / "ecus"
    ecus = []
    if not ecu_dir.exists():
        raise ValidationError(
            f"{RED}Validation error in ECUs: 'ecus' folder not found{RESET}"
        )
    ecu_validation_fails = []
    for ecu_path in ecu_dir.iterdir():
        if ecu_path.is_dir():
            try:
                ecu = Ecu.load_from_folder(
                    ecu_path.name, base_dir
                )  # Pass BASE_DIR dynamically
                ecus.append(ecu)
                logging.info(f"Successfully loaded ECU: {ecu.name}")
            except (ValueError, ValidationError) as e:
                ecu_validation_fails.append(ecu_path.name)
                logging.warning(
                    f"{YELLOW} Validation error in ECU {ecu_path.name}: {e} {RESET}"
                )

    return ecus, ecu_validation_fails


def load_flync_topology(base_dir) -> SystemTopology:
    """Load the system topology from the Topology directory."""
    flync_topology = None
    if not isinstance(base_dir, Path):
        base_dir = Path(base_dir)
    try:
        flync_topology = FlyncTopology.load_from_folder(base_dir)
        logging.info(f"Successfully loaded Flync Topology")
    except Exception as e:
        raise ValueError(
            f"{RED}Validation error in System Topology. Cannot continue parsing: {e}. {RESET}"
        )
    return flync_topology


def load_flync_metadata(base_dir) -> MetadataFlync:

    if not isinstance(base_dir, Path):
        base_dir = Path(base_dir)
    info = None
    try:
        info = MetadataFlync.load_from_folder(base_dir)
        logging.info(f"Successfully loaded Metadata")
    except Exception as e:
        logging.warning(f"{RED} Validation error in Metadata: {e} {RESET}")
    return info


def load_general_config(base_dir):
    if not isinstance(base_dir, Path):
        base_dir = Path(base_dir)
    general_config = None
    try:
        general_config = FlyncGeneralConfig.load_from_folder(base_dir)
        logging.info(f"Successfully loaded General config")
    except (ValueError, ValidationError) as e:
        logging.warning(f"{RED}Validation error in General Config: {e} {RESET}")
    return general_config


def parse_arguments():
    parser = argparse.ArgumentParser(description="Parsing FLYNC")
    parser.add_argument("example", help="Example FLYNC path")
    args = parser.parse_args()
    return args


def get_vsm_config(ecus):
    vsm_master_config = []
    power_distributor_config = []
    for ecu in ecus:
        for controller in ecu.controllers:
            for interface in controller.interfaces:
                for v_int in interface.virtual_interfaces:
                    for address in v_int.addresses:
                        for socket in address.sockets:
                            for deployment in socket.deployments:
                                if deployment.deployment_type == "power_distributor":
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
                                    power_distributor_config.append({key: value})

            for interface in controller.interfaces:
                for v_int in interface.virtual_interfaces:
                    for address in v_int.addresses:
                        for socket in address.sockets:
                            for deployment in socket.deployments:
                                if deployment.deployment_type == "vsm_consumer":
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
                                    interface._vsm_master_config = vsm_master_config
                            for deployment in socket.deployments:
                                if deployment.deployment_type == "vsm_master":
                                    interface._vsm_master_config = vsm_master_config
    return ecus


def load_model(base_dir=None, args=None):
    """Main function to load all ECUs and system topology, and validate the input model"""

    if base_dir is not None:
        base_dir = Path(base_dir)
    else:
        base_dir = Path(args.example)

    # First Step: Parse all the general config
    general = load_general_config(base_dir=base_dir)

    # Second Step: Parse all the ECUs.
    ecus, ecu_validation_fails = load_ecus(base_dir=base_dir)
    if len(ecu_validation_fails) != 0:
        raise ValueError(
            f"{RED} Validation errors in the following ECUs {ecu_validation_fails} cannot continue parsing. {RESET}"
        )

    ecus = get_vsm_config(ecus)

    # Third Step: Parse the system topology
    topology = load_flync_topology(base_dir=base_dir)

    # Fourth step: Parse the metadata
    info = load_flync_metadata(base_dir=base_dir)

    # Fifth step: Make the FLYNC model
    conf_model = FlyncModel.build_model(general, ecus, topology, info)
    f = FireAndForgetMethod(
            name="r&r", method_id=0x123, input_parameters=[]
        )
    yaml_representation = pydantic_yaml.to_yaml_str(f)
    print(yaml_representation)
    from_yaml = pydantic_yaml.parse_yaml_raw_as(
        FireAndForgetMethod, yaml_representation
    )
    assert from_yaml.model_dump() == f.model_dump()
    return conf_model


if __name__ == "__main__":
    args = parse_arguments()
    load_model(args=args)
