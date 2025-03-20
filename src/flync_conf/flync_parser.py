import os
import yaml
from pydantic import ValidationError
from flync_conf_factory import *

def load_yaml_files(directory):
    yaml_files = []
    for root, _, files in os.walk(directory):
        for file in files:
            if file.endswith(".yaml") or file.endswith(".yml"):
                yaml_files.append(os.path.join(root, file))
    return yaml_files

def parse_yaml_file(file_path):
    with open(file_path, 'r') as file:
        try:
            data = yaml.load(file, Loader=yaml.FullLoader)
            return data
        except yaml.YAMLError as e:
            print(f"Error reading YAML file {file_path}: {e}")
            return None

def parse_ecu_directory(ecu_directory):
    ecu_data = {
        "name": os.path.basename(ecu_directory),
        "ports": {"ports": []},
        "controllers": [],
        "switches": [],
        "topology": {"connections": []}
    }

    for root, dirs, files in os.walk(ecu_directory):
        for file in files:
            if file.endswith(".yaml") or file.endswith(".yml"):
                file_path = os.path.join(root, file)
                data = parse_yaml_file(file_path)
                if data:
                    ecu_data["ports"]["ports"].extend(data.get("ports", []))
                    ecu_data["controllers"].append(data)
                    ecu_data["switches"].append(data)
                    ecu_data["topology"]["connections"].extend(data.get("connections", []))

    return ecu(**ecu_data)

def parse_topology_directory(topology_directory):
    topology_data = {
        "connections": []
    }

    for root, dirs, files in os.walk(topology_directory):
        for file in files:
            if file.endswith(".yaml") or file.endswith(".yml"):
                file_path = os.path.join(root, file)
                data = parse_yaml_file(file_path)
                if data:
                    topology_data["connections"].extend(data.get("connections", []))

    return system_topology(**topology_data)

def print_ecu_info(ecus):
    for ecu in ecus:
        print(f"ECU Name: {ecu.name}")
        print("Ports:")
        for port in ecu.ports.ports:
            print(f"  - {port.name}")
        print("Controllers:")
        for controller in ecu.controllers:
            print(f"  - {controller.name}")
            print("    Interfaces:")
            for interface in controller.interfaces:
                print(f"      - {interface.name}")
                print("        Virtual Interfaces:")
                for vi in interface.virtual_interfaces:
                    print(f"          - {vi.name}")
        if ecu.switches:
            print("Switches:")
            for switch in ecu.switches:
                print(f"  - {switch.name}")
                print("    Ports:")
                for port in switch.ports:
                    print(f"      - {port.name}")
                print("    Internal Ports:")
                for port in switch.internal_ports:
                    print(f"      - {port.name}")
                print("    VLANs:")
                for vlan in switch.vlans:
                    print(f"      - {vlan.name} (ID: {vlan.id})")
                    print("        Multicast Groups:")
                    for group in vlan.multicast:
                        print(f"          - {group.address.address}")

def print_system_topology(system_topology):
    print("System Topology Connections:")
    for connection in system_topology.connections:
        print(f"  - {connection.id}: {connection.component1_name} <-> {connection.component2_name}")

def main(directory):
    ecus_directory = os.path.join(directory, "ECUs")
    topology_directory = os.path.join(directory, "Topology")

    ecus = []
    for ecu_name in os.listdir(ecus_directory):
        ecu_directory = os.path.join(ecus_directory, ecu_name)
        if os.path.isdir(ecu_directory):
            ecus.append(parse_ecu_directory(ecu_directory))

    system_topology_instance = parse_topology_directory(topology_directory)

    flync_instance = flync_model(ecus=ecus, system_topology=system_topology_instance)
    print_ecu_info(flync_instance.ecus)
    print_system_topology(flync_instance.system_topology)


if __name__ == "__main__":
    directory = "examples/flync_basic_example"
    main(directory)