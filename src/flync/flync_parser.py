import os
import logging
from pathlib import Path
import pydantic_yaml
from pydantic import ValidationError
from flync.flync_model import Ecu, SystemTopology, FlyncModel  # Assuming your Pydantic model definitions are in config_classes.py


BASE_DIR = Path("examples/flync_asc")

def load_ecus() -> list[Ecu]:
    """Load all ECU configurations from their respective directories."""
    ecu_dir = BASE_DIR / "ECUs"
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
        # topology_files = list(topology_dir.glob("*.yaml")) + list(topology_dir.glob("*.yml"))
        # if not topology_files:
        #     raise FileNotFoundError("No system topology file found in Topology/ directory.")
        # topology_file = topology_files[0]  # Assuming only one system topology file exists
        # return pydantic_yaml.parse_yaml_file_as(SystemTopology, topology_file)


def parse_and_validate():
    """Main function to load all ECUs and system topology, and validate the input model"""
    logging.basicConfig(level=logging.INFO)
    # First step: Parse all the ECUs and the System Topology and create the Flync Model Factory.
    ecus = load_ecus()
    parsed_ecus = [Ecu.model_validate(ecu_data) for ecu_data in ecus]

    #system_topology = load_system_topology()
    #parsed_topology = SystemTopology.model_validate(system_topology)

    #conf_model = FlyncModel.from_ecus_and_topology(ecus, system_topology)
    
    # Second Step: Validate the External System Topology and the connections between ECUs.
    #system_topo_manager = SystemTopologyValidationManager(parsed_topology, parsed_ecus)
    #system_topo_manager.run_validations()

    # Third Step: Validate the ECU information
    ecu_manager = EcuValidationManager(parsed_ecus)
    ecu_manager.run_validations()

    return ecus
    
    #return ecus, system_topology

if __name__ == "__main__":
    parse_and_validate()