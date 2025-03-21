import os
from pathlib import Path
import pydantic_yaml
from pydantic import ValidationError
from flync_conf_factory import Ecu, SystemTopology  # Assuming your Pydantic model definitions are in config_classes.py

BASE_DIR = Path("examples/flync_basic_example")
ECU_DIR = BASE_DIR / "ECUs"
TOPOLOGY_DIR = BASE_DIR / "Topology"

def load_ecus() -> list[Ecu]:
    """Load all ECU configurations from their respective directories."""
    ecus = []
    for ecu_path in ECU_DIR.iterdir():
        if ecu_path.is_dir():
            try:
                ecu = Ecu.load_from_folder(ecu_path.name)
                ecus.append(ecu)
                print(f"Successfully loaded ECU: {ecu.name}")
            except ValidationError as e:
                print(f"Validation error in ECU {ecu_path.name}: {e}")
    return ecus

def load_system_topology() -> SystemTopology:
    """Load the system topology from the Topology directory."""
    topology_files = list(TOPOLOGY_DIR.glob("*.yaml")) + list(TOPOLOGY_DIR.glob("*.yml"))
    if not topology_files:
        raise FileNotFoundError("No system topology file found in Topology/ directory.")
    topology_file = topology_files[0]  # Assuming only one system topology file exists
    return pydantic_yaml.parse_yaml_file_as(SystemTopology, topology_file)


def main():
    """Main function to load all ECUs and system topology."""
    ecus = load_ecus()
    system_topology = load_system_topology()
    
    print("\n🔹 Parsed ECUs:")
    for ecu in ecus:
        print(ecu)
        print("Hello")
        print(ecu.controllers)
    
    print("\n🔹 Parsed System Topology:")
    print(system_topology)
    
    return ecus, system_topology

if __name__ == "__main__":
    main()