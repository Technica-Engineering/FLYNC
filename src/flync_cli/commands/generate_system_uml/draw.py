"""Draw the diagram parts: links and how each view styles them, node styling, and the components of one ECU."""

from collections import defaultdict
from typing import NamedTuple

from flync_cli.utils.mapping import get_mapping

from .common import (
    COMPUTE_NODE_FILL,
    CONTROLLER_FILL,
    ECU_PORT_FILL,
    END_NOTE,
    GM_FILL,
    IFACE_FILL,
    INTERNAL_LINE,
    KEY_SERVER_FILL,
    MACSEC_MEMBER_FILL,
    MISMATCH_LINE,
    NEUTRAL,
    NEUTRAL_LINE,
    NOTE_IFACE_FILL,
    NOTE_QOS_FILL,
    ONE_SIDED_LINE,
    PHY_FILL,
    SECURED_LINE,
    SWITCH_FILL,
    SWITCH_PORT_FILL,
    SYNC_LINE,
    TR_FILL,
    TT_FILL,
    TT_TR_FILL,
    DiagramView,
    alias,
    domain_list,
    natural_key,
)


class EdgeStyle(NamedTuple):
    """How a view draws one connection: the line style, the arrow head at each end, and a note added to the label."""

    line: str
    head_src: str
    head_dst: str
    note: str


#: Ethernet view style: plain line, round ends. Feature views use NEUTRAL_EDGE for links they say nothing about.
DEFAULT_EDGE = EdgeStyle("", "O", "O", "")
NEUTRAL_EDGE = EdgeStyle(NEUTRAL_LINE, "", "", "")


def topology_connections(ecu) -> list:
    """The internal topology connections of an ECU; an ECU without a topology (a single-controller CAN node, say) has none."""
    topology = ecu.topology
    return topology.connections if topology is not None else []


def intra_ecu_endpoints(conn):
    """Return ``(src, dst, id)`` for an internal topology connection the diagram knows how to draw, else ``None``."""
    mapping = get_mapping()
    if conn.root.type not in mapping:
        return None
    src_key, dst_key = mapping[conn.root.type]
    return getattr(conn.root, src_key).name, getattr(conn.root, dst_key).name, conn.root.id


def _link_ends(src, dst, state):
    """The two ends of the link a connection belongs to, and whether *src* is on the first end's side.

    gPTP and MACsec are configured on the link ends, not on the connectors between them.
    """
    link = state.links.get(frozenset((src, dst)))
    if link is None:
        return src, dst, True
    first, second, first_side = link
    return first, second, first_side == src


def _gptp_two_sided_style(first_roles, second_roles, src_first) -> EdgeStyle:
    """gPTP configured on both ends of a link: an arrow along each domain's sync direction, or a flag where the roles do not fit."""
    first_to_second, second_to_first, mismatched = [], [], []
    for domain in sorted(set(first_roles) | set(second_roles)):
        pair = (first_roles.get(domain), second_roles.get(domain))
        if pair == ("transmitter", "receiver"):
            first_to_second.append(domain)
        elif pair == ("receiver", "transmitter"):
            second_to_first.append(domain)
        else:
            mismatched.append(domain)
    if mismatched:
        return EdgeStyle(MISMATCH_LINE, "", "", f"gPTP role mismatch, domain {domain_list(mismatched)}")

    towards_dst = first_to_second if src_first else second_to_first
    towards_src = second_to_first if src_first else first_to_second
    note = f"gPTP domain {domain_list(first_to_second + second_to_first)}"
    return EdgeStyle(SYNC_LINE, "<" if towards_src else "", ">" if towards_dst else "", note)


def _gptp_edge_style(src, dst, state) -> EdgeStyle:
    """Style of a connection in the gPTP view: arrows show the way sync travels; mismatches are flagged."""
    first, second, src_first = _link_ends(src, dst, state)
    first_roles, second_roles = state.ptp_roles.get(first, {}), state.ptp_roles.get(second, {})
    if not first_roles and not second_roles:
        return NEUTRAL_EDGE
    if not first_roles or not second_roles:
        return EdgeStyle(ONE_SIDED_LINE, "", "", "gPTP on one side only")
    return _gptp_two_sided_style(first_roles, second_roles, src_first)


def _macsec_edge_style(src, dst, state) -> EdgeStyle:
    """The style of a connection in the MACsec view."""
    first, second, _ = _link_ends(src, dst, state)
    active = [c for c in (state.macsec_cfg.get(first), state.macsec_cfg.get(second)) if c is not None and c["mode"] != "disabled"]
    if len(active) < 2:
        return EdgeStyle(ONE_SIDED_LINE, "", "", "MACsec on one side only") if active else NEUTRAL_EDGE
    first_mode, second_mode = active[0]["mode"], active[1]["mode"]
    if first_mode != second_mode:
        return EdgeStyle(MISMATCH_LINE, "", "", f"MACsec mode mismatch: {first_mode} / {second_mode}")
    return EdgeStyle(SECURED_LINE, "", "", f"MACsec {first_mode}")


def _gptp_node_style(name, state) -> tuple[str, str]:
    """Stereotype and fill for a node in the gPTP view: grandmaster, time transmitter, time receiver, or not taking part."""
    roles = state.ptp_roles.get(name)
    if not roles:
        return "", NEUTRAL
    transmits = [d for d, role in roles.items() if role == "transmitter"]
    receives = [d for d, role in roles.items() if role == "receiver"]
    # A port that only transmits is the time source; a transmitting bridge port passes it on.
    if transmits and not receives and state.node_types.get(name) == "controller_interface":
        return f" <<GM d{domain_list(transmits)}>>", GM_FILL
    parts = [f"{label} d{domain_list(domains)}" for label, domains in (("TT", transmits), ("TR", receives)) if domains]
    color = {(True, True): TT_TR_FILL, (True, False): TT_FILL}.get((bool(transmits), bool(receives)), TR_FILL)
    return f" <<{' | '.join(parts)}>>", color


def _macsec_node_style(name, state) -> tuple[str, str]:
    """Stereotype and fill for a node in the MACsec view: key server, member, disabled, or no MACsec at all."""
    config = state.macsec_cfg.get(name)
    if config is None:
        return "", NEUTRAL
    if config["mode"] == "disabled":
        return " <<MACsec disabled>>", NEUTRAL
    key_server = config["key_role"] == "key_server_always"
    return (" <<MACsec key server>>", KEY_SERVER_FILL) if key_server else (" <<MACsec>>", MACSEC_MEMBER_FILL)


#: Per-view node and edge styling. The Ethernet view has no entry.
VIEW_NODE_STYLES = {DiagramView.gptp.value: _gptp_node_style, DiagramView.macsec.value: _macsec_node_style}
VIEW_EDGE_STYLES = {DiagramView.gptp.value: _gptp_edge_style, DiagramView.macsec.value: _macsec_edge_style}


def _top_down(src, dst, state):
    """*src* and *dst* with the upper one first, by their place in the top-down layout; as declared when either has none."""
    src_key, dst_key = state.vertical.get(src), state.vertical.get(dst)
    return (dst, src) if src_key and dst_key and dst_key < src_key else (src, dst)


def render_edge(src, dst, label, state, internal=False, via=None):
    """Draw one connection in the active view's style, the upper end first so Graphviz keeps the ECU hierarchy.

    With *via*, the connection runs through that waypoint as two hops, and a hidden edge holds the waypoint under the upper end.
    """
    src, dst = _top_down(src, dst, state)
    edge_style_of = VIEW_EDGE_STYLES.get(state.view)
    style = edge_style_of(src, dst, state) if edge_style_of else DEFAULT_EDGE
    norank = "norank" if {src, dst} & state.host_ifaces else ""
    attributes = [a for a in (style.line, INTERNAL_LINE if internal else "", norank) if a]
    body = f"-[{','.join(attributes)}]-" if attributes else "--"
    text = f"{label}\\n{style.note}" if style.note else label

    def hop(near, far, hop_text, near_head, far_head):
        """One line between two components, with the given arrow heads and an optional label."""
        return f"[{near}] {near_head}{body}{far_head} [{far}]" + (f" : {hop_text}" if hop_text else "")

    if via is None:
        return hop(src, dst, text, style.head_src, style.head_dst)
    # No connector symbol at the waypoint end: the link reads port to port.
    return [hop(src, via, "", style.head_src, ""), f"[{src}] -[hidden]- [{via}]", hop(via, dst, text, "", style.head_dst)]


def physical_edges(ecus, connections):
    """Every drawable connection as ``(src, dst)``: each ECU's internal topology, then the ECU-to-ECU wiring."""
    edges = []
    for ecu in ecus:
        endpoints = (intra_ecu_endpoints(conn) for conn in topology_connections(ecu))
        edges.extend(e[:2] for e in endpoints if e is not None)
    edges.extend((conn.ecu1_port.name, conn.ecu2_port.name) for conn in connections if conn.type == "ecu_port_to_ecu_port")
    return edges


def _walk_link(start, first_hop, neighbours, node_types) -> list:
    """The nodes from *start* through *first_hop*, onward through ECU ports for as long as each has a single onward connection."""
    path = [start, first_hop]
    # Bound against a malformed loop of ECU ports.
    while node_types.get(path[-1]) == "ecu_port" and len(path) <= len(neighbours):
        onward = [n for n in neighbours[path[-1]] if n != path[-2]]
        if len(onward) != 1:
            break
        path.append(onward[0])
    return path


def resolve_links(edges, node_types):
    """Map each connection to its link, keyed by ``frozenset((src, dst))``: ``(first end, second end, near end)``.

    A walk through ECU ports ends at the next component; a dead end at an ECU port gives ``None`` as the second end.
    """
    neighbours = defaultdict(list)
    for src, dst in edges:
        neighbours[src].append(dst)
        neighbours[dst].append(src)

    links = {}
    starts = [n for n in sorted(neighbours, key=natural_key) if node_types.get(n) != "ecu_port"]
    for start in starts:
        for first_hop in neighbours[start]:
            path = _walk_link(start, first_hop, neighbours, node_types)
            end = None if node_types.get(path[-1]) == "ecu_port" else path[-1]
            for near, far in zip(path, path[1:]):
                links.setdefault(frozenset((near, far)), (start, end, near))
    return links


def node_line(name, color, state, indent="    "):
    """Declare a component in the active view. gPTP and MACsec show the node's role as a stereotype in place of the colour."""
    stereotype, color = _view_style(name, color, state)
    return f"{indent}[{name}]{stereotype} {color}"


def _view_style(name, color, state) -> tuple[str, str]:
    """The stereotype and fill of a node in the active view: the caller's colour in the Ethernet view, the node's role in the others."""
    node_style_of = VIEW_NODE_STYLES.get(state.view)
    return node_style_of(name, state) if node_style_of else ("", color)


def _note(target, fill, *body) -> list[str]:
    """A PlantUML note to the right of the component *target*, one line per *body* entry."""
    return [f"    note right of [{target}] {fill}", *(f"        {line}" for line in body), END_NOTE]


def _list_lines(label, values) -> list[str]:
    """``label:`` followed by one ``- value`` line each, or ``label: None`` when there are none."""
    if not values:
        return [f"{label}: None"]
    return [f"{label}:", *(f"- {value}" for value in values)]


def draw_ports_uml(port_name, uml_lines, state):
    """Add an ECU port inside its ECU's package, where the connections leaving the ECU attach."""
    stereotype, color = _view_style(port_name, ECU_PORT_FILL, state)
    uml_lines.append(f"  [{port_name}]{stereotype} {color}")
    state.register(port_name)


def phy_alias(port_name) -> str:
    """The PlantUML alias of an ECU port's PHY."""
    return f"{port_name}_phy"


def phy_line(port_name, state, indent) -> str:
    """Declare an ECU port's PHY, labelled with its kind and details (see :func:`~.collect.phy_label`)."""
    return f'{indent}component "{state.phys[port_name][0]}" as {phy_alias(port_name)} {PHY_FILL}'


def hosted_phy_lines(host, state) -> list[str]:
    """The PHYs integrated in the controller interface *host*, declared inside its controller's package next to it."""
    return [phy_line(port_name, state, "    ") for port_name, (_, phy_host) in state.phys.items() if phy_host == host]


def draw_iface_info_uml(iface_name, state, uml_lines):
    """Draw interface metadata annotations (MAC, VLANs, multicast, IPs) in UML."""
    for viface in state.iface_info_nodes[iface_name]["vfaces"]:
        body = [
            f"**viface: {viface.get('name')}**",
            f"vlan_id: {viface.get('vlanid')}",
            *_list_lines("multicast", viface.get("multicast")),
            *_list_lines("ip_addresses", viface.get("addresses")),
        ]
        uml_lines.extend(_note(iface_name, NOTE_IFACE_FILL, *body))


def draw_qos_info_uml(iface_name, state, uml_lines):
    """Draw QoS (HTB) configuration annotations in UML."""
    htb = state.qos_nodes[iface_name]
    uml_lines.extend(_note(iface_name, NOTE_QOS_FILL, "**HTB**", f"Root ID: {htb['root_id']}", f"Default Class: {htb['default_class']}"))


def draw_qos_info_uml_switch(port_name, state, uml_lines):
    """Draw QoS traffic class annotations for a switch port in UML."""
    for tc in state.qos_nodes[port_name]:
        body = [f"**{tc['tc_name']}**", f"pcp: {tc['pcp']}", f"ipv: {tc['ipv']}", f"**{tc.get('type', 'None')}**", *tc.get("params", [])]
        uml_lines.extend(_note(port_name, NOTE_QOS_FILL, *body))


def draw_iface_uml(iface_name, state, uml_lines):
    """Draw one controller interface with whichever annotations were collected for it."""
    uml_lines.append(node_line(iface_name, IFACE_FILL, state))
    uml_lines.extend(hosted_phy_lines(iface_name, state))
    notes = (
        (state.iface_info_nodes, draw_iface_info_uml),
        (state.qos_nodes, draw_qos_info_uml),
    )
    for nodes, draw_note in notes:
        if iface_name in nodes:
            draw_note(iface_name, state, uml_lines)
    state.register(iface_name)


def layout_key(name, state) -> tuple:
    """Declaration order: nodes wired to a switch port in that port's order first, the rest by name."""
    rank = state.layout_rank.get(name)
    return (0, rank, natural_key(name)) if rank is not None else (1, (0, 0), natural_key(name))


def draw_controllers_uml(ecu_nodes, state, uml_lines):
    """Draw all controllers and their interfaces with optional annotations in UML."""
    uml_lines.append("  ' Controllers")
    controllers = sorted(ecu_nodes["controllers"].items(), key=lambda item: min((layout_key(i, state) for i in item[1]), default=(2,)))
    for controller_name, iface_dict in controllers:
        uml_lines.append(f'  package "Controller: {controller_name}" {CONTROLLER_FILL} {{')
        for iface_name in iface_dict:
            draw_iface_uml(iface_name, state, uml_lines)
        hosted = ecu_nodes.get("compute", {}).get(controller_name)
        if hosted is not None:
            draw_virtualization_uml(controller_name, hosted, state, uml_lines, depth=2, draw_ifaces=False)
        uml_lines.append("  }")


def _draw_virtual_switch(owner_name, switch_name, port_dict, state, uml_lines, indent):
    """Draw one virtual switch and its ports as a package."""
    # Alias needed: PlantUML merges packages of the same name.
    uml_lines.append(f'{indent}package "Virtual switch: {switch_name}" as {alias("vswitch", owner_name, switch_name)} {SWITCH_FILL} {{')
    for port_name in port_dict:
        uml_lines.append(node_line(port_name, SWITCH_PORT_FILL, state, indent=indent + "  "))
        state.register(port_name)
    uml_lines.append(f"{indent}}}")


def draw_virtualization_uml(owner_name, tree, state, uml_lines, depth, draw_ifaces=True):
    """Draw the virtual switches and compute nodes a controller hosts, each compute node as a package nested in its parent."""
    indent = "  " * depth
    if draw_ifaces:
        for iface_name in tree["ifaces"]:
            draw_iface_uml(iface_name, state, uml_lines)
    for switch_name, port_dict in tree["switches"].items():
        _draw_virtual_switch(owner_name, switch_name, port_dict, state, uml_lines, indent)
    for node_name, subtree in tree["children"].items():
        uml_lines.append(f'{indent}package "Compute node: {node_name}" as {alias("compute", owner_name, node_name)} {COMPUTE_NODE_FILL} {{')
        draw_virtualization_uml(node_name, subtree, state, uml_lines, depth + 1)
        uml_lines.append(f"{indent}}}")


def _draw_switch_port(port_name, state, uml_lines):
    """Draw one switch port with the QoS annotation collected for it."""
    uml_lines.append(node_line(port_name, SWITCH_PORT_FILL, state))
    if port_name in state.qos_nodes:
        draw_qos_info_uml_switch(port_name, state, uml_lines)
    state.register(port_name)


def _draw_host_controller(switch_name, host, state, uml_lines):
    """Draw a switch's host controller and its interfaces as a package inside the switch."""
    host_name, host_ifaces = host
    # Alias needed: every host controller has the same name, and PlantUML merges same-named packages.
    uml_lines.append(f'    package "Host controller: {host_name}" as {alias("host", switch_name, host_name)} {CONTROLLER_FILL} {{')
    for iface_name in host_ifaces:
        draw_iface_uml(iface_name, state, uml_lines)
    uml_lines.append("    }")


def _hidden_port_edges(ports, host_ifaces, uml_lines):
    """Hidden edges that hold a switch's ports side by side in silicon order, and its host controller below them."""
    # Without them the layout engine shuffles the ports.
    for left, right in zip(ports, ports[1:]):
        uml_lines.append(f"  [{left}] -[hidden]right- [{right}]")
    if host_ifaces and ports:
        # Anchored to the outer ports: the CPU port would drag the host controller up.
        for anchor in dict.fromkeys((ports[0], ports[-1])):
            uml_lines.extend(f"  [{anchor}] -[hidden]- [{iface_name}]" for iface_name in host_ifaces)


def draw_switches_uml(ecu_nodes, state, uml_lines):
    """Draw all switches and their ports with optional annotations in UML."""
    uml_lines.append("  ' Switches")
    for switch_name, port_dict in ecu_nodes["switches"].items():
        uml_lines.append(f'  package "Switch: {switch_name}" {SWITCH_FILL} {{')
        for port_name in port_dict:
            _draw_switch_port(port_name, state, uml_lines)
        host = ecu_nodes.get("host_controllers", {}).get(switch_name)
        if host is not None:
            _draw_host_controller(switch_name, host, state, uml_lines)
        uml_lines.append("  }")
        _hidden_port_edges(list(port_dict), host[1] if host is not None else [], uml_lines)


def switch_port_layout_ranks(ecu, ecu_nodes):
    """Map each node wired to a switch port inside *ecu* to that port's ``(switch index, port index)``.

    Declaration order breaks layout ties, so nodes declared in switch port order do not cross.
    """
    port_place = {}
    for switch_index, port_dict in enumerate(ecu_nodes["switches"].values()):
        for port_index, port_name in enumerate(port_dict):
            port_place[port_name] = (switch_index, port_index)

    ranks: dict[str, tuple] = {}
    for conn in topology_connections(ecu):
        endpoints = intra_ecu_endpoints(conn)
        if endpoints is None:
            continue
        src, dst, _ = endpoints
        for here, there in ((src, dst), (dst, src)):
            if there in port_place and here not in port_place:
                ranks[here] = min(ranks.get(here, port_place[there]), port_place[there])
    return ranks


def generate_ecu_uml(ecu_name, uml_lines, state):
    """Draw an ECU and all its ports, controllers, and switches in UML."""
    ecu_nodes = state.ecu_data[ecu_name]

    # Sorted: the ports come from a set.
    ports = sorted(ecu_nodes["ports"], key=lambda name: layout_key(name, state))
    for port_name in ports:
        draw_ports_uml(port_name, uml_lines, state)
    # Hidden edges keep the ports in order on each border.
    bottom = [p for p in ports if p in state.out_ports]
    for row in ([p for p in ports if p not in state.out_ports], bottom):
        uml_lines.extend(f"  [{left}] -[hidden]right- [{right}]" for left, right in zip(row, row[1:]))
    # PHYs not in a controller sit in the ECU, next to the ports.
    uml_lines.extend(phy_line(p, state, "  ") for p in ports if p in state.phys and state.phys[p][1] is None)

    if ecu_nodes["controllers"] or ecu_nodes.get("host_controllers"):
        draw_controllers_uml(ecu_nodes, state, uml_lines)

    if ecu_nodes["switches"]:
        draw_switches_uml(ecu_nodes, state, uml_lines)

    # Hidden edges from the controllers hold bottom-border ports at the bottom. Emitted last: an edge declares any unknown
    # component it names, which would pull it out of its package.
    anchors = [i for ifaces in ecu_nodes["controllers"].values() for i in ifaces] or [p for d in ecu_nodes["switches"].values() for p in d]
    uml_lines.extend(f"  [{anchor}] -[hidden]- [{port}]" for anchor in anchors for port in bottom)
