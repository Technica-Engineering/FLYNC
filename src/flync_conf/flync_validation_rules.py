from typing import List, Callable
from flync_conf_factory import *
from validators import *



class EcuValidationManager:

    def __init__(self, ecu_list: List[Ecu]):
        self.ecus = ecu_list

    def run_validations(self):
        """Run all ECU-related validations."""
        for ecu in self.ecus:
            for conn in ecu.topology.connections:
                validate_components_internal_topology(ecu, conn)
            pass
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
