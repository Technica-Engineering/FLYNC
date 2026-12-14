"""
Generate a mermaid diagram of the power planes of a workspace and of the power and wake-up links of one ECU.

The diagram is derived from the workspace model, so the picture in the documentation cannot drift away from the YAML
it describes. It has two parts:

1. **Power planes** - every plane of ``topology/power_planes.flync.yaml``, and for each switched plane the ECU output
   that feeds it.
2. **Example** - one focus ECU (default: ``zonal_gateway``) with the planes it is supplied from, the planes it switches
   on for other ECUs, and one wake-up link per peer ECU that names each mechanism and its direction.

Thick orange arrows carry power, dashed blue arrows carry wake-up.

Peers are resolved from the model: Ethernet wakes through the link partner of the port, CAN partial networking wakes
through the wake frames that pass the peer's wake filters. A hard-wired pin is not wired in the model; it is resolved
when the description of either end names the other end as ``<ecu>.<wake name>``. A wake that resolves to no peer is
drawn as a dashed box of its own.

Usage::

    python generate_power_wakeup_diagram.py <workspace> [-f <ecu>] [-o <output file>]
"""

import argparse
import sys
from pathlib import Path

from flync.model.flync_4_power.power import (
    CANWakeInput,
    CANWakeOutput,
    EthernetWakeInput,
    EthernetWakeOutput,
    PinWakeInput,
    PinWakeOutput,
)
from flync.model.flync_4_power.validators import _ethernet_links
from flync.sdk.helpers.validation_helpers import validate_workspace

EXPORT_DIR = Path(__file__).resolve().parent / ".." / "_static" / "mermaid"
DEFAULT_OUTPUT = EXPORT_DIR / "power_wakeup.mmd"
DEFAULT_FOCUS = "zonal_gateway"

POWER_STYLE = "stroke:#d97706,stroke-width:3px"
WAKE_STYLE = "stroke:#2563eb,stroke-width:2px"
CLASS_DEFS = [
    "classDef plane fill:#fff4d6,stroke:#d97706,color:#000",
    "classDef focus fill:#dbeafe,stroke:#1d4ed8,stroke-width:3px,color:#000",
    "classDef ecu fill:#f8fafc,stroke:#64748b,color:#000",
    "classDef local fill:#ffffff,stroke:#2563eb,stroke-dasharray:4 3,color:#000",
]
SWITCH_NAMES = {"efuse": "eFuse", "relay": "relay", "none": "direct feed"}
PLANE_SOURCES = {"battery": "battery, permanent", "ignition": "ignition-switched"}
PIN_LINE = "hard-wired wake line"


# --------------------------------------------------------------------------- labels


def _label(*lines: str) -> str:
    """Quote a mermaid label, joining the non-empty lines with line breaks."""
    return '"' + "<br/>".join(str(line).replace('"', "'") for line in lines if line) + '"'


def _plane_label(plane) -> str:
    return _label(plane.name, PLANE_SOURCES.get(plane.source, plane.source or ""))


def _switch(output) -> str:
    return SWITCH_NAMES.get(output.switch, output.switch)


def _can_text(frame) -> str:
    return f"CAN NM frame 0x{frame.frame_ref:03X}"


# --------------------------------------------------------------------------- diagram


class _Diagram:
    """Collects nodes and edges, and remembers which edges carry power and which carry wake-up for styling."""

    def __init__(self) -> None:
        self.lines: list[str] = ["flowchart LR"]
        self.edges: list[str] = []
        self.power: list[int] = []
        self.wake: list[int] = []

    def edge(self, source: str, arrow: str, target: str, label: str, kind: str) -> None:
        text = f"|{label}|" if label else ""
        (self.power if kind == "power" else self.wake).append(len(self.edges))
        self.edges.append(f"    {source} {arrow}{text} {target}")

    def render(self) -> str:
        out = [*self.lines, "", *self.edges, ""]
        if self.power:
            out.append(f"    linkStyle {','.join(map(str, self.power))} {POWER_STYLE}")
        if self.wake:
            out.append(f"    linkStyle {','.join(map(str, self.wake))} {WAKE_STYLE}")
        out.extend(f"    {line}" for line in CLASS_DEFS)
        return "\n".join(out) + "\n"


# --------------------------------------------------------------------------- part 1: power planes


def _add_planes_part(diagram: _Diagram, planes: dict, powered: dict) -> None:
    for plane in planes.values():
        diagram.lines.append(f"    P_{plane.name}[{_plane_label(plane)}]:::plane")

    for ecu, power in powered.items():
        inputs = {i.name: i.power_plane for i in power.power_inputs}
        for output in power.power_outputs:
            if output.fed_from in inputs:
                diagram.edge(f"P_{inputs[output.fed_from]}", "==>", f"P_{output.supplies}", _label(f"{_switch(output)} in {ecu}"), "power")


# --------------------------------------------------------------------------- wake-up peers


def _others(powered: dict, focus: str):
    return ((peer, power) for peer, power in powered.items() if peer != focus)


def _sent_frames(power) -> list:
    return [frame for out in power.wake_outputs if isinstance(out, CANWakeOutput) for frame in out.wake_frames]


def _filters(power) -> list:
    return [f for inp in power.wake_inputs if isinstance(inp, CANWakeInput) for f in inp.wake_filters]


def _passing(filters: list, frames: list) -> list:
    """Return the frames that pass at least one of the wake filters."""
    return [frame for frame in frames if any(f.matches(frame.frame_ref, frame.id_format) for f in filters)]


def _pin_wired(ecu_a: str, wake_a, ecu_b: str, wake_b) -> bool:
    """A pin wake line is wired when the description of either end names the other end as ``<ecu>.<wake name>``."""
    return f"{ecu_b}.{wake_b.name}" in (wake_a.description or "") or f"{ecu_a}.{wake_a.name}" in (wake_b.description or "")


def _input_peers(wake, focus: str, powered: dict, links: dict) -> list[tuple[str, str]]:
    """Return ``(peer, mechanism)`` for every peer ECU that can trigger the wake input *wake* of *focus*."""
    if isinstance(wake, EthernetWakeInput):
        return [(peer, f"Ethernet {wake.mechanism.upper()}") for peer, _port in links.get(wake.port, [])]
    if isinstance(wake, CANWakeInput):
        return [(peer, _can_text(frame)) for peer, power in _others(powered, focus) for frame in _passing(wake.wake_filters, _sent_frames(power))]
    if isinstance(wake, PinWakeInput):
        return [
            (peer, PIN_LINE)
            for peer, power in _others(powered, focus)
            for out in power.wake_outputs
            if isinstance(out, PinWakeOutput) and _pin_wired(focus, wake, peer, out)
        ]
    return []


def _output_peers(wake, focus: str, powered: dict, links: dict) -> list[tuple[str, str]]:
    """Return ``(peer, mechanism)`` for every peer ECU that the wake output *wake* of *focus* reaches."""
    if isinstance(wake, EthernetWakeOutput):
        return [(peer, f"Ethernet {wake.mechanism.upper()}") for peer, _port in links.get(wake.port, [])]
    if isinstance(wake, CANWakeOutput):
        return [(peer, _can_text(frame)) for peer, power in _others(powered, focus) for frame in _passing(_filters(power), wake.wake_frames)]
    if isinstance(wake, PinWakeOutput):
        return [
            (peer, PIN_LINE)
            for peer, power in _others(powered, focus)
            for inp in power.wake_inputs
            if isinstance(inp, PinWakeInput) and _pin_wired(focus, wake, peer, inp)
        ]
    return []


def _peer_wakes(model, focus, powered: dict) -> tuple[dict, list]:
    """
    Resolve the wake inputs and outputs of *focus* to peer ECUs.

    Returns ``{peer: {"in": [...], "out": [...]}}`` with the mechanisms per direction, and ``(direction, wake)`` for
    every wake that reaches no peer. Wakes by a power input are drawn with the supply planes, not here.
    """
    links = _ethernet_links(model)
    peers: dict[str, dict[str, list[str]]] = {}
    unresolved = []

    sides = [("in", focus.power.wake_inputs, _input_peers), ("out", focus.power.wake_outputs, _output_peers)]
    for direction, wakes, resolve in sides:
        for wake in wakes:
            if wake.type == "power_input":
                continue
            found = resolve(wake, focus.name, powered, links)
            if not found:
                unresolved.append((direction, wake))
            for peer, text in found:
                _add_mechanism(peers, peer, direction, text)
    return peers, unresolved


def _add_mechanism(peers: dict, peer: str, direction: str, text: str) -> None:
    entry = peers.setdefault(peer, {"in": [], "out": []})
    if text not in entry[direction]:
        entry[direction].append(text)


def _wake_link_label(focus: str, peer: str, entry: dict) -> str:
    both = [m for m in entry["in"] if m in entry["out"]]
    lines = [f"{m}, both ways" for m in both]
    lines += [f"{m} wakes {peer}" for m in entry["out"] if m not in both]
    lines += [f"{m} wakes {focus}" for m in entry["in"] if m not in both]
    return _label(*lines)


def _unresolved_label(wake) -> str:
    where = {"pin": f"pin {getattr(wake, 'pin', '')}", "timer": f"timer, every {getattr(wake, 'interval_s', '?')} s"}
    return _label(f"{wake.name}: {where.get(wake.type, wake.type)}", wake.description or "")


# --------------------------------------------------------------------------- part 2: example ECU


class _Example:
    """The example part: the focus ECU, its planes, and its peers. Each node is declared once."""

    def __init__(self, diagram: _Diagram, focus, planes: dict, powered: dict) -> None:
        self.diagram = diagram
        self.focus = focus
        self.planes = planes
        self.powered = powered
        self.node_id = f"F_{focus.name}"
        self.nodes: dict[str, str] = {self.node_id: f"{self.node_id}[{_label(focus.name)}]:::focus"}

    def plane(self, name: str) -> str:
        node = f"E_{name}"
        self.nodes.setdefault(node, f"{node}[{_plane_label(self.planes[name])}]:::plane")
        return node

    def peer(self, name: str) -> str:
        node = f"N_{name}"
        self.nodes.setdefault(node, f"{node}[{_label(name)}]:::ecu")
        return node

    def add_supplies(self) -> None:
        """The planes the focus ECU is supplied from, and the sense inputs that wake it."""
        wakes_on = {w.input for w in self.focus.power.wake_inputs if w.type == "power_input"}
        for supply in self.focus.power.power_inputs:
            node = self.plane(supply.power_plane)
            if supply.usage == "supply":
                self.diagram.edge(node, "==>", self.node_id, _label("supply"), "power")
            elif supply.name in wakes_on:
                self.diagram.edge(node, "-.->", self.node_id, _label("sense line, wakes on ignition"), "wake")
            else:
                self.diagram.edge(node, "-->", self.node_id, _label("sense line"), "power")

    def add_outputs(self) -> None:
        """The planes the focus ECU switches on, and the ECUs supplied from them."""
        for output in self.focus.power.power_outputs:
            node = self.plane(output.supplies)
            condition = f"on while {', '.join(output.active_in.relevance_bits)} is requested" if output.active_in else ""
            self.diagram.edge(self.node_id, "==>", node, _label(f"{_switch(output)} {output.name}", condition), "power")
            for peer, power in _others(self.powered, self.focus.name):
                if any(i.power_plane == output.supplies and i.usage == "supply" for i in power.power_inputs):
                    note = "" if power.wake_inputs else "no wake input: starts when the plane is switched on"
                    self.diagram.edge(node, "==>", self.peer(peer), _label("supply", note), "power")

    def add_wakes(self, model) -> None:
        """One wake-up link per peer ECU, and a box of its own for every wake that reaches no peer."""
        peers, unresolved = _peer_wakes(model, self.focus, self.powered)
        for peer, entry in peers.items():
            label = _wake_link_label(self.focus.name, peer, entry)
            if entry["in"] and entry["out"]:
                self.diagram.edge(self.node_id, "<-.->", self.peer(peer), label, "wake")
            elif entry["out"]:
                self.diagram.edge(self.node_id, "-.->", self.peer(peer), label, "wake")
            else:
                self.diagram.edge(self.peer(peer), "-.->", self.node_id, label, "wake")

        for direction, wake in unresolved:
            node = f"L_{direction}_{wake.name}"
            self.nodes[node] = f"{node}[{_unresolved_label(wake)}]:::local"
            source, target = (node, self.node_id) if direction == "in" else (self.node_id, node)
            self.diagram.edge(source, "-.->", target, "", "wake")

    def close(self) -> None:
        self.diagram.lines.append(f"    subgraph part_example[{_label(f'Example: {self.focus.name}')}]")
        self.diagram.lines.append("        direction LR")
        self.diagram.lines.extend(f"        {line}" for line in self.nodes.values())
        self.diagram.lines.append("    end")


def _planes_and_powered(model) -> tuple[dict, dict]:
    planes = {plane.name: plane for plane in model.topology.power_planes}
    powered = {ecu.name: ecu.power for ecu in model.ecus if ecu.power is not None}
    return planes, powered


def render_planes(model) -> str:
    """The power planes of the system and the ECU outputs that switch them. Drawn on its own so it always comes first."""
    planes, powered = _planes_and_powered(model)
    diagram = _Diagram()
    _add_planes_part(diagram, planes, powered)
    return diagram.render()


def render_example(model, focus_name: str = DEFAULT_FOCUS) -> str:
    """One focus ECU with the planes it uses and one wake-up link per peer."""
    planes, powered = _planes_and_powered(model)
    focus = next((ecu for ecu in model.ecus if ecu.name == focus_name), None)
    if focus is None or focus.power is None:
        raise ValueError(f"ECU '{focus_name}' has no power.flync.yaml")

    diagram = _Diagram()
    example = _Example(diagram, focus, planes, powered)
    example.add_supplies()
    example.add_outputs()
    example.add_wakes(model)
    example.close()
    return diagram.render()


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("workspace", type=Path)
    parser.add_argument("-f", "--focus", default=DEFAULT_FOCUS, help="ECU shown in the example part")
    parser.add_argument("-o", "--output", type=Path, default=DEFAULT_OUTPUT)
    args = parser.parse_args(argv)

    result = validate_workspace(args.workspace)
    if result.model is None:
        print(f"{args.workspace} did not load", file=sys.stderr)
        return 1

    args.output.parent.mkdir(parents=True, exist_ok=True)
    outputs = {
        args.output.with_name("power_planes.mmd"): render_planes(result.model),
        args.output: render_example(result.model, args.focus),
    }
    for path, text in outputs.items():
        path.write_text(text, encoding="utf-8")
        print(f"wrote {path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
