import os
import logging
from pathlib import Path
import pydantic_yaml
from pydantic import ValidationError
from flync.flync_4_ecu.ecu import Ecu
from flync.flync_4_topology.system_topology import SystemTopology
from flync.flync_model import FlyncModel
from flync.flync_4_someip.service_interface import ServiceInterface
import logging,yaml
BASE_DIR = Path("examples/flync_basic_example")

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
    if someip_path.exists():
            yaml_files = list(someip_path.glob("*.yaml")) + list(someip_path.glob("*.yml"))
            print(yaml_files)
            logging.info(f"Found SOMEIP files: {[f.name for f in yaml_files]}")
            service_interfaces=[]
            if yaml_files:
                for file in yaml_files:
                    with open(file, "r", encoding="utf-8") as file:
                        data = yaml.load(file, yaml.SafeLoader)
                        service_interface=ServiceInterface.model_validate(data)
                        
                        service_interfaces.append(service_interface)

            logging.info(f"Parsed Service Interafaces: {service_interfaces}")
    return service_interfaces


def load_service_interfaces() -> ServiceInterface:
    
    someip_path=BASE_DIR / "someip"
    if someip_path.exists():
            yaml_files = list(someip_path.glob("*.yaml")) + list(someip_path.glob("*.yml"))
            print("Halleluijah")
            print(yaml_files)
            logging.info(f"Found SOMEIP files: {[f.name for f in yaml_files]}")
            service_interfaces=[]
            if yaml_files:
                for file in yaml_files:
                    with open(file, "r", encoding="utf-8") as file:
                        service = yaml.load(file, yaml.SafeLoader)
                        service_interfaces.append(service)

            logging.info(f"Parsed Service Interafaces: {service_interfaces}")



def parse_and_validate():
    """Main function to load all ECUs and system topology, and validate the input model"""
    logging.basicConfig(level=logging.INFO)
    # First step: Parse all the ECUs and the System Topology and create the Flync Model Factory.
    
    
    ecus = load_ecus()
    parsed_ecus = [Ecu.model_validate(ecu_data) for ecu_data in ecus]

    system_topology = load_system_topology()
    service_interfaces=load_service_interfaces()
    
    parsed_topology = SystemTopology.model_validate(system_topology)

    conf_model = FlyncModel.from_ecus_and_topology(ecus, system_topology)
    
    return ecus
    
    #return ecus, system_topology

if __name__ == "__main__":
    parse_and_validate()