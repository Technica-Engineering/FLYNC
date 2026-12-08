"""
Migration of a FLYNC 0.14 workspace to the 0.15 schema.

The registry allows one migration per release, so every breaking 0.15 change is a step of
:class:`Migration015`. Each step is idempotent on its own and resolves references with the lookup
rules 0.14 itself used, so a reference that loaded on 0.14 keeps pointing at the same frame.
See ``docs/source/model_change_history/v0_14_0_15.rst``.
"""

from __future__ import annotations

import logging
from typing import Any, Callable, Iterator, TypeGuard

from flync.core.version_migrators._base import Documents, FLYNCMigration, migration

logger = logging.getLogger(__name__)

_STANDARD = "standard_11bit"
_EXTENDED = "extended_29bit"
_MAX_STANDARD_ID = 0x7FF

#: A mapping of a parsed YAML document.
Node = dict[str, Any]


def _walk(node: Any) -> Iterator[Node]:
    """Yield every mapping nested anywhere in ``node``, ``node`` itself included."""
    if isinstance(node, dict):
        yield node
        for value in node.values():
            yield from _walk(value)
    elif isinstance(node, list):
        for item in node:
            yield from _walk(item)


def _dicts(value: Any) -> list[Node]:
    """The mapping items of ``value`` when it is a list, else nothing."""
    return [item for item in value if isinstance(item, dict)] if isinstance(value, list) else []


def _is_can_id(value: Any) -> TypeGuard[int]:
    """True when ``value`` is a CAN identifier: an ``int``, but not a ``bool`` (a subclass ``int``)."""
    return isinstance(value, int) and not isinstance(value, bool)


def _can_interfaces(documents: Documents) -> Iterator[tuple[str, Node]]:
    """
    Yield ``(uri, interface)`` for every CAN interface in the workspace.

    An interface is normally its own document under a ``can_interfaces`` folder; one written inline
    in a ``can_interfaces`` list of its controller is found as well.
    """
    for uri, content in documents.items():
        folders = uri.replace("\\", "/").split("/")[:-1]
        if isinstance(content, dict) and "can_interfaces" in folders:
            yield uri, content
        for node in _walk(content):
            for interface in _dicts(node.get("can_interfaces")):
                yield uri, interface


def _can_frames_by_bus(documents: Documents) -> dict[str, list[Node]]:
    """Return ``{bus name: [CAN / CAN FD frame, ...]}`` for every bus declaring frames with a ``can_id``."""
    buses: dict[str, list[Node]] = {}
    for content in documents.values():
        for node in _walk(content):
            frames = [frame for frame in _dicts(node.get("frames")) if _is_can_id(frame.get("can_id"))]
            if frames and isinstance(node.get("name"), str):
                buses.setdefault(node["name"], []).extend(frames)
    return buses


def _id_format_of(frames: list[Node], can_id: int) -> str | None:
    """``id_format`` of the frame with ``can_id``; the last one wins on a duplicate id, as in 0.14."""
    found = None
    for frame in frames:
        if frame.get("can_id") == can_id and frame.get("id_format") in (_STANDARD, _EXTENDED):
            found = frame["id_format"]
    return found


def _resolve_id_format(frames_by_bus: dict[str, list[Node]], bus: Any, can_id: int, where: str) -> str:
    """
    ``id_format`` of the frame ``can_id`` on ``bus``.

    A reference to a frame the bus does not declare was already dangling on 0.14 and still is. Its
    format is inferred from the id's range so the load reports only the dangling reference.
    """
    found = _id_format_of(frames_by_bus.get(bus, []), can_id) if isinstance(bus, str) else None
    if found is None:
        found = _STANDARD if 0 <= can_id <= _MAX_STANDARD_ID else _EXTENDED
        logger.warning("%s: no frame with CAN id %#x on bus %r; inferred id_format %r from the id's range.", where, can_id, bus, found)
    return found


def _migrate_can_frame_refs(documents: Documents) -> None:
    """
    ``CANFrameRef`` drops ``bus_ref`` and gains the required ``id_format``.

    The bus is now the ``bus_ref`` of the owning interface. ``id_format`` is taken from the referenced
    frame, which 0.14 looked up on the reference's own ``bus_ref``.
    """
    frames_by_bus = _can_frames_by_bus(documents)
    for uri, interface in _can_interfaces(documents):
        for field in ("sender_frames", "receiver_frames"):
            for ref in _dicts(interface.get(field)):
                bus = ref.pop("bus_ref", interface.get("bus_ref"))
                if "id_format" not in ref and _is_can_id(ref.get("frame_ref")):
                    ref["id_format"] = _resolve_id_format(frames_by_bus, bus, ref["frame_ref"], f"{uri}: {field}")


def _migrate_j1939_frame_refs(documents: Documents) -> None:
    """``J1939FrameRef`` drops ``bus_ref``; the bus is now the ``bus_ref`` of the owning interface."""
    for _, interface in _can_interfaces(documents):
        for field in ("j1939_sender_frames", "j1939_receiver_frames"):
            for ref in _dicts(interface.get(field)):
                ref.pop("bus_ref", None)


def _set_after(mapping: Node, anchor: str, key: str, value: Any) -> None:
    """Set ``mapping[key]`` and move it right after ``anchor``, keeping the document's key order readable."""
    mapping[key] = value
    items = list(mapping.items())
    items.insert([k for k, _ in items].index(anchor) + 1, items.pop())
    mapping.clear()
    mapping.update(items)


def _migrate_forwarder_frame_ref(forwarder: Node, uri: str, bus: Any, frames_by_name: dict[str, Node], frames_by_bus: dict[Any, list[Node]]) -> None:
    """Rewrite one forwarder's ``frame_ref`` to CAN ID plus ``id_format``."""
    frame_ref = forwarder.get("frame_ref")
    if isinstance(frame_ref, str):
        frame = frames_by_name.get(frame_ref)
        if frame is None:
            logger.warning("%s: forwarder_frames: frame_ref %r names no CAN frame; left unchanged.", uri, frame_ref)
            return
        forwarder["frame_ref"] = frame["can_id"]
        if frame.get("id_format") in (_STANDARD, _EXTENDED):
            _set_after(forwarder, "frame_ref", "id_format", frame["id_format"])
    elif "id_format" not in forwarder and _is_can_id(frame_ref):
        id_format = _resolve_id_format(frames_by_bus, bus, frame_ref, f"{uri}: forwarder_frames")
        _set_after(forwarder, "frame_ref", "id_format", id_format)


def _migrate_can_frame_forwarders(documents: Documents) -> None:
    """
    ``CANFrameForwarder.frame_ref`` names the ingress frame by CAN ID plus ``id_format`` instead of by frame name.

    0.14 resolved the name across the frames of every CAN bus, the last one winning.
    """
    frames_by_bus = _can_frames_by_bus(documents)
    frames_by_name = {frame["name"]: frame for frames in frames_by_bus.values() for frame in frames if isinstance(frame.get("name"), str)}
    for uri, interface in _can_interfaces(documents):
        for forwarder in _dicts(interface.get("forwarder_frames")):
            _migrate_forwarder_frame_ref(forwarder, uri, interface.get("bus_ref"), frames_by_name, frames_by_bus)


def _migrate_can_frame_egresses(documents: Documents) -> None:
    """
    ``CANFrameEgress`` gains the required ``id_format``.

    Egresses sit in CAN frame forwarders and in socket PDU forwarders, so every document is searched.
    0.14 resolved the target frame by ``(bus_ref, frame_ref)``, the last one winning.
    """
    frames_by_bus = _can_frames_by_bus(documents)
    for uri, content in documents.items():
        for egress in _walk(content):
            frame_ref = egress.get("frame_ref")
            if egress.get("egress_type") == "can_frame" and "id_format" not in egress and _is_can_id(frame_ref):
                id_format = _resolve_id_format(frames_by_bus, egress.get("bus_ref"), frame_ref, f"{uri}: can_frame egress")
                _set_after(egress, "frame_ref", "id_format", id_format)


_ENUM_ENTRY_KEYS = frozenset({"value", "name", "description"})
_BITFIELD_ENTRY_KEYS = frozenset({"name", "bitposition", "description", "values"})
_BITFIELD_VALUE_KEYS = frozenset({"value", "name", "description"})


def _drop_unknown_keys(items: Any, allowed: frozenset[str], where: str) -> None:
    """Remove keys that *allowed* does not list from every dict in *items*, warning about each removal."""
    for item in _dicts(items):
        unknown = [key for key in item if key not in allowed]
        for key in unknown:
            del item[key]
        if unknown:
            logger.warning("%s: removed %s, which 0.14 ignored and 0.15 rejects.", where, ", ".join(map(repr, unknown)))


def _migrate_datatype_entries(documents: Documents) -> None:
    """
    Enum entries and bitfield fields / values lose the keys their model does not declare.

    0.14 silently ignored such keys there; 0.15 rejects them like everywhere else in the model.
    """
    for uri, content in documents.items():
        for datatype in _walk(content):
            if datatype.get("type") == "enum":
                _drop_unknown_keys(datatype.get("entries"), _ENUM_ENTRY_KEYS, f"{uri}: enum entry")
            elif datatype.get("type") == "bitfield":
                _drop_unknown_keys(datatype.get("fields"), _BITFIELD_ENTRY_KEYS, f"{uri}: bitfield field")
                for field in _dicts(datatype.get("fields")):
                    _drop_unknown_keys(field.get("values"), _BITFIELD_VALUE_KEYS, f"{uri}: bitfield value")


_STEPS: tuple[Callable[[Documents], None], ...] = (
    _migrate_can_frame_refs,
    _migrate_j1939_frame_refs,
    _migrate_can_frame_forwarders,
    _migrate_can_frame_egresses,
    _migrate_datatype_entries,
)


@migration
class Migration015(FLYNCMigration):
    """Brings a 0.14 workspace to the 0.15 schema, one step per breaking change."""

    unique_id = "v0_14_to_0_15"
    target_version = "0.15.0"
    description = (
        "CAN frame references drop bus_ref and gain id_format; J1939 frame references drop bus_ref; "
        "CAN frame forwarders reference their frame by CAN id and id_format; CAN frame egresses gain id_format; "
        "enum entries and bitfield fields drop undeclared keys."
    )

    def apply(self, documents: Documents) -> None:
        for step in _STEPS:
            step(documents)
