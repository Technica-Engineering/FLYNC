from typing import List, Callable
from collections import Counter
from flync_conf_factory import *
from validators import *



class EcuValidationManager:

    def __init__(self, ecu_list: List[Ecu]):
        self.ecus = ecu_list

    def run_validations(self):
        """Run all ECU-related validations."""
        for ecu in self.ecus:
            """ Run general validation rules for ECUs"""
            # Validate that all IDs within the ECU are unique
            element_names = []
            for element in ecu.get_all_ecu_elements():
                if hasattr(element, "name"):
                    element_names.append(element.name)
                if hasattr(element, "id"):
                    element_names.append(element.id)
            counter = Counter(element_names)
            repeated_vals = [item for item, count in counter.items() if count > 1 ]
            print(repeated_vals)
            
            
            # Validate the internal topology of the ECU
            for conn in ecu.topology.connections:
                validate_components_internal_topology_in_ecu(ecu, conn)
                validate_components_internal_topology_correct_connection(ecu, conn)
                if conn.type == ValidInternalConnectionTypes.ecu_port_to_controller_interface:
                    validate_port_to_controller_mii_compatibility(ecu, conn)
                if conn.type == ValidInternalConnectionTypes.ecu_port_to_switch_phy:
                    validate_port_to_switch_mii_compatibility(ecu, conn)
                if conn.type == ValidInternalConnectionTypes.switch_port_to_controller_interface:
                    validate_switch_to_controller_mii_compatibility(ecu, conn)
                if conn.type == ValidInternalConnectionTypes.switch_port_to_internal_cpu:
                    validate_switch_to_internal_cpu_mii_compatibility(ecu, conn)
                if conn.type == ValidInternalConnectionTypes.switch_to_switch_same_ecu:
                    validate_switch_to_switch_mii_compatibility(ecu, conn)
                if conn.type == ValidInternalConnectionTypes.controller_interface_to_controller_interface:
                    validate_controller_to_controller_mii_compatibility(ecu, conn)
        print("All ECU validations passed.")

class SystemTopologyValidationManager:
    """Handles System Topology validation rules."""
    
    def __init__(self, topology:SystemTopology, ecu_list: List[Ecu]):
        self.topology = topology
        self.ecus = {ecu.name: ecu for ecu in ecu_list}

    def run_validations(self):
        """Run all system topology-related validations."""
        for conn in self.topology.connections:
            validate_mdi_compatibility_ecus(conn, self.ecus)
        print("All System Topology validations passed.")
