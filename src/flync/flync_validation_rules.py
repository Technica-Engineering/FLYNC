# from typing import List, Callable
# from flync.flync_conf_factory import *
# from flync.validators import *



# class EcuValidationManager:

#     def __init__(self, ecu_list: List[Ecu]):
#         self.ecus = ecu_list

#     def run_validations(self):
#         """Run all ECU-related validations."""
#         for ecu in self.ecus:
#             # Valiodate the internal topology of the ECU
#             for conn in ecu.topology.connections:
#                 validate_components_internal_topology_in_ecu(ecu, conn)
#                 validate_components_internal_topology_correct_connection(ecu, conn)
#                 validate_port_to_controller_mii_compatibility(ecu, conn)
#                 validate_port_to_switch_mii_compatibility(ecu, conn)
#             pass
#         print("All ECU validations passed.")

# class SystemTopologyValidationManager:
#     """Handles System Topology validation rules."""
    
#     def __init__(self, topology:SystemTopology, ecu_list: List[Ecu]):
#         self.topology = topology
#         self.ecus = {ecu.name: ecu for ecu in ecu_list}

#     def run_validations(self):
#         """Run all system topology-related validations."""
#         for conn in self.topology.connections:
#             validate_mdi_compatibility_ecus(conn, self.ecus)
#         print("All System Topology validations passed.")
