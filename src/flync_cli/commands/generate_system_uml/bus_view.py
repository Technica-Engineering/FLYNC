"""The CAN and LIN view: each bus as a shared medium, with the interfaces attached to it."""

from collections import defaultdict
from dataclasses import dataclass, field
from typing import Any

from .common import CONTROLLER_FILL, ECU_FILL, MEDIUM_FILL, STYLE_LINES, DiagramView, alias, format_bitrate, natural_key

BUS_INTERFACE_COLORS = {"can_node": "#7DD3FC", "lin_master": "#34D399", "lin_slave": "#A7F3D0"}


def _bus_definitions(flync, kind) -> dict:
    """``{name: bus}`` for the CAN or LIN buses declared under ``communication/channels``."""
    channels = flync.communication.channels if flync.communication else None
    if channels is None:
        return {}
    buses = channels.can_buses if kind == DiagramView.can.value else channels.lin_buses
    return {bus.name: bus for bus in buses or []}


def _bus_label(kind, name, bus) -> str:
    """The text on a bus: its kind, name and bit rate, and the CAN FD data rate where FD is on."""
    label = f"{kind.upper()} bus: {name}"
    if bus is None:
        return label
    rate = format_bitrate(bus.baud_rate)
    if kind == DiagramView.can.value and bus.fd_enabled and bus.fd_baud_rate:
        rate += f" | FD {format_bitrate(bus.fd_baud_rate)}"
    return f"{label}\\n{rate}"


@dataclass
class _Attachment:
    """One interface on a bus, as the diagram draws it: where it sits, what role it plays and the interface itself."""

    ecu_name: str
    controller_name: str
    interface_name: str
    role: str  #: ``can_node``, ``lin_master`` or ``lin_slave``
    interface: Any


def _attachments(connection, kind) -> list[_Attachment]:
    """The interfaces on the ports a ``can_bus`` or ``lin_bus`` connection of the system topology wires."""
    attachments = []
    for node in connection.nodes:
        iface = node.interface
        if iface is None or node.controller_name is None:
            continue
        role = "can_node" if kind == DiagramView.can.value else f"lin_{node.role}"
        attachments.append(_Attachment(node.ecu_name, node.controller_name, iface.name, role, iface))
    return attachments


def _lin_slave_label(iface) -> str:
    """``slave NAD 0x..`` when the interface has a configured node address, else just ``slave``."""
    nad = getattr(iface, "configured_nad", None)
    return f"slave NAD 0x{nad:02X}" if isinstance(nad, int) else "slave"


def _can_label(iface) -> str:
    """Frame counts of a CAN interface (J1939 frames included), and its J1939 source address where it has one."""
    if iface is None:
        return ""
    sent = len(iface.sender_frames or []) + len(getattr(iface, "j1939_sender_frames", None) or [])
    received = len(iface.receiver_frames or []) + len(getattr(iface, "j1939_receiver_frames", None) or [])
    label = f"tx {sent} / rx {received} frames"
    source_address = getattr(iface, "source_address", None)
    if isinstance(source_address, int):
        label += f"\\nSA 0x{source_address:02X}"
    return label


def _attachment_label(attachment, iface) -> str:
    """What the line from a bus to an interface says: frame counts on CAN, the role and NAD on LIN."""
    if attachment.role == "lin_master":
        return "master"
    if attachment.role == "lin_slave":
        return _lin_slave_label(iface)
    return _can_label(iface)


def _attachment_order(attachment) -> tuple:
    """LIN master first, then everyone else by ECU, controller and interface name."""
    return (
        0 if attachment.role == "lin_master" else 1,
        natural_key(attachment.ecu_name),
        natural_key(attachment.controller_name),
        natural_key(attachment.interface_name),
    )


@dataclass
class _BusDiagram:
    """The parts of a bus view, kept apart because each lands in a different place in the diagram."""

    #: {ecu: {controller: [(alias, interface, role)]}}, drawn as the ECU and controller packages.
    members: defaultdict = field(default_factory=lambda: defaultdict(lambda: defaultdict(list)))
    bus_lines: list[str] = field(default_factory=list)
    edge_lines: list[str] = field(default_factory=list)
    layout_lines: list[str] = field(default_factory=list)


def _collect_buses(flync, kind, ecus_by_name) -> _BusDiagram:
    """Collect every bus that has an attachment of one of *ecus_by_name*: its declaration, its edges and the interfaces on it."""
    diagram = _BusDiagram()
    wiring = flync.topology.can_topology if kind == DiagramView.can.value else flync.topology.lin_topology
    connections = wiring.connections if wiring is not None else []
    definitions = _bus_definitions(flync, kind)

    for connection in sorted(connections, key=lambda c: natural_key(c.id)):
        attachments = sorted((a for a in _attachments(connection, kind) if a.ecu_name in ecus_by_name), key=_attachment_order)
        if not attachments:
            continue
        bus_alias = alias(kind, "bus", connection.id)
        diagram.bus_lines.append(f'queue "{_bus_label(kind, connection.id, definitions.get(connection.id))}" as {bus_alias} {MEDIUM_FILL}')
        aliases = []
        for attachment in attachments:
            iface_alias = alias(kind, attachment.ecu_name, attachment.controller_name, attachment.interface_name)
            diagram.members[attachment.ecu_name][attachment.controller_name].append((iface_alias, attachment.interface_name, attachment.role))
            label = _attachment_label(attachment, attachment.interface)
            diagram.edge_lines.append(f"{bus_alias} -down- {iface_alias}" + (f" : {label}" if label else ""))
            aliases.append(iface_alias)
        # Hidden edges: side by side, not chained.
        diagram.layout_lines.extend(f"{left} -[hidden]right- {right}" for left, right in zip(aliases, aliases[1:]))
    return diagram


def _ecu_packages(members) -> list[str]:
    """The ECU packages, each holding a package per controller with the attached interfaces as components."""
    lines = []
    for ecu_name in sorted(members, key=natural_key):
        lines.append(f'package "{ecu_name}" {ECU_FILL} {{')
        for controller_name in sorted(members[ecu_name], key=natural_key):
            lines.append(f'  package "Controller: {controller_name}" {CONTROLLER_FILL} {{')
            lines.extend(
                f'    component "{name}" as {iface_alias} {BUS_INTERFACE_COLORS[role]}'
                for iface_alias, name, role in members[ecu_name][controller_name]
            )
            lines.append("  }")
        lines.extend(["}", ""])
    return lines


def parse_and_generate_bus_uml(flync, kind: str, ecus) -> tuple[list[str], set[str]]:
    """Generate the CAN or LIN view: each bus as a shared medium with its attached interfaces.

    Returns the PlantUML lines and the ECUs drawn. ``--target-ecu`` draws only the attachments of that ECU.
    """
    diagram = _collect_buses(flync, kind, {ecu.name: ecu for ecu in ecus})
    return [
        "@startuml",
        "skinparam linetype ortho",
        *STYLE_LINES,
        "skinparam RankSep 150",
        "",
        # Declared first and linked down, so each bus is drawn above its interfaces.
        *diagram.bus_lines,
        "",
        *_ecu_packages(diagram.members),
        f"' {kind.upper()} Bus Attachments",
        *diagram.edge_lines,
        *diagram.layout_lines,
        "@enduml",
    ], set(diagram.members)
