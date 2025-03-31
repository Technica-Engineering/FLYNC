from typing import List
from flync_conf_factory import *
from validators import *



class EcuValidationManager:

    def __init__(self, ecu_list: List[Ecu]):
        self.ecus = ecu_list

    def run_validations(self):
        """Run all ECU-related validations."""
        for ecu in self.ecus:
            """ Run general validation rules for ECUs"""
            print(f"======================================\nVALIDATIONS FOR {ecu.name}:\n======================================")
            # Validate that all IDs within the ECU are unique
            print(f"\nValidate uniqueness of attributes for {ecu.name}:\n======================================")
            elements = ecu.get_all_ecu_elements()
            validate_values_not_repeated(components=elements, value_to_check="id")
            validate_values_not_repeated(components=elements, value_to_check="name")
            validate_values_not_repeated(components=elements, value_to_check="mac_address")
            validate_values_not_repeated(components=elements, value_to_check="address")

            # Validate that the controllers information of the ECU are consistent within the controller itself
            for controller in ecu.controllers:
                print(f"\nValidate Consistency of attributes for {controller.name}:\n======================================")
                for interface in controller.interfaces:
                    virtual_ifaces = interface.get_all_virtual_interfaces()
                    validate_values_not_repeated(components=virtual_ifaces, value_to_check="name")
                    validate_values_not_repeated(components=virtual_ifaces, value_to_check="vlanid")
            
            # Validate that the swithes information of the ECU are consistent within the switch itself
            if ecu.switches:
                for switch in ecu.switches:
                    print(f"\nValidate Consistency of attributes for {switch.name}:\n======================================")
                    switch_ports = []
                    switch_ports.extend(switch.get_all_external_ports())
                    switch_ports.extend(switch.get_all_internal_ports())
                    validate_values_not_repeated(components=switch_ports, value_to_check="silicon_port_no")
                    validate_values_not_repeated(components=switch.vlans, value_to_check="name")
                    validate_values_not_repeated(components=switch.vlans, value_to_check="id")
                    for vlan in switch.vlans:
                        vlan_member_list = vlan.get_member_ports()
                        validate_elements_in_list(el_name="VLAN Membership ports",elements=vlan_member_list, list=[port.name for port in switch_ports])


            # Validate the internal connections of the ECU
            print(f"\nValidate Consistency of internal connections of {ecu.name}:\n======================================")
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
        # Check that all elements from the system have different IDs
        for conn in self.topology.connections:
            validate_mdi_compatibility_ecus(conn, self.ecus)
        print("All System Topology validations passed.")
