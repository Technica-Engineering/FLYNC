import os
import logging
import argparse
from pathlib import Path
import pydantic_yaml
from pydantic import ValidationError
from flync.flync_4_ecu.ecu import Ecu
from flync.flync_4_topology.system_topology import SystemTopology
from flync.flync_model import FlyncModel
from flync.flync_4_someip.service_interface import (
    ServiceInterface,
    SDConfig,
    SomeIPConfig,
)
from flync.flync_4_metadata.info import Information
from flync.flync_4_fdn.fdn import Channel
from flync.flync_4_vsm.vsm import States
import logging, yaml


def load_ecus(base_dir) -> list[Ecu]:
    """Load all ECU configurations from their respective directories."""
    if not isinstance(base_dir, Path):
        base_dir = Path(base_dir)
    ecu_dir = base_dir / "ecus"
    ecus = []
    if not ecu_dir.exists():
        print(f"Validation error in ECUs: 'ecus' folder not found")
    for ecu_path in ecu_dir.iterdir():
        if ecu_path.is_dir():
            try:
                ecu = Ecu.load_from_folder(
                    ecu_path.name, base_dir
                )  # Pass BASE_DIR dynamically
                ecus.append(ecu)
                print(f"Successfully loaded ECU: {ecu.name}")
            except (ValueError, ValidationError) as e:
                print(f"Validation error in ECU {ecu_path.name}: {e}")
    return ecus


def load_system_topology(base_dir) -> SystemTopology:
    """Load the system topology from the Topology directory."""

    if not isinstance(base_dir, Path):
        base_dir = Path(base_dir)
    try:
        system_topology = SystemTopology.load_from_folder(base_dir)
        print(f"Successfully loaded System Topology")
    except Exception as e:
        print(f"Validation error in System Topology: {e}")
    return system_topology


def load_service_interfaces(base_dir) -> list[ServiceInterface]:
    if not isinstance(base_dir, Path):
        base_dir = Path(base_dir)
    someip_dir = base_dir / "someip"
    service_interfaces = []

    if not isinstance(base_dir, Path):
        base_dir = Path(base_dir)
    if os.path.isdir(someip_dir):
        for service_interface_path in someip_dir.iterdir():
            try:
                service_interface = ServiceInterface.load_from_folder(
                    service_interface_path
                )
                service_interfaces.append(service_interface)
                print(f"Successfully loaded service interface {service_interface.name}")

            except ValidationError as e:
                print(
                    f"Validation error in service interface: {service_interface_path.name}"
                )
    return service_interfaces


def load_flync_metadata(base_dir) -> Information:

    if not isinstance(base_dir, Path):
        base_dir = Path(base_dir)
    try:
        info = Information.load_from_folder(base_dir)
        print(f"Successfully loaded Metadata")
    except Exception as e:
        print(f"Validation error in Metadata: {e}")
    return info


def load_flync_vsm_states(base_dir):

    if not isinstance(base_dir, Path):
        base_dir = Path(base_dir)
    try:
        states = States.load_from_folder(base_dir)
        print(f"Successfully loaded VSM States")
    except Exception as e:
        print(f"Validation error in VSM States: {e}")
    return states


def load_channels(base_dir):

    if not isinstance(base_dir, Path):
        base_dir = Path(base_dir)
    try:
        channels = Channel.load_from_folder(base_dir)
        print(f"Successfully loaded Channels")
    except Exception as e:
        print(f"Validation error in Channels: {e}")
    return channels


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
                                value = next(iter(deployment.values()))
                                if value.deployment_type == "power_distributor":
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
                                    power_distributor_config.append({key: value})

            for interface in controller.interfaces:
                for v_int in interface.virtual_interfaces:
                    for address in v_int.addresses:
                        for socket in address.sockets:
                            for deployment in socket.deployments:
                                value = next(iter(deployment.values()))
                                if value.deployment_type == "vsm_consumer":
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
                                    vsm_master_config.append({key: value})
    power_distributor = {"power_distributor": power_distributor_config}
    vsm_master_config.append(power_distributor)
    print(vsm_master_config)
    for ecu in ecus:
        for controller in ecu.controllers:
            for interface in controller.interfaces:
                for v_int in interface.virtual_interfaces:
                    for address in v_int.addresses:
                        for socket in address.sockets:
                            if socket.vsm_master:
                                interface.vsm_master_config = vsm_master_config
    return ecus


def load_model(base_dir=None, args=None):
    """Main function to load all ECUs and system topology, and validate the input model"""

    if base_dir is not None:
        base_dir = Path(base_dir)
    else:
        base_dir = Path(args.example)

    logging.basicConfig(level=logging.INFO)

    # First Step: Parse all the SOME/IP service interfaces
    service_interfaces = load_service_interfaces(base_dir=base_dir)
    # Second Step: Parse all the ECUs.
    ecus = load_ecus(base_dir=base_dir)
    ecus = get_vsm_config(ecus)

    # Third Step: Parse the system topology
    system_topology = load_system_topology(base_dir=base_dir)

    # Fourth Step: Make the SOME/IP config object
    someipdiscovery = SDConfig(ip_address="224.224.224.255")
    someipconfig = SomeIPConfig(services=service_interfaces, sd_config=someipdiscovery)

    # Fifth step: Parse the metadata
    info = load_flync_metadata(base_dir=base_dir)

    # Sixth step. Parse the VSM states
    states = load_flync_vsm_states(base_dir=base_dir)

    # Seventh step, Parse the Channels
    channels = load_channels(base_dir=base_dir)

    # Eigth step: Make the FLYNC model
    conf_model = FlyncModel.build_model(
        ecus, system_topology, info, someipconfig, states=states, channels=channels
    )
    return conf_model


if __name__ == "__main__":
    args = parse_arguments()
    load_model(args=args)
