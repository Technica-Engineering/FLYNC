from flync_conf_factory import *

"""Validator for Model compatibility"""

# Validator for inter-ECU connections

def check_mdi_compatibility_ecus(ecus: List[Ecu], topology: SystemTopology):
    """Ensure that connected ECU ports have compatible MDI configurations."""
    ecu_dict = {ecu.name: ecu for ecu in ecus}  # Convert ECUs list to dict for fast lookup
    for conn in topology.get_all_connections():
        ecu1, port1 = conn.ecu1, conn.port1
        ecu2, port2 = conn.ecu2, conn.port2
        if ecu1 not in ecu_dict or ecu2 not in ecu_dict:
            raise ValueError(f"Connection references unknown ECU: {ecu1} or {ecu2}")
        port1_obj = next((p for p in ecu_dict[ecu1].ports.ports if p.name == port1), None)
        port2_obj = next((p for p in ecu_dict[ecu2].ports.ports if p.name == port2), None)
        if not port1_obj or not port2_obj:
            raise ValueError(f"Connection error: {ecu1}:{port1} ↔ {ecu2}:{port2} (Port missing!)")
        mdi1 = port1_obj.mdi_config
        mdi2 = port2_obj.mdi_config
        # Check mdi mode
        if mdi1.mode != mdi2.mode:
            raise ValueError(f"Incompatible MDI Mode: {ecu1}:{port1} ({mdi1.mode}) ↔ {ecu2}:{port2} ({mdi2.mode})")
        # Check mdi speed
        if mdi1.speed != mdi2.speed:
            raise ValueError(f"Incompatible MDI Speed: {ecu1}:{port1} ({mdi1.speed}) ↔ {ecu2}:{port2} ({mdi2.speed})")
        # Check mdi speed
        if mdi1.duplex != mdi2.duplex:
            raise ValueError(f"Incompatible MDI Duplex Mode: {ecu1}:{port1} ({mdi1.duplex}) ↔ {ecu2}:{port2} ({mdi2.duplex})")
        # Check mdi speed
        if mdi1.role == mdi2.role:
            raise ValueError(f"Incompatible MDI Roles: {ecu1}:{port1} ({mdi1.role}) ↔ {ecu2}:{port2} ({mdi2.role})")
        # Check mdi autoneg
        if mdi1.autonegotiation != mdi2.autonegotiation:
            raise ValueError(f"Incompatible MDI Autonegotiation: {ecu1}:{port1} ({mdi1.autonegotiation}) ↔ {ecu2}:{port2} ({mdi2.autonegotiation})")
        

        
def check_mii_compatibility_ecus(ecus: List[Ecu], topology: SystemTopology):
    """Ensure that connected ECU ports have compatible MII configurations. This depends on the following:
            - If both ECUs have external PHYs, then """

        