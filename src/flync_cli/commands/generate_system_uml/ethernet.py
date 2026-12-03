"""Assemble the Ethernet diagram: ECU packages, intra-ECU and inter-ECU connections, and Ethernet multidrop segments."""

import re
from collections import defaultdict, deque

from .collect import add_controller_nodes, add_ecu_port_nodes, add_switch_nodes, collect_link_features, has_external_phy, phy_label
from .common import ECU_FILL, MEDIUM_FILL, STYLE_LINES, Annotation, DiagramState, DiagramView, natural_key
from .draw import (
    generate_ecu_uml,
    intra_ecu_endpoints,
    layout_key,
    phy_alias,
    physical_edges,
    render_edge,
    resolve_links,
    switch_port_layout_ranks,
    topology_connections,
)


def add_internally_connected_ports(uml_lines, state, vlan_id, src, dst, conn_id):
    """Draw intra-ECU port connection in UML, optionally filtered by VLAN ID."""
    if src not in state.defined_nodes or dst not in state.defined_nodes:
        return
    # The link runs through the port's PHY.
    port = next((name for name in (src, dst) if name in state.phys), None)
    if port is None:
        uml_lines.append(render_edge(src, dst, conn_id, state, internal=True))
    else:
        uml_lines.extend(render_edge(src, dst, conn_id, state, internal=True, via=phy_alias(port)))
    if vlan_id is not None:
        state.internally_connected_ports.update(port for port in (src, dst) if state.node_types.get(port) == "ecu_port")


def generate_intra_ecu_uml(connections, uml_lines, state, vlan_id):
    """Draw all intra-ECU port connections in UML."""
    for conn in connections:
        endpoints = intra_ecu_endpoints(conn)
        if endpoints is not None:
            add_internally_connected_ports(uml_lines, state, vlan_id, *endpoints)


def declare_node_once(port_name, state, uml_lines):
    """Declare a component above the ECU packages, unless already declared: an edge needs it first."""
    if port_name in state.defined_nodes:
        return
    uml_lines.insert(state.declaration_index, f"[{port_name}]")
    state.register(port_name)


def _ecu_layout_order(flync, ecu_names, ecu_level):
    """Order the ECU packages: multidrop nodes first in PLCA id order, then linked ECUs in hierarchy order, then by name.

    The sort is needed because the ECUs come from a set, and hash order would change the output between runs.
    """
    opportunity_by_ecu: dict = {}
    for conn in flync.multidrop_connections:
        for node in conn.nodes:
            if node.ecu_name in ecu_names and node.node_id is not None:
                opportunity_by_ecu.setdefault(node.ecu_name, node.node_id)

    def package_key(name):
        """Segment nodes, linked ECUs, the rest by name. One tuple shape, so no comparison mixes an id with a name."""
        if name in opportunity_by_ecu:
            return (0, opportunity_by_ecu[name], "")
        return (1, ecu_level[name], "") if name in ecu_level else (2, 0, name)

    return sorted(ecu_names, key=package_key)


def _segment_node_label(node):
    """What the edge from the segment to a node says: its place in the cycle, or that it has none."""
    if not node.participates:
        return "no transmit opportunity"
    if node.is_coordinator:
        return "slot 0 (coordinator)"
    return f"slot {node.node_id}"


def _draw_segment(conn, nodes, state, uml_lines):
    """Draw one segment as a queue with its nodes hanging off it, in the order their transmit opportunities come round."""
    segment_id = "seg_" + re.sub(r"\W", "_", conn.id)
    # Declared first and linked down, so the segment is drawn above its nodes.
    uml_lines.insert(state.declaration_index, f'queue "{conn.id}\\nEthernet multidrop" as {segment_id} {MEDIUM_FILL}')

    kept = {id(n) for n in nodes}
    ordered = [n for n in conn.participants if id(n) in kept] + [n for n in conn.nodes if id(n) in kept and not n.participates]

    for node in ordered:
        declare_node_once(node.ecu_port_name, state, uml_lines)
        uml_lines.append(f"{segment_id} -down- [{node.ecu_port_name}] : {_segment_node_label(node)}")

    # Hidden edges only place nodes; a visible chain would imply they link.
    for left, right in zip(ordered, ordered[1:]):
        uml_lines.append(f"[{left.ecu_port_name}] -[hidden]right- [{right.ecu_port_name}]")


def _segment_nodes(conn, state, vlan_id):
    """The nodes of a segment that belong on the diagram: those whose ECU is on it and, under a VLAN filter, whose port carries the VLAN."""
    # Only nodes whose ECU is drawn, so --target-ecu adds no bare components.
    nodes = [n for n in conn.nodes if n.ecu_name in state.included_ecus]
    if vlan_id is not None:
        nodes = [n for n in nodes if n.ecu_port_name in state.internally_connected_ports]
    return nodes


def add_multidrop_uml(flync, state, uml_lines, vlan_id):
    """Draw each Ethernet multidrop segment as one queue, with its nodes hanging off it."""
    connections = flync.multidrop_connections
    if not connections:
        return

    uml_lines.append("' Ethernet Multidrop Segments")
    for conn in connections:
        nodes = _segment_nodes(conn, state, vlan_id)
        if nodes:
            _draw_segment(conn, nodes, state, uml_lines)


def add_inter_ecu_uml(conn, state, uml_lines, vlan_id):
    """Draw inter-ECU port connection in UML, optionally filtered by VLAN ID."""
    if conn.type != "ecu_port_to_ecu_port":
        return
    ports = (conn.ecu1_port.name, conn.ecu2_port.name)
    if vlan_id is not None and state.internally_connected_ports.isdisjoint(ports):
        return
    for port in ports:
        declare_node_once(port, state, uml_lines)
    # Via a waypoint in the gap between the ECUs.
    waypoint = "wp_" + re.sub(r"\W", "_", conn.id)
    uml_lines.insert(state.declaration_index, f'() " " as {waypoint}')
    uml_lines.extend(render_edge(*ports, conn.id, state, via=waypoint))


def _collect_ecus(ecus, vlan_id, options, state):
    """Collect each ECU's ports, controllers and switches; an ECU with neither controllers nor switches is left off the diagram."""
    for ecu in ecus:
        ecu_nodes: dict = {"ports": set(), "controllers": {}, "switches": {}, "host_controllers": {}}
        # Ports and switches are optional: a CAN/LIN-only ECU has neither.
        add_ecu_port_nodes(ecu.ethernet_ports or [], ecu_nodes, state.node_types)
        add_controller_nodes(ecu.controllers, vlan_id, ecu_nodes, state, options)
        add_switch_nodes(ecu.switches or [], vlan_id, ecu_nodes, state, options)
        if ecu_nodes["controllers"] or ecu_nodes["switches"]:
            _include_ecu(ecu, ecu_nodes, state)


def _include_ecu(ecu, ecu_nodes, state):
    """Put an ECU on the diagram: its nodes, its layout ranks and its PHYs."""
    state.included_ecus.add(ecu.name)
    state.ecu_data[ecu.name] = ecu_nodes
    state.layout_rank.update(switch_port_layout_ranks(ecu, ecu_nodes))
    _record_phys(ecu, state)


def _record_phys(ecu, state):
    """Record each ECU port's PHY: its label, and the controller interface it sits in (``None``: in the ECU itself)."""
    # Integrated PHYs sit in their controller; the rest in the ECU, so a switch keeps its row of ports.
    connected = {}
    for src, dst, _ in filter(None, map(intra_ecu_endpoints, topology_connections(ecu))):
        connected[src], connected[dst] = dst, src
    for port in ecu.ethernet_ports or []:
        host = None if has_external_phy(port) else connected.get(port.name)
        state.phys[port.name] = (phy_label(port), host if state.node_types.get(host) == "controller_interface" else None)


def _breadth_first_levels(neighbours) -> dict:
    """Number the ECUs breadth-first, from each group's best-connected ECU, so linked ECUs stay in port order and links do not cross."""
    levels: dict = {}
    for root in sorted(neighbours, key=lambda ecu: (-len(set(neighbours[ecu])), ecu)):
        if root in levels:
            continue
        levels[root] = len(levels)
        queue = deque([root])
        while queue:
            for neighbour in neighbours[queue.popleft()]:
                if neighbour not in levels:
                    levels[neighbour] = len(levels)
                    queue.append(neighbour)
    return levels


def _hops_from(sources, graph) -> dict:
    """Breadth-first from all *sources* at once: ``{node: (nearest source, hops)}`` for every node *graph* reaches."""
    found = {source: (source, 0) for source in sources}
    queue = deque(sorted(sources, key=natural_key))
    while queue:
        node = queue.popleft()
        for neighbour in sorted(graph[node] - found.keys(), key=natural_key):
            found[neighbour] = (found[node][0], found[node][1] + 1)
            queue.append(neighbour)
    return found


def _ecu_connections(ecu, options) -> list:
    """The connections inside an ECU that are drawn: its topology, and its controllers' topologies when compute nodes are shown."""
    connections = list(topology_connections(ecu))
    if Annotation.compute_nodes in options:
        for controller in ecu.controllers:
            if controller.controller_topology is not None:
                connections.extend(controller.controller_topology.connections)
    return connections


def _rank_nodes(ecus, connections, options, state):
    """Lay the diagram out top-down along the ECU-to-ECU links.

    Ports linking down go on the bottom border of their ECU, the rest on the top. Nodes sit by hop count from that border.
    """
    port_ecu = {port: ecu for ecu, ecu_nodes in state.ecu_data.items() for port in ecu_nodes["ports"]}
    links = [(conn.ecu1_port.name, conn.ecu2_port.name) for conn in connections if conn.type == "ecu_port_to_ecu_port"]
    links = [(a, b) for a, b in links if a in port_ecu and b in port_ecu and port_ecu[a] != port_ecu[b]]
    neighbours = defaultdict(list)
    for port, other in sorted([*links, *((b, a) for a, b in links)], key=lambda pair: layout_key(pair[0], state)):
        neighbours[port_ecu[port]].append(port_ecu[other])
    state.ecu_level = _breadth_first_levels(neighbours)
    state.out_ports = {a if state.ecu_level[port_ecu[a]] < state.ecu_level[port_ecu[b]] else b for a, b in links}

    def level(port):
        """The top-down level of the ECU that *port* belongs to; 0 when the ECU is not in the hierarchy."""
        return state.ecu_level.get(port_ecu[port], 0)

    state.vertical = {port: (level(port), 2 if port in state.out_ports else 0, 0) for port in port_ecu}
    graph = defaultdict(set)
    for ecu in ecus:
        for endpoints in filter(None, map(intra_ecu_endpoints, _ecu_connections(ecu, options) if ecu.name in state.included_ecus else [])):
            graph[endpoints[0]].add(endpoints[1])
            graph[endpoints[1]].add(endpoints[0])
    in_ports = set(port_ecu) - state.out_ports
    for sources, direction in ((in_ports, 1), (state.out_ports, -1)):
        for node, (port, hops) in _hops_from(sources, graph).items():
            state.vertical.setdefault(node, (level(port), 1, direction * hops))


def _draw_ecu_wiring(ecu, options, vlan_id, state, uml_lines):
    """Draw the connections inside one ECU, and inside its controllers when compute nodes are shown."""
    generate_intra_ecu_uml(_ecu_connections(ecu, options), uml_lines, state, vlan_id)


def parse_and_generate_uml(flync, vlan_id, options, ecus, connections, view=DiagramView.ethernet.value):
    """PlantUML lines for an Ethernet-based view, and the ECUs drawn. ``ethernet``, ``gptp`` and ``macsec`` share one layout."""
    # Orthogonal routing. The gaps leave the router room to avoid running along boxes.
    uml_lines = ["@startuml", "skinparam linetype ortho", *STYLE_LINES, "skinparam RankSep 260", "skinparam nodesep 80", ""]
    # `linetype` is position sensitive: late declarations come after it.
    state = DiagramState(view=view, declaration_index=len(uml_lines))

    _collect_ecus(ecus, vlan_id, options, state)
    _rank_nodes(ecus, connections, options, state)
    if view != DiagramView.ethernet.value:
        # Feature views only: the Ethernet view reads no configuration.
        collect_link_features(ecus, state)
        state.links = resolve_links(physical_edges(ecus, connections), state.node_types)

    ordered_ecus = _ecu_layout_order(flync, state.included_ecus, state.ecu_level)
    for ecu_name in ordered_ecus:
        uml_lines.append(f'package "{ecu_name}" {ECU_FILL} {{')
        generate_ecu_uml(ecu_name, uml_lines, state)
        uml_lines.extend(["}", ""])

    for ecu_name in ordered_ecus:
        _draw_ecu_wiring(flync.get_ecu_by_name(ecu_name), options, vlan_id, state, uml_lines)

    uml_lines.append("' Inter-ECU Connections")
    for conn in connections:
        add_inter_ecu_uml(conn, state, uml_lines, vlan_id)
    add_multidrop_uml(flync, state, uml_lines, vlan_id)

    uml_lines.append("@enduml")
    return uml_lines, state.included_ecus
