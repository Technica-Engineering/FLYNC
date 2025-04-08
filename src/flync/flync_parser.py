import os
import logging
from pathlib import Path
import pydantic_yaml
from pydantic import ValidationError
from flync.flync_model import Ecu, SystemTopology, FlyncModel  # Assuming your Pydantic model definitions are in config_classes.py


BASE_DIR = Path("examples/flync_asc")

def load_ecus() -> list[Ecu]:
    """Load all ECU configurations from their respective directories."""
    logger = logging.getLogger('flync').getChild('load_ecus')
    ecu_dir = BASE_DIR / "ECUs"
    ecus = [] 
    logger.info(f'loading ecus from {ecu_dir}')
    for ecu_path in ecu_dir.iterdir():
        if ecu_path.is_dir():
            try:
                ecu = Ecu.load_from_folder(ecu_path.name, BASE_DIR)  # Pass BASE_DIR dynamically
                ecus.append(ecu)
                logger.info(f"Successfully loaded ECU: {ecu.name}")
            except ValidationError as e:
                logger.error(f"Validation error in ECU {ecu_path.name}")
                raise
    return ecus

def load_system_topology() -> SystemTopology:
    """Load the system topology from the Topology directory."""
    logger = logging.getLogger('flync').getChild('load_system_topology')
    logger.info(f'loading system topology from {BASE_DIR}')
    try:
        system_topology = SystemTopology.load_from_folder(BASE_DIR)
        logger.info(f"Successfully loaded System Topology")
    except ValidationError as e:
                logger.error(f"Validation error in System Topology")
                raise
    return system_topology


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