from flync_conf_factory import *

"""Validator for Model compatibility"""

# Validator for inter-ECU connections

def validate_mdi_compatibility_ecus(conn, ecu_dict):
    """Ensure that connected ECU ports have compatible MDI configurations."""
    port1_name = conn.component1_name
    port2_name = conn.component2_name

    # Find which ECU contains each port
    ecu1_name, ecu1_obj = next(((name, ecu) for name, ecu in ecu_dict.items() if any(p.name == port1_name for p in ecu.ports.ports)), (None, None))
    ecu2_name, ecu2_obj = next(((name, ecu) for name, ecu in ecu_dict.items() if any(p.name == port2_name for p in ecu.ports.ports)), (None, None))

    if not ecu1_obj or not ecu2_obj:
        raise ValueError(f"Connection references unknown or missing ports: {port1_name} (ECU: {ecu1_name}) ↔ {port2_name} (ECU: {ecu2_name})")

    # Find port objects inside their respective ECUs
    port1_obj = next((p for p in ecu1_obj.ports.ports if p.name == port1_name), None)
    port2_obj = next((p for p in ecu2_obj.ports.ports if p.name == port2_name), None)

    if not port1_obj or not port2_obj:
        raise ValueError(f"Connection error: {ecu1_name}:{port1_name} ↔ {ecu2_name}:{port2_name} (Port missing!)")

    mdi1 = port1_obj.mdi_config
    mdi2 = port2_obj.mdi_config

    # If no MDI config exists, validation is skipped
    if not mdi1 or not mdi2:
        raise ValueError(f"One or both ports missing MDI config: {ecu1_name}:{port1_name}, {ecu2_name}:{port2_name}")

    # Check mdi mode
    if mdi1.mode != mdi2.mode:
        raise ValueError(f"Incompatible MDI Mode: {ecu1_name}:{port1_name} ({mdi1.mode}) ↔ {ecu2_name}:{port2_name} ({mdi2.mode})")

    # Check mdi speed
    if mdi1.speed != mdi2.speed:
        raise ValueError(f"Incompatible MDI Speed: {ecu1_name}:{port1_name} ({mdi1.speed}) ↔ {ecu2_name}:{port2_name} ({mdi2.speed})")

    # Check mdi duplex mode
    if mdi1.duplex != mdi2.duplex:
        raise ValueError(f"Incompatible MDI Duplex Mode: {ecu1_name}:{port1_name} ({mdi1.duplex}) ↔ {ecu2_name}:{port2_name} ({mdi2.duplex})")

    # Check mdi role (should be complementary, e.g., MASTER ↔ SLAVE)
    if mdi1.role == mdi2.role:
        raise ValueError(f"Incompatible MDI Roles: {ecu1_name}:{port1_name} ({mdi1.role}) ↔ {ecu2_name}:{port2_name} ({mdi2.role})")

    # Check mdi autonegotiation
    if mdi1.autonegotiation != mdi2.autonegotiation:
        raise ValueError(f"Incompatible MDI Autonegotiation: {ecu1_name}:{port1_name} ({mdi1.autonegotiation}) ↔ {ecu2_name}:{port2_name} ({mdi2.autonegotiation})")

    print(f"Connection {conn.id} passed MDI compatibility check.")


def validate_components_internal_topology(ecu: Ecu, conn):
    """Ensure that for every internal topology connection, the configuration is correct and compatible between its components"""
    component1, component2 = conn.component1_name, conn.component2_name
    # Collect all components in the ECU
    possible_comps = []
    possible_comps.append(ecu.get_all_interfaces())
    possible_comps.append(ecu.get_all_ports())
    if ecu.switches:
        possible_comps.append(ecu.get_all_switch_external_ports())
        possible_comps.append(ecu.get_all_switch_internal_ports())

    possible_comp_names = [item.name for sublist in possible_comps for item in sublist]
    print(possible_comp_names)

    #Ensure that for every internal topology connection, the components exist within the same ECU
    missing_components = [comp for comp in (component1, component2) if comp not in [obj for obj in possible_comp_names]]

    if missing_components:
        raise ValueError(f"Connection '{conn.id}' in ECU '{ecu.name}' contains undefined components: {missing_components}")
    

    print(f"Connection {conn.id} is valid within ECU '{ecu.name}'.")

        
def check_mii_compatibility_ecus(ecus: List[Ecu], topology: SystemTopology):
    """Ensure that connected ECU ports have compatible MII configurations. This depends on the following:
            - If both ECUs have external PHYs, then """

        