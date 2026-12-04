"""
Migration of a FLYNC 0.15 workspace to the 0.16 schema.

The registry allows one migration per release, so every breaking 0.16 change is a step of
:class:`Migration016`. Each step is idempotent on its own and resolves references with the lookup
rules 0.15 itself used, so a reference that loaded on 0.15 keeps pointing at the same frame.
See ``docs/source/model_change_history/v0_15_0_16.rst``.
"""

from __future__ import annotations

import logging
from typing import Any, Iterator

from flync.core.utils.bus_ports import can_transceiver_for_bus, lin_max_baud_rate_for_bus
from flync.core.version_migrators._base import Documents, FLYNCMigration, migration
from flync.core.version_migrators.migrations.v0_14_to_0_15 import Node, _can_interfaces, _dicts, _is_can_id, _walk

logger = logging.getLogger(__name__)

_PDU2_MIN_FORMAT = 240


def _pgn(frame: Node) -> int | None:
    """PGN of a J1939 frame document, as ``J1939Frame.pgn`` computes it; ``None`` when a field is missing."""
    edp, dp, pf, ps = (frame.get(key) for key in ("extended_data_page", "data_page", "pdu_format", "pdu_specific"))
    if not (_is_can_id(edp) and _is_can_id(dp) and _is_can_id(pf) and _is_can_id(ps)):
        return None
    return (edp << 17) | (dp << 16) | (pf << 8) | (ps if pf >= _PDU2_MIN_FORMAT else 0)


def _j1939_frames(documents: Documents) -> Iterator[tuple[str, int, str]]:
    """Yield ``(bus name, pgn, frame name)`` for every named J1939 frame of a bus document."""
    for content in documents.values():
        for bus in (node for node in _walk(content) if isinstance(node.get("name"), str)):
            for frame in _dicts(bus.get("frames")):
                pgn = _pgn(frame) if frame.get("type") == "j1939" else None
                if pgn is not None and isinstance(frame.get("name"), str):
                    yield bus["name"], pgn, frame["name"]


def _j1939_frame_names_by_bus(documents: Documents) -> dict[str, dict[int, str | None]]:
    """
    Return ``{bus name: {pgn: frame name}}``.

    0.15 rejected two J1939 frames with one PGN on a bus (error 346), so a PGN names one frame. A PGN
    that several frames share maps to ``None``: the reference it is in cannot be resolved.
    """
    buses: dict[str, dict[int, str | None]] = {}
    for bus, pgn, name in _j1939_frames(documents):
        names = buses.setdefault(bus, {})
        names[pgn] = name if pgn not in names else None
    return buses


def _migrate_j1939_frame_refs_to_names(documents: Documents) -> None:
    """
    ``J1939FrameRef`` addresses its frame by ``frame_ref`` (name) or ``can_id`` instead of ``pgn``.

    0.15 resolved a ``pgn`` on the ``bus_ref`` of the owning interface, where a PGN was unique, so the
    reference becomes the name of that frame. A ``pgn`` that names no frame, or several, did not load
    on 0.15 either; it is left in place so the load reports the reference.
    """
    frames_by_bus = _j1939_frame_names_by_bus(documents)
    for uri, interface in _can_interfaces(documents):
        bus: Any = interface.get("bus_ref")
        names = frames_by_bus.get(bus, {}) if isinstance(bus, str) else {}
        for field in ("j1939_sender_frames", "j1939_receiver_frames"):
            for ref in _dicts(interface.get(field)):
                problem = _pgn_ref_to_name(ref, names)
                if problem is not None:
                    logger.warning("%s: %s: %s on bus %r; the reference is left unchanged.", uri, field, problem, bus)


def _pgn_ref_to_name(ref: Node, names: dict[int, str | None]) -> str | None:
    """Replace the ``pgn`` of *ref* with the ``frame_ref`` it names in *names*; return why it cannot, if so."""
    pgn = ref.get("pgn")
    if not _is_can_id(pgn):
        return None
    name = names.get(pgn)
    if name is None:
        return f"{'several J1939 frames share' if pgn in names else 'no J1939 frame has'} PGN {pgn:#x}"
    del ref["pgn"]
    ref.setdefault("frame_ref", name)
    return None


def _lin_interfaces(documents: Documents) -> Iterator[Node]:
    """
    Yield every LIN interface in the workspace.

    An interface is normally its own document under a ``lin_interfaces`` folder; one written inline
    in a ``lin_interfaces`` list of its controller is found as well.
    """
    for uri, content in documents.items():
        folders = uri.replace("\\", "/").split("/")[:-1]
        if isinstance(content, dict) and "lin_interfaces" in folders:
            yield content
        for node in _walk(content):
            yield from _dicts(node.get("lin_interfaces"))


def _drop_lin_frame_ref_bus(documents: Documents) -> None:
    """``LINFrameRef`` drops ``bus_ref``; the bus is that of the owning interface (its ``bus_ref`` in 0.15)."""
    for interface in _lin_interfaces(documents):
        for field in ("sender_frames", "receiver_frames"):
            for ref in _dicts(interface.get(field)):
                ref.pop("bus_ref", None)


#: The type of a topology connection that joins an ECU port to the controller interface running on it, whatever the kind of the two.
_CONNECTION_TYPE = "ecu_port_to_controller_interface"

#: Folder inside an ECU folder that holds its port files.
_PORTS_FOLDER = "ports"

#: The port kinds, each stored in ``<ecu>/ports/<kind>_ports.flync.yaml``.
_PORT_KINDS = ("ethernet", "can", "lin")

#: The document at the workspace root that marks a system workspace, as opposed to a workspace holding one ECU.
_SYSTEM_DOCUMENT = "system_metadata.flync.yaml"


def _ports_uri(ecu_dir: str, kind: str) -> str:
    """The URI of the ``kind`` port file of the ECU in ``ecu_dir``."""
    return _in_dir(ecu_dir, f"{_PORTS_FOLDER}/{kind}_ports.flync.yaml")


def _ecu_dirs(documents: Documents) -> set[str]:
    """The folders of every ECU in the workspace, recognised by their ``controllers`` folder; the workspace root is the empty string."""
    folders = (_ecu_dir(uri) for uri in documents)
    return {folder for folder in folders if folder is not None}


def _migrate_ecu_ports_to_ethernet_ports(documents: Documents) -> None:
    """
    The Ethernet ports of an ECU are called ``ethernet_ports``, since ``can_ports`` and ``lin_ports`` sit next to them.

    ``<ecu>/ports.flync.yaml`` (root key ``ports``) becomes ``<ecu>/ports/ethernet_ports.flync.yaml`` (root key ``ethernet_ports``), and a
    ``ports`` list written inline in an ECU document is renamed the same way. The switch ports of a switch and every other ``ports``
    stay as they are. A workspace that already has the new file is left alone.
    """
    ecu_dirs = _ecu_dirs(documents)
    for uri in sorted(documents):
        content = documents[uri]
        parts = uri.replace("\\", "/").split("/")
        folder = "/".join(parts[:-1])
        if not isinstance(content, dict) or folder not in ecu_dirs or "ports" not in content:
            continue
        if parts[-1] == "ports.flync.yaml":
            new_uri = _ports_uri(folder, "ethernet")
            if new_uri in documents:
                continue
            content["ethernet_ports"] = content.pop("ports")
            documents[new_uri] = documents.pop(uri)
        elif "ethernet_ports" not in content and ("controllers" in content or "ecu_metadata" in content):
            content["ethernet_ports"] = content.pop("ports")


def _move_port_files_into_ports_folder(documents: Documents) -> None:
    """
    The port files of an ECU sit in its ``ports/`` folder.

    ``<ecu>/<kind>_ports.flync.yaml``, as written by an earlier 0.16 development release, moves to ``<ecu>/ports/<kind>_ports.flync.yaml``
    for the Ethernet, CAN and LIN ports alike. A file whose new place is taken already is left where it is.
    """
    for ecu_dir in sorted(_ecu_dirs(documents)):
        for kind in _PORT_KINDS:
            old_uri, new_uri = _in_dir(ecu_dir, f"{kind}_ports.flync.yaml"), _ports_uri(ecu_dir, kind)
            if old_uri in documents and new_uri not in documents:
                documents[new_uri] = documents.pop(old_uri)


def _bus_interfaces(documents: Documents, folder: str) -> Iterator[tuple[str, Node]]:
    """
    Yield ``(uri, interface)`` for every interface of the ``folder`` kind (``can_interfaces`` or ``lin_interfaces``).

    An interface is normally its own document under such a folder; one written inline in the list of its controller is found as well.
    """
    for uri, content in documents.items():
        folders = uri.replace("\\", "/").split("/")[:-1]
        if isinstance(content, dict) and folder in folders:
            yield uri, content
        for node in _walk(content):
            for interface in _dicts(node.get(folder)):
                yield uri, interface


def _ecu_dir(uri: str) -> str | None:
    """
    The workspace-relative folder of the ECU owning the document at ``uri``, or ``None`` when it is not below a controller.

    A workspace that holds a single ECU has it at its root, so the folder is then the empty string.
    """
    parts = uri.replace("\\", "/").split("/")
    return "/".join(parts[: parts.index("controllers")]) if "controllers" in parts[:-1] else None


def _in_dir(folder: str, name: str) -> str:
    """The URI of ``name`` inside ``folder``, where the empty folder is the workspace root."""
    return f"{folder}/{name}" if folder else name


def _controller_name(uri: str) -> str | None:
    """The name of the controller whose folder holds the document at ``uri``, or ``None`` when it is not below one."""
    parts = uri.replace("\\", "/").split("/")
    return parts[parts.index("controllers") + 1] if "controllers" in parts[:-2] else None


def _interface_name(uri: str, interface: Node) -> str:
    """The name of an interface: its own ``name`` when written inline, otherwise implied from the file name."""
    name = interface.get("name")
    return name if isinstance(name, str) and name else uri.replace("\\", "/").rsplit("/", 1)[-1].split(".")[0]


def _find_bus(documents: Documents, name: object, lin: bool) -> Node | None:
    """The CAN or LIN bus called ``name``, or ``None`` when no document declares one."""
    if not isinstance(name, str):
        return None
    for content in documents.values():
        for node in _walk(content):
            if node.get("name") == name and "baud_rate" in node and ("lin_protocol_version" in node) == lin:
                return node
    return None


def _can_port_for(bus: Node | None) -> Node:
    """A CAN port whose transceiver carries the rate of ``bus``: CAN FD when the bus enables it, classic CAN otherwise."""
    bus = bus or {}
    kind, rate = can_transceiver_for_bus(bus.get("baud_rate"), bus.get("fd_enabled"), bus.get("fd_baud_rate"))
    return {"transceiver": {"type": kind, "max_baud_rate": rate}}


def _lin_port_for(bus: Node | None) -> Node:
    """A LIN port whose transceiver carries the rate of ``bus``."""
    return {"transceiver": {"max_baud_rate": lin_max_baud_rate_for_bus((bus or {}).get("baud_rate"))}}


def _document_list(documents: Documents, uri: str, key: str) -> list[Any] | None:
    """The ``key`` list of the document at ``uri``, created when the document is absent; ``None`` when it cannot hold one."""
    content = documents.setdefault(uri, {key: []})
    if not isinstance(content, dict):
        return None
    items = content.setdefault(key, [])
    return items if isinstance(items, list) else None


def _is_connected(connections: list[Any], port_names: set[Any], interface: str, controller: str | None) -> bool:
    """Whether a connection already joins the interface to one of the ports called ``port_names``."""
    return any(
        conn.get("type") == _CONNECTION_TYPE
        and conn.get("ecu_port") in port_names
        and conn.get("controller_interface") == interface
        and conn.get("controller") in (None, controller)
        for conn in _dicts(connections)
    )


def _migrate_bus_interfaces_to_ports(documents: Documents) -> None:
    """
    Every CAN and LIN interface runs on a port that the ECU's internal topology connects to it.

    0.15 had no ports, so an interface that no ``ecu_port_to_controller_interface`` connection joins to a port gets a port of
    its own in the ``ports/can_ports.flync.yaml`` or ``ports/lin_ports.flync.yaml`` of its ECU, named ``<ecu>_can_p<n>`` or ``<ecu>_lin_p<n>``, and a
    connection to it in the ECU's ``topology.flync.yaml`` (created when absent, extended when the ECU has Ethernet connections already). The
    transceiver is derived from the bus the interface is on: CAN FD when the bus enables it, and the lowest rate that covers the bus. That is
    a guess about hardware 0.15 never described, so each port is logged for review. An interface outside any ECU folder is left unchanged.
    """
    for kind in ("can", "lin"):
        counters: dict[str, int] = {}
        for uri, interface in sorted(_bus_interfaces(documents, f"{kind}_interfaces"), key=lambda item: item[0]):
            _migrate_interface_to_port(documents, kind, uri, interface, counters)


def _migrate_interface_to_port(documents: Documents, kind: str, uri: str, interface: Node, counters: dict[str, int]) -> None:
    """Give the interface at ``uri`` a port in its ECU, and connect the two in the ECU's topology."""
    ecu_dir = _ecu_dir(uri)
    ports = _document_list(documents, _ports_uri(ecu_dir, kind), f"{kind}_ports") if ecu_dir is not None else None
    connections = _document_list(documents, _in_dir(ecu_dir, "topology.flync.yaml"), "connections") if ecu_dir is not None else None
    if ecu_dir is None or ports is None or connections is None:
        logger.warning("%s: %s_interfaces: no ECU port or topology file to add to; the interface is left without a port.", uri, kind)
        return
    iface_name = _interface_name(uri, interface)
    controller = _controller_name(uri)
    if _is_connected(connections, {port.get("name") for port in _dicts(ports)}, iface_name, controller):
        return
    name = _next_bus_port_name(counters, ecu_dir, kind, ports)
    bus = _find_bus(documents, interface.get("bus_ref"), lin=kind == "lin")
    port = {"name": name, **(_can_port_for(bus) if kind == "can" else _lin_port_for(bus))}
    ports.append(port)
    connection = {"type": _CONNECTION_TYPE, "id": f"{name}_to_{iface_name}", "ecu_port": name, "controller_interface": iface_name}
    if controller is not None:
        connection["controller"] = controller
    connections.append(connection)
    logger.warning(
        "%s: added %s port %r (%s bit/s) and connected it to the interface %r; 0.16 needs a port per interface and 0.15 recorded none. "
        "Review the transceiver.",
        ecu_dir,
        kind.upper(),
        name,
        port["transceiver"]["max_baud_rate"],
        iface_name,
    )


def _next_bus_port_name(counters: dict[str, int], ecu_dir: str, kind: str, ports: list[Any]) -> str:
    """The next free ``<ecu>_<kind>_p<n>`` name, advancing the per-ECU counter."""
    ecu_name = ecu_dir.rsplit("/", 1)[-1] or "ecu"
    taken = {port.get("name") for port in _dicts(ports)}
    number = counters.get(ecu_dir, len(ports))
    while f"{ecu_name}_{kind}_p{number + 1}" in taken:
        number += 1
    counters[ecu_dir] = number + 1
    return f"{ecu_name}_{kind}_p{number + 1}"


def _migrate_bus_wiring_to_system_topology(documents: Documents) -> None:
    """
    The system topology wires every CAN and LIN port to its bus.

    0.15 knew which bus an ECU was on only from the ``bus_ref`` of its interface. For a system workspace without a
    ``topology/can_topology.flync.yaml`` (or ``lin_topology``), that file is written with one ``can_bus`` (``lin_bus``) connection per bus,
    listing the port that each interface on the bus runs on in its ECU's internal topology. Interfaces are taken in document order, so the
    result is stable. An interface without a ``bus_ref`` or without a port is left out; the load then reports its port as not wired.
    A workspace that holds one ECU at its root has no system topology and is left alone.
    """
    if _SYSTEM_DOCUMENT not in documents:
        return
    for kind in ("can", "lin"):
        target = f"topology/{kind}_topology.flync.yaml"
        if target in documents:
            continue
        ports_by_bus: dict[str, list[str]] = {}
        for uri, interface in sorted(_bus_interfaces(documents, f"{kind}_interfaces"), key=lambda item: item[0]):
            bus = interface.get("bus_ref")
            port = _port_of_interface(documents, kind, uri, interface)
            if isinstance(bus, str) and port is not None and port not in ports_by_bus.setdefault(bus, []):
                ports_by_bus[bus].append(port)
        connections = [
            {"type": f"{kind}_bus", "id": bus, "nodes": [{"ecu_port": port} for port in ports]}
            for bus, ports in sorted(ports_by_bus.items())
            if ports
        ]
        if connections:
            documents[target] = {"connections": connections}


def _drop_interface_bus_refs(documents: Documents) -> None:
    """
    A CAN or LIN interface no longer names its bus: the system topology wires its port, and validation fills ``bus_ref`` in from it.

    Runs after :func:`_migrate_bus_wiring_to_system_topology`, which reads ``bus_ref`` to write the wiring. The ``bus_ref`` of a
    forwarder egress or an app's signal reference is a different field and stays.
    """
    system = _SYSTEM_DOCUMENT in documents
    for kind in ("can", "lin"):
        for uri, interface in _bus_interfaces(documents, f"{kind}_interfaces"):
            bus = interface.pop("bus_ref", None)
            if bus is not None and not system:
                logger.warning(
                    "%s: removed bus_ref %r; a workspace holding one ECU has no system topology, so the bus is named when the ECU is wired "
                    "into a system.",
                    uri,
                    bus,
                )


def _port_of_interface(documents: Documents, kind: str, uri: str, interface: Node) -> str | None:
    """The name of the ``kind`` port that the internal topology of its ECU connects the interface at ``uri`` to, or ``None``."""
    ecu_dir = _ecu_dir(uri)
    ports_doc = documents.get(_ports_uri(ecu_dir, kind)) if ecu_dir is not None else None
    topology_doc = documents.get(_in_dir(ecu_dir, "topology.flync.yaml")) if ecu_dir is not None else None
    if not isinstance(ports_doc, dict) or not isinstance(topology_doc, dict):
        return None
    port_names = {port.get("name") for port in _dicts(ports_doc.get(f"{kind}_ports"))}
    iface_name, controller = _interface_name(uri, interface), _controller_name(uri)
    for conn in _dicts(topology_doc.get("connections")):
        port = conn.get("ecu_port")
        if (
            conn.get("type") == _CONNECTION_TYPE
            and isinstance(port, str)
            and port in port_names
            and conn.get("controller_interface") == iface_name
            and conn.get("controller") in (None, controller)
        ):
            return port
    return None


@migration
class Migration016(FLYNCMigration):
    """Brings a 0.15 workspace to the 0.16 schema, one step per breaking change."""

    unique_id = "v0_15_to_0_16"
    target_version = "0.16.0"
    description = (
        "J1939 frame references address their frame by name instead of PGN; LIN frame references drop bus_ref; the ECU ports are called "
        "ethernet_ports and sit in a ports/ folder; CAN and LIN interfaces connect to a port; the system topology wires CAN and LIN ports "
        "to their bus, and the interfaces drop bus_ref."
    )

    def apply(self, documents: Documents) -> None:
        _migrate_j1939_frame_refs_to_names(documents)
        _drop_lin_frame_ref_bus(documents)
        _migrate_ecu_ports_to_ethernet_ports(documents)
        _move_port_files_into_ports_folder(documents)
        _migrate_bus_interfaces_to_ports(documents)
        _migrate_bus_wiring_to_system_topology(documents)
        _drop_interface_bus_refs(documents)
