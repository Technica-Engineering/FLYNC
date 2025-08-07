import os
import logging
import argparse
from pathlib import Path
import pydantic_yaml
from pydantic import ValidationError
from flync.flync_4_ecu.ecu import Ecu
from flync.flync_4_topology.system_topology import SystemTopology
from flync.flync_model import FlyncModel
from flync.flync_4_someip.service_interface import ServiceInterface,SDConfig,SomeIPConfig
from flync.flync_4_metadata.info import Information
import logging,yaml
BASE_DIR = None

def load_ecus() -> list[Ecu]:
    """Load all ECU configurations from their respective directories."""
    ecu_dir = BASE_DIR / "ecus"
    ecus = [] 
    for ecu_path in ecu_dir.iterdir():
        if ecu_path.is_dir():
            try:
                ecu = Ecu.load_from_folder(ecu_path.name, BASE_DIR)  # Pass BASE_DIR dynamically
                ecus.append(ecu)
                print(f"Successfully loaded ECU: {ecu.name}")
            except ValidationError as e:
                print(f"Validation error in ECU {ecu_path.name}: {e}")
    return ecus

def load_system_topology() -> SystemTopology:
    """Load the system topology from the Topology directory."""
    try:
        system_topology = SystemTopology.load_from_folder(BASE_DIR)
        print(f"Successfully loaded System Topology")
    except ValidationError as e:
                print(f"Validation error in System Topology: {e}")
    return system_topology

def load_service_interfaces() -> ServiceInterface:
    
    
    someip_path=BASE_DIR / "someip"
    service_interfaces=[]
    if someip_path.exists():
            yaml_files = list(someip_path.glob("*.yaml")) + list(someip_path.glob("*.yml"))
            logging.info(f"Found SOMEIP files: {[f.name for f in yaml_files]}")
            
            if yaml_files:
                for file in yaml_files:
                    with open(file, "r", encoding="utf-8") as file:
                        service: ServiceInterface = pydantic_yaml.parse_yaml_file_as(ServiceInterface, file)
                        
                        service_interfaces.append(service)
                        logging.info(f"Parsed Service Interfaces: {service.name}")
    return service_interfaces


def load_flync_metadata():
    try:
        info = Information.load_from_folder(BASE_DIR)
        print(f"Successfully loaded Metadata")
    except ValidationError as e:
                print(f"Validation error in Metadata : {e}")
    return info

def parse_arguments():
    parser = argparse.ArgumentParser(description='Parsing FLYNC')
    parser.add_argument('example', help='Example FLYNC path')
    args=parser.parse_args()
    return args

def parse_and_validate(example=None,args=None):
    """Main function to load all ECUs and system topology, and validate the input model"""
    
    if example is not None:
        global BASE_DIR
        BASE_DIR=Path(example)
    else:
        BASE_DIR = Path(args.example)
        
    logging.basicConfig(level=logging.INFO)
    # First step: Parse all the ECUs and the System Topology and create the Flync Model Factory.
    
    
    service_interfaces=load_service_interfaces()
    ecus = load_ecus()
    parsed_ecus = [Ecu.model_validate(ecu_data) for ecu_data in ecus]

    system_topology = load_system_topology()
    someipdiscovery=SDConfig(ip_address="224.224.224.255")
    parsed_topology = SystemTopology.model_validate(system_topology)
    someipconfig=SomeIPConfig(services=service_interfaces,sd_config=someipdiscovery)
    info=load_flync_metadata()

    conf_model = FlyncModel.from_ecus_and_topology(ecus, system_topology,info,someipconfig)
    
    return ecus,someipconfig
    

if __name__ == "__main__":
    args=parse_arguments()
    parse_and_validate(args=args)