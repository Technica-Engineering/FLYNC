import os
from pathlib import Path
import pydantic_yaml
from pydantic import ValidationError
from flync_conf_factory import Ecu, SystemTopology, FlyncModel  # Assuming your Pydantic model definitions are in config_classes.py

BASE_DIR = Path("examples/flync_basic_example")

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
    topology_dir = BASE_DIR / "Topology"
    topology_files = list(topology_dir.glob("*.yaml")) + list(topology_dir.glob("*.yml"))
    if not topology_files:
        raise FileNotFoundError("No system topology file found in Topology/ directory.")
    topology_file = topology_files[0]  # Assuming only one system topology file exists
    return pydantic_yaml.parse_yaml_file_as(SystemTopology, topology_file)


def main():
    """Main function to load all ECUs and system topology."""
    ecus = load_ecus()
    system_topology = load_system_topology()

    ConfigurationModel = FlyncModel.from_ecus_and_topology(ecus, system_topology)

    ecu2 = ConfigurationModel.get_ecu_by_name("ecu2")
    for controller in ecu2.get_all_controllers():
        for interface in controller.get_all_interfaces():
            for vlan in interface.get_all_virtual_interfaces():
                print("VLAN: " + str(vlan.vlanid)) 

    ecu1 = ConfigurationModel.get_ecu_by_name("ecu1")
    for switch in ecu1.get_all_switches():
        for vlan in switch.get_all_vlan_entries():
            print(vlan.name + str(vlan.default_priority))

    # ecu1 = ConfigurationModel.get_ecu_by_name("ecu1")

    # controllers_ecu1 = ecu1.get_all_controllers()
    # ports_ecu1 = ecu1.get_all_ports()

    # for controller in controllers_ecu1:
    #     print(controller.name)
    # for port in ports_ecu1:
    #     print(port.name)

    # topology_ecu1 = ecu1.get_internal_topology()
    # print(topology_ecu1)
    
    # print("\n🔹 Parsed ECUs:")    
    # for ecu in ecus:
    #     if ecu.name == "ecu1":
    #         for controller in ecu.controllers:
    #             for iface in controller.interfaces:
    #                 print(iface.name)
    
    # print("\n🔹 Parsed System Topology:")
    # print(system_topology)
    
    return ecus, system_topology

if __name__ == "__main__":
    main()