from flync_conf_factory import *
from collections import defaultdict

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


# Validator for intra-ECU connections

def validate_components_internal_topology_in_ecu(ecu: Ecu, conn):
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
    #Ensure that for every internal topology connection, the components exist within the same ECU
    missing_components = [comp for comp in (component1, component2) if comp not in [obj for obj in possible_comp_names]]

    if missing_components:
        raise ValueError(f"Connection '{conn.id}' in ECU '{ecu.name}' contains undefined components: {missing_components}")
    print(f"Components {component1} and {component2} in the connection {conn.id} exist within ECU '{ecu.name}'.")

def validate_components_internal_topology_correct_connection(ecu: Ecu, conn):
    """Ensure that for every internal topology connection, the component names are of the kind specified by the connection type"""
    component1, component2, conn_type = conn.component1_name, conn.component2_name, conn.type
    # Collect all components in the ECU
    ecu_ifaces = ecu.get_all_interfaces()
    ecu_ifaces_names = [item.name for item in ecu_ifaces]
    ecu_ports = ecu.get_all_ports()
    ecu_ports_names = [item.name for item in ecu_ports]
    if ecu.switches:
        ecu_switch_ext_ports = ecu.get_all_switch_external_ports()
        ecu_switch_ext_ports_names = [item.name for item in ecu_switch_ext_ports]
        ecu_switch_int_ports = ecu.get_all_switch_internal_ports()
        ecu_switch_int_ports_names = [item.name for item in ecu_switch_int_ports]
    # Mapping to the different conn types:
    if conn.type == ValidInternalConnectionTypes.ecu_port_to_controller_interface:
        pos_1 = ecu_ports_names
        pos_2 = ecu_ifaces_names
    if conn.type == ValidInternalConnectionTypes.ecu_port_to_switch_phy:
        pos_1 = ecu_ports_names
        pos_2 = ecu_switch_ext_ports_names
    if conn.type == ValidInternalConnectionTypes.switch_port_to_controller_interface:
        pos_1 = ecu_switch_int_ports_names
        pos_2 = ecu_ifaces_names
    if conn.type == ValidInternalConnectionTypes.switch_port_to_internal_cpu:
        pos_1 = ecu_switch_int_ports_names
        pos_2 = ecu_ifaces_names
    if conn.type == ValidInternalConnectionTypes.switch_to_switch_same_ecu:
        pos_1 = ecu_switch_int_ports_names
        pos_2 = ecu_switch_int_ports_names
    if conn.type == ValidInternalConnectionTypes.controller_interface_to_controller_interface:
        pos_1 = ecu_ifaces_names
        pos_2 = ecu_ifaces_names
    
    if (component1 in pos_1 and component2 in pos_2) or (component1 in pos_2 and component2 in pos_1):
        print(f"Components {component1} and {component2} in connection {conn.id} of ECU '{ecu.name}' are correct according to the Connection Type {conn_type}.")
        return True
    else:
        raise ValueError(f"Invalid connection {conn.id}: {component1} ↔ {component2} according to the Connection Type {conn_type}")

def validate_port_to_controller_mii_compatibility(ecu: Ecu, conn):
    """Ensure that for every ECU port ↔ Controller Iface connection the MII configurations are compatible.
    
    - External PHY: Both ECU Port and Interface must have MII Config.
    - Internal PHY: Neither ECU Port nor Interface should have MII Config.
    """
    component1, component2, conn_type = conn.component1_name, conn.component2_name, conn.type
    ecu_ports = ecu.get_all_ports()
    ecu_ifaces = ecu.get_all_interfaces()
    # Identify which component is a port and which is an interface
    port_obj = next((p for p in ecu_ports if p.name == component1), None) or \
                next((p for p in ecu_ports if p.name == component2), None)

    iface_obj = next((i for i in ecu_ifaces if i.name == component1), None) or \
                next((i for i in ecu_ifaces if i.name == component2), None)

    if not port_obj or not iface_obj:
        raise ValueError(f"Invalid connection {conn.id}: Could not find matching port or interface for {component1} ↔ {component2} in ECU '{ecu.name}'")

    mii_port = port_obj.mii_config
    mii_iface = iface_obj.mii_config

    # Case: Invalid config (only one has MII Config, neither purely external nor internal PHY)
    if (mii_port is None and mii_iface is not None) or (mii_port is not None and mii_iface is None):
        raise ValueError(f"Invalid MII config in connection {conn.id}: {port_obj.name} ↔ {iface_obj.name} (MII mismatch for PHY type).")

    # Case: External PHY - both must have MII Config and be compatible
    if mii_port and mii_iface:
        if mii_port.miimode == mii_iface.miimode:
            raise ValueError(f"Incompatible MII Mode: {port_obj.name} ({mii_port.miimode}) ↔ {iface_obj.name} ({mii_iface.miimode})")
        if mii_port.speed != mii_iface.speed:
            raise ValueError(f"Incompatible MII Speed: {port_obj.name} ({mii_port.speed}) ↔ {iface_obj.name} ({mii_iface.speed})")
        if mii_port.type != mii_iface.type:
            raise ValueError(f"Incompatible MII Type: {port_obj.name} ({mii_port.type}) ↔ {iface_obj.name} ({mii_iface.type})")

        print(f"MII Config for connection {conn.id} of ECU '{ecu.name}' using an external PHY are correct and compatible.")

    # Case: Internal PHY - neither should have MII Config
    if not mii_port and not mii_iface:
        print(f"MII Config for connection {conn.id} of ECU '{ecu.name}' using an internal PHY are correct and compatible.")


def validate_port_to_switch_mii_compatibility(ecu: Ecu, conn):
    """Ensure that for every ECU port ↔ Switch External Port connection the MII configurations are compatible. Here there are 2 cases:
        - The switch uses an external PHY: ECU Port has MII Config available, Switch also has MII Config available.
        - The switch uses an internal PHY: ECU Port has NO MII Config, Switch Port also has NO Config"""
    component1, component2, conn_type = conn.component1_name, conn.component2_name, conn.type
    ecu_ports = ecu.get_all_ports()
    if ecu.switches:
        ecu_switch_ext_ports = ecu.get_all_switch_external_ports()
    # Create objects for the two elements
    # Identify which component is a port and which is an interface
    port_obj = next((p for p in ecu_ports if p.name == component1), None) or \
                next((p for p in ecu_ports if p.name == component2), None)

    sw_port_obj = next((i for i in ecu_switch_ext_ports if i.name == component1), None) or \
                next((i for i in ecu_switch_ext_ports if i.name == component2), None)

    if not port_obj or not sw_port_obj:
        raise ValueError(f"Invalid connection {conn.id}: Could not find matching results for {component1} ↔ {component2} in ECU '{ecu.name}'")
    mii_port = port_obj.mii_config
    mii_sw_port = sw_port_obj.mii_config

    # Look for wrong config variants: neither external or internal PHYs used
    if (not mii_port or mii_port is None) and (mii_sw_port and mii_sw_port is not None):
        raise ValueError(f"Invalid MII config in connection {conn.id}: {component1} ↔ {component2} which is not correct neither for external or internal PHY variants.")
    if (mii_port and mii_port is not None) and (not mii_sw_port or mii_sw_port is None):
        raise ValueError(f"Invalid MII config in connection {conn.id}: {component1} ↔ {component2} which is not correct neither for external or internal PHY variants.")
    
    # External PHY is used for this connection
    if (mii_port and mii_port is not None) and (mii_sw_port and mii_sw_port is not None):
        if mii_port.miimode == mii_sw_port.miimode:
                raise ValueError(f"Incompatible MII Mode: {port_obj.name} ({mii_port.miimode}) ↔ {sw_port_obj.name}({mii_sw_port.miimode})")
        if mii_port.speed != mii_sw_port.speed:
                raise ValueError(f"Incompatible MII Speed: {port_obj.name} ({mii_port.speed}) ↔ {sw_port_obj.name}({mii_sw_port.speed})")
        if mii_port.type != mii_sw_port.type:
                raise ValueError(f"Incompatible MII Type: {port_obj.name} ({mii_port.type}) ↔ {sw_port_obj.name}({mii_sw_port.type})")
        
        print(f"MII Config for connection {conn.id} of ECU '{ecu.name}' using an external PHY are correct and compatible")
        
    # Internal PHY on the controller side is used for this connection
    if (not mii_port or mii_port is None) and (not mii_sw_port or mii_sw_port is None):
        print(f"MII Config for connection {conn.id} of ECU '{ecu.name}' using an internal PHY are correct and compatible")



def validate_switch_to_controller_mii_compatibility(ecu: Ecu, conn):
    """Ensure that for every Switch port ↔ Controller Iface connection the MII configurations are compatible"""
    component1, component2, conn_type = conn.component1_name, conn.component2_name, conn.type
    ecu_ifaces = ecu.get_all_interfaces()
    if ecu.switches:
        ecu_switch_int_ports = ecu.get_all_switch_internal_ports()
    iface_obj = next((p for p in ecu_ifaces if p.name == component1), None) or \
                next((p for p in ecu_ifaces if p.name == component2), None)

    sw_port_obj = next((i for i in ecu_switch_int_ports if i.name == component1), None) or \
                next((i for i in ecu_switch_int_ports if i.name == component2), None)

    if not iface_obj or not sw_port_obj:
        raise ValueError(f"Invalid connection {conn.id}: Could not find matching results for {component1} ↔ {component2} in ECU '{ecu.name}'")
    mii_iface = iface_obj.mii_config
    mii_sw_port = sw_port_obj.mii_config

    if (mii_iface and mii_iface is not None) and (mii_sw_port and mii_sw_port is not None):
        if mii_iface.miimode == mii_sw_port.miimode:
                raise ValueError(f"Incompatible MII Mode: {iface_obj.name} ({mii_iface.miimode}) ↔ {sw_port_obj.name}({mii_sw_port.miimode})")
        if mii_iface.speed != mii_sw_port.speed:
                raise ValueError(f"Incompatible MII Speed: {iface_obj.name} ({mii_iface.speed}) ↔ {sw_port_obj.name}({mii_sw_port.speed})")
        if mii_iface.type != mii_sw_port.type:
                raise ValueError(f"Incompatible MII Type: {iface_obj.name} ({mii_iface.type}) ↔ {sw_port_obj.name}({mii_sw_port.type})")
        
        print(f"MII Config for connection {conn.id} of ECU '{ecu.name}' for internal Switch ↔ Controller correct and compatible")
    else:
        raise ValueError(f"Invalid MII config in connection {conn.id}: {component1} ↔ {component2} which is not correct with the internal Switch ↔ Controller requirements.")


def validate_switch_to_internal_cpu_mii_compatibility(ecu: Ecu, conn):
    """Ensure that for every Switch ↔ Internal CPU the MII configurations are compatible. In this case, this is modelled """
    component1, component2, conn_type = conn.component1_name, conn.component2_name, conn.type
    ecu_ifaces = ecu.get_all_interfaces()
    if ecu.switches:
        ecu_switch_int_ports = ecu.get_all_switch_internal_ports()
    iface_obj = next((p for p in ecu_ifaces if p.name == component1), None) or \
                next((p for p in ecu_ifaces if p.name == component2), None)

    sw_port_obj = next((i for i in ecu_switch_int_ports if i.name == component1), None) or \
                next((i for i in ecu_switch_int_ports if i.name == component2), None)

    if not iface_obj or not sw_port_obj:
        raise ValueError(f"Invalid connection {conn.id}: Could not find matching results for {component1} ↔ {component2} in ECU '{ecu.name}'")
    mii_iface = iface_obj.mii_config
    mii_sw_port = sw_port_obj.mii_config

    if mii_iface or mii_iface is not None:
        raise ValueError(f"Invalid MII config in connection {conn.id}: {iface_obj.name} which should be None or not defined for Switch ↔ Internal CPU.")
    if mii_sw_port or mii_sw_port is not None:
        raise ValueError(f"Invalid MII config in connection {conn.id}: {sw_port_obj.name} which should be None or not defined for Switch ↔ Internal CPU.")
    

def validate_switch_to_switch_mii_compatibility(ecu: Ecu, conn):
    """Ensure that for every Switch ↔ Switch in the same ECU the MII configurations are compatible."""
    component1, component2, conn_type = conn.component1_name, conn.component2_name, conn.type
    switches = ecu.get_all_switches()
    switch_dict = {}
    if switches:
        for switch in switches:
            switch_dict[switch.name] = switch.get_all_internal_ports()

    port1_obj = next((port for ports in switch_dict.values() for port in ports if port.name == component1), None)
    port2_obj = next((port for ports in switch_dict.values() for port in ports if port.name == component2), None)

    if not port1_obj or not port2_obj:
        raise ValueError(f"Invalid connection {conn.id}: Could not find matching results for {component1} ↔ {component2} in ECU '{ecu.name}'")
    
    mii_port1 = port1_obj.mii_config
    mii_port2 = port2_obj.mii_config

    # Check that components are from different switches in the same ECU
    switch_port1 = (key for key, value in switch_dict.items() if value == port1_obj)
    switch_port2 = (key for key, value in switch_dict.items() if value == port2_obj)
    if switch_port1 == switch_port2:
        raise ValueError(f"Invalid config in connection {conn.id}: {component1.name} and {component2.name} are both defined in the same Switch")

    if not mii_port1 or not mii_port2:
        raise ValueError(f"Invalid config in connection {conn.id}. Both components must have defined a MII config")
    else:
        if mii_port1.miimode == mii_port2.miimode:
                raise ValueError(f"Incompatible MII Mode: {port1_obj.name} ({mii_port1.miimode}) ↔ {port2_obj.name}({mii_port2.miimode})")
        if mii_port1.speed != mii_port2.speed:
                raise ValueError(f"Incompatible MII Speed: {port1_obj.name} ({mii_port1.speed}) ↔ {port2_obj.name}({mii_port2.speed})")
        if mii_port1.type != mii_port2.type:
                raise ValueError(f"Incompatible MII Type: {port1_obj.name} ({mii_port1.type}) ↔ {port2_obj.name}({mii_port2.type})")
        
        print(f"MII Config for connection {conn.id} of ECU '{ecu.name}' for Switch Port ↔ Switch Port correct and compatible")

def validate_controller_to_controller_mii_compatibility(ecu: Ecu, conn):
    """Ensure that for every Controller Iface ↔ Controller Iface in the same ECU the MII configurations are compatible."""
    component1, component2, conn_type = conn.component1_name, conn.component2_name, conn.type
    controllers = ecu.get_all_controllers()
    cont_dict = {}
    for controller in controllers:
         cont_dict[controller.name] = controller.get_all_interfaces()

    iface1_obj = next((iface for ifaces in cont_dict.values() for iface in ifaces if iface.name == component1), None)
    iface2_obj = next((iface for ifaces in cont_dict.values() for iface in ifaces if iface.name == component2), None)

    if not iface1_obj or not iface2_obj:
        raise ValueError(f"Invalid connection {conn.id}: Could not find matching results for {component1} ↔ {component2} in ECU '{ecu.name}'")
    
    mii_port1 = iface1_obj.mii_config
    mii_port2 = iface2_obj.mii_config

    # Check that components are from different switches in the same ECU
    controller_iface1 = (key for key, value in cont_dict.items() if value == iface1_obj)
    controller_iface2 = (key for key, value in cont_dict.items() if value == iface2_obj)
    if controller_iface1 == controller_iface2:
        raise ValueError(f"Invalid config in connection {conn.id}: {component1.name} and {component2.name} are both defined in the same Controller")

    if not mii_port1 or not mii_port2:
        raise ValueError(f"Invalid config in connection {conn.id}. Both components must have defined a MII config")
    else:
        if mii_port1.miimode == mii_port2.miimode:
                raise ValueError(f"Incompatible MII Mode: {iface1_obj.name} ({mii_port1.miimode}) ↔ {iface2_obj.name}({mii_port2.miimode})")
        if mii_port1.speed != mii_port2.speed:
                raise ValueError(f"Incompatible MII Speed: {iface1_obj.name} ({mii_port1.speed}) ↔ {iface2_obj.name}({mii_port2.speed})")
        if mii_port1.type != mii_port2.type:
                raise ValueError(f"Incompatible MII Type: {iface1_obj.name} ({mii_port1.type}) ↔ {iface2_obj.name}({mii_port2.type})")
        
        print(f"MII Config for connection {conn.id} of ECU '{ecu.name}' for Controller Iface ↔ Controller Iface correct and compatible")

def validate_values_not_repeated(components, value_to_check):
    """Validates that the given attribute (value_to_check) is unique among the given components."""
    value_dict = defaultdict(list)

    for component in components:
        # Ensure the component has the attribute before proceeding
        if hasattr(component, value_to_check):
            value = getattr(component, value_to_check)  # Get the actual value of the attribute
            component_name = getattr(component, "name", repr(component)) 
            value_dict[value].append(component_name)

    repeated = {val: keys for val, keys in value_dict.items() if len(keys) > 1}

    if repeated:
        err_list = [f"Attribute '{value_to_check}' with value '{value}' is repeated in components: {keys}"
                    for value, keys in repeated.items()]
        raise ValueError(f"Duplicate values found:\n" + "\n".join(err_list))

    print(f"All '{value_to_check}' values are unique in these components: {list(value_dict.values())}")
         

def validate_elements_in_list(el_name:str, elements:List, list:List):
     not_in_list = []
     for element in elements:
          if element not in list:
               not_in_list.append(element)
               raise ValueError(f"{element} not found in component.")
     if len(not_in_list) == 0:
          print(f"All {el_name}: {elements} are defined in the component.")
          
          
               
          
          
     



        




        