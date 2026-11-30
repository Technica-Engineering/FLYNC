"""Collect the nodes of the diagram from the model: ECU ports, controllers, switches, host controllers, compute nodes and gPTP/MACsec features."""

from .common import Annotation, format_bitrate, natural_key


def _switch_port_sort_key(port) -> tuple:
    """Order switch ports by silicon port number, the way they sit on the die; ports without one go last, by name."""
    number = getattr(port, "silicon_port_no", None)
    if isinstance(number, int):
        return (0, number, natural_key(port.name))
    return (1, 0, natural_key(port.name))


def _is_transmitter(ptp_port) -> bool:
    """Whether a PTP port sends time (``time_transmitter``) rather than receives it."""
    return ptp_port.sync_config.type == "time_transmitter"


def add_ecu_port_nodes(ports, ecu_nodes, node_types):
    """Register ECU ports as nodes in the UML diagram."""
    for port in ports or []:
        ecu_nodes["ports"].add(port.name)
        node_types[port.name] = "ecu_port"


def has_external_phy(port) -> bool:
    """Whether the port's PHY is a chip of its own: the port has an xMII to the MAC, or is a channel of a sibling's link."""
    return port.mii_config is not None or port.mii_subport_of is not None


def phy_label(port) -> str:
    """``PHY`` or ``IntPHY``, then the xMII type, the line speed and the BASE-T1 master/slave role, where there are any."""
    mdi, mii = port.mdi_config, port.mii_config
    details = [mii.type if mii is not None else None, format_bitrate(mdi.speed * 1_000_000), getattr(mdi, "role", None)]
    return ("PHY" if has_external_phy(port) else "IntPHY") + "\\n" + " | ".join(d for d in details if d)


def add_iface_nodes(interfaces, vlan_id, state, ecu_nodes, controller_name):
    """Add controller interface nodes, optionally filtered by VLAN ID. A controller none of whose interfaces remain is left out."""
    iface_dict = {}
    for tmp in interfaces:
        iface = tmp.interface_config
        if vlan_id is None or any(vif.vlanid == vlan_id for vif in iface.virtual_interfaces):
            iface_dict[iface.name] = True
            state.node_types[iface.name] = "controller_interface"
    if iface_dict:
        ecu_nodes["controllers"][controller_name] = iface_dict


def add_iface_info_nodes(interfaces, state):
    """Collect interface metadata (MAC, VLANs, multicast, IPs) for diagram annotations."""
    for iface in interfaces:
        config = iface.interface_config
        state.iface_info_nodes[iface.name] = {
            "mac": config.mac_address,
            "vfaces": [
                {
                    "name": viface.name,
                    "vlanid": viface.vlanid,
                    "multicast": viface.multicast,
                    "addresses": [addr.address for addr in viface.addresses],
                }
                for viface in config.virtual_interfaces
            ],
        }


def add_qos_iface(interfaces, state):
    """Collect QoS (HTB) configuration from interfaces for diagram annotations."""
    for iface in interfaces:
        # HTB lives on the interface config; EthernetInterface itself has no ``htb`` attribute.
        htb_config = iface.interface_config.htb
        if htb_config:
            state.qos_nodes[iface.name] = {"root_id": htb_config.root_id, "default_class": htb_config.default_class}


def add_shapers_switch_port(tc, port_shaper_list):
    """Extract and format traffic class shaper information (CBS/ATS) for a switch port."""
    sm = tc.selection_mechanisms
    if not sm:
        return
    shaper_info = {
        "tc_name": tc.name,
        "pcp": tc.frame_priority_values,
        "ipv": tc.internal_priority_values,
    }
    if sm.type == "cbs":
        shaper_info["type"] = "CBS"
        shaper_info["params"] = ["idle: " + str(sm.idleslope)]
    elif sm.type == "ats":
        shaper_info["type"] = "ATS"
    port_shaper_list.append(shaper_info)


def add_qos_switch(ports, state):
    """Collect QoS traffic class configuration from switch ports for diagram annotations."""
    for port in ports:
        port_shaper_list: list[dict] = []
        for tc in port.traffic_classes or []:
            add_shapers_switch_port(tc, port_shaper_list)
        state.qos_nodes[port.name] = port_shaper_list


#: Annotation name to its collector, run over controller interfaces or switch ports.
_IFACE_COLLECTORS = {
    Annotation.iface: add_iface_info_nodes,
    Annotation.qos: add_qos_iface,
}
_SWITCH_PORT_COLLECTORS = {
    Annotation.qos: add_qos_switch,
}


def add_iface_annotations(interfaces, state, options):
    """Collect the annotations the options ask for (iface, qos) on a list of Ethernet interfaces."""
    for annotation, collect in _IFACE_COLLECTORS.items():
        if annotation in options:
            collect(interfaces, state)


def add_controller_nodes(controllers, vlan_id, ecu_nodes, state, options):
    """Process controllers and collect interfaces with optional feature info (iface, qos)."""
    for controller in controllers:
        interfaces = controller.ethernet_interfaces
        add_iface_nodes(interfaces, vlan_id, state, ecu_nodes, controller.name)
        add_iface_annotations(interfaces, state, options)
        if Annotation.compute_nodes in options:
            add_compute_node_nodes(controller, vlan_id, ecu_nodes, state, options)


def _collect_virtualization(owner, interfaces, switches, vlan_id, state, options):
    """What a controller or compute node hosts, as ``{"ifaces", "switches", "children"}``, or ``None`` if nothing is drawn."""
    found: dict = {"controllers": {}, "switches": {}}
    if interfaces:
        add_iface_nodes(interfaces, vlan_id, state, found, owner.name)
        add_iface_annotations(interfaces, state, options)
    for switch in switches or []:
        add_switch_port_nodes(switch.ports, state, vlan_id, switch.vlans, switch.name, found)
    children = {}
    for child in owner.compute_nodes or []:
        subtree = _collect_virtualization(child, child.ethernet_interfaces, child.virtual_switches, vlan_id, state, options)
        if subtree is not None:
            children[child.name] = subtree
    tree = {"ifaces": found["controllers"].get(owner.name, {}), "switches": found["switches"], "children": children}
    return tree if any(tree.values()) else None


def add_compute_node_nodes(controller, vlan_id, ecu_nodes, state, options):
    """Register a controller's compute nodes and virtual switches, drawn inside its package."""
    tree = _collect_virtualization(controller, [], controller.switches, vlan_id, state, options)
    if tree is None:
        return
    ecu_nodes.setdefault("compute", {})[controller.name] = tree
    # A controller whose own interfaces were all filtered out is still drawn: it hosts nodes that are.
    ecu_nodes["controllers"].setdefault(controller.name, {})


def _ports_in_vlan(ports, vlan_id, vlans):
    """The names of the switch ports to draw: all of them without a VLAN filter, else the ports of the first matching VLAN, else ``None``."""
    if vlan_id is None:
        return {p.name for p in ports}
    vlan = next((v for v in vlans if v.id == vlan_id or str(vlan_id) in v.name), None)
    return set(vlan.ports) if vlan is not None else None


def add_switch_port_nodes(ports, state, vlan_id, vlans, switch_name, ecu_nodes):
    """Register switch ports as nodes, optionally filtered by VLAN ID. A switch the VLAN does not reach is left out."""
    allowed_ports = _ports_in_vlan(ports, vlan_id, vlans)
    if allowed_ports is None:
        return
    port_dict = {}
    # Silicon port order: the same output every run.
    for port in sorted(ports, key=_switch_port_sort_key):
        if port.name in allowed_ports:
            port_dict[port.name] = True
            state.node_types[port.name] = "switch_port"
    ecu_nodes["switches"][switch_name] = port_dict


def add_host_controller_nodes(switch, vlan_id, ecu_nodes, state, options):
    """Register a switch's host controller interfaces, drawn inside the switch. They sit behind its CPU port."""
    host = switch.host_controller
    if host is None:
        return
    interfaces = host.ethernet_interfaces or []
    found: dict = {"controllers": {}}
    add_iface_nodes(interfaces, vlan_id, state, found, host.name)
    if host.name not in found["controllers"]:
        return
    ecu_nodes.setdefault("host_controllers", {})[switch.name] = (host.name, found["controllers"][host.name])
    state.host_ifaces.update(found["controllers"][host.name])
    add_iface_annotations(interfaces, state, options)


def add_switch_nodes(switches, vlan_id, ecu_nodes, state, options):
    """Process switches and collect ports with optional feature info (qos)."""
    for switch in switches:
        add_switch_port_nodes(switch.ports, state, vlan_id, switch.vlans, switch.name, ecu_nodes)
        for annotation, collect in _SWITCH_PORT_COLLECTORS.items():
            if annotation in options:
                collect(switch.ports, state)
        if Annotation.host_controllers in options:
            add_host_controller_nodes(switch, vlan_id, ecu_nodes, state, options)


def _endpoint_configs(items):
    """Yield ``(name, ptp_config, macsec_config)`` for each interface or switch port in *items*."""
    for item in items or []:
        yield item.name, item.ptp_config, item.macsec_config


def ethernet_endpoints(ecus):
    """Yield ``(name, ptp_config, macsec_config)`` for every controller interface, switch port and host controller interface."""
    for ecu in ecus:
        for controller in ecu.controllers or []:
            yield from _endpoint_configs(controller.ethernet_interfaces)
        for switch in ecu.switches or []:
            yield from _endpoint_configs(switch.ports)
            if switch.host_controller is not None:
                yield from _endpoint_configs(switch.host_controller.ethernet_interfaces)


def collect_link_features(ecus, state):
    """Record each endpoint's gPTP roles per domain and its MACsec mode and key role, for the gPTP and MACsec views."""
    for name, ptp_config, macsec_config in ethernet_endpoints(ecus):
        roles = {
            ptp_port.domain_id: "transmitter" if _is_transmitter(ptp_port) else "receiver"
            for ptp_port in (ptp_config.ptp_ports if ptp_config else [])
        }
        if roles:
            state.ptp_roles[name] = roles
        if macsec_config is not None:
            state.macsec_cfg[name] = {"mode": macsec_config.macsec_mode, "key_role": macsec_config.key_role}
