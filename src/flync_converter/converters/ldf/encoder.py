"""Encode a FLYNC model into LIN description files (FLYNC to LDF direction).

One LDF file is written per :class:`~flync.model.flync_4_bus.lin_bus.LINBus`. The LIN nodes are the ECUs
whose controllers carry a LIN interface on that bus.  A frame is send by the interface, master or
slave, that lists it in ``sender_frames``; its receivers are the interfaces that list it in
``receiver_frames``.  The master issues the headers of the frames in the bus schedule tables.
"""

import logging
from dataclasses import dataclass, field
from pathlib import Path
from typing import Dict, Iterator, List, Optional, Tuple

from flync.model import FLYNCModel
from flync.model.flync_4_bus.lin_bus import LINBus
from flync.model.flync_4_ecu.lin_interface import LINMasterInterface, LINSlaveInterface
from flync.model.flync_4_signal import StandardPDU
from flync.model.flync_4_signal.frame import LINFrame
from flync.model.flync_4_signal.pdu import PDUInstance
from flync.model.flync_4_signal.signal import Signal, SignalInstance
from flync.model.flync_4_signal.value_encoding import TextTable

from ...base.converter_report import INACTIVE_REPORT, ConverterReport

logger = logging.getLogger(__name__)

#: Largest scalar signal LDF can describe, in bits.
_MAX_SCALAR_BITS = 16
_INDENT = "  "


@dataclass
class _LdfSignal:
    """One signal as written in the ``Signals``, ``Frames``, and encoding sections."""

    signal: Signal
    offset: int
    publisher: str
    subscribers: List[str]

    @property
    def is_array(self) -> bool:
        """Return True when the signal is written as a byte array."""
        return self.signal.data_type.is_complex_datattype()


@dataclass
class _LdfFrame:
    """One unconditional frame and the signals placed in it."""

    frame: LINFrame
    publisher: str
    signals: List[_LdfSignal] = field(default_factory=list)


@dataclass
class _LinNodes:
    """The nodes attached to one LIN bus, keyed by ECU name."""

    master: Optional[Tuple[str, LINMasterInterface]] = None
    slaves: List[Tuple[str, LINSlaveInterface]] = field(default_factory=list)

    def interfaces(self):
        """Yield ``(ecu_name, interface)`` for the master and every slave."""
        if self.master is not None:
            yield self.master
        yield from self.slaves


def _number(value: float | int) -> str:
    """Render ``value`` without a trailing ``.0`` when it is a whole number."""
    if isinstance(value, float) and value.is_integer():
        return str(int(value))
    return str(value)


def _version(version: str) -> str:
    """Return the LDF spelling of a FLYNC LIN version (``2.2A`` is written ``2.2``)."""
    return version.rstrip("A")


def _bus_interfaces(flync_model: FLYNCModel, bus: LINBus) -> Iterator[Tuple[str, LINMasterInterface | LINSlaveInterface]]:
    """Yield ``(ecu_name, interface)`` for every LIN interface attached to ``bus``."""
    for ecu in flync_model.ecus or []:
        for controller in ecu.controllers or []:
            yield from ((ecu.name, iface) for iface in controller.lin_interfaces or [] if iface.bus_ref == bus.name)


def _collect_nodes(flync_model: FLYNCModel, bus: LINBus, report: ConverterReport) -> _LinNodes:
    """Return the master and slaves attached to ``bus``."""
    nodes = _LinNodes()
    for ecu_name, iface in _bus_interfaces(flync_model, bus):
        if isinstance(iface, LINSlaveInterface):
            nodes.slaves.append((ecu_name, iface))
        elif nodes.master is None:
            nodes.master = (ecu_name, iface)
        else:
            logger.warning("LIN bus '%s' has a second master '%s', skipped", bus.name, ecu_name)
            report.unsupported(f"lin_buses.{bus.name}.masters.{ecu_name}", reason="a LIN bus has exactly one master")
    return nodes


def _frame_participants(nodes: _LinNodes) -> Tuple[Dict[int, List[str]], Dict[int, List[str]]]:
    """Return ``(publishers, subscribers)``: node names per LIN id, from ``sender_frames`` and ``receiver_frames``."""
    publishers: Dict[int, List[str]] = {}
    subscribers: Dict[int, List[str]] = {}
    for ecu_name, iface in nodes.interfaces():
        for ref in iface.sender_frames:
            publishers.setdefault(ref.frame_ref, []).append(ecu_name)
        for ref in iface.receiver_frames:
            subscribers.setdefault(ref.frame_ref, []).append(ecu_name)
    return publishers, subscribers


def _signal_fits(signal: Signal, instance: SignalInstance, item: str, report: ConverterReport) -> bool:
    """Return True when ``signal`` can be written to LDF, recording why it cannot otherwise."""
    reason = None
    if instance.endianness == "BE":
        reason = "LIN signals are little-endian"
    elif signal.data_type.is_float():
        reason = "LDF has no floating point signals"
    elif not signal.data_type.is_complex_datattype() and signal.bit_length > _MAX_SCALAR_BITS:
        reason = f"LDF scalar signals are at most {_MAX_SCALAR_BITS} bits"
    if reason is not None:
        logger.warning("Signal '%s' not supported: %s, skipped", signal.name, reason)
        report.unsupported(item, reason=reason)
        return False
    if signal.data_type.is_signed_integer():
        report.skipped(f"{item}.data_type", reason="LDF signals are unsigned; written as an unsigned raw value")
    return True


def _placed_pdu(frame_item: str, frame: LINFrame, pdu_inst: PDUInstance, pdus: dict, report: ConverterReport) -> Optional[Tuple[StandardPDU, int]]:
    """Return the standard PDU ``pdu_inst`` places in ``frame`` with its bit position, or None when LDF cannot carry it."""
    placed: Optional[Tuple[StandardPDU, int]] = None
    pdu = pdus.get(pdu_inst.pdu_ref)
    if pdu is None:
        logger.warning("PDU '%s' packed in frame '%s' not found, skipped", pdu_inst.pdu_ref, frame.name)
        report.skipped(f"{frame_item}.{pdu_inst.pdu_ref}", reason="referenced PDU not found")
    elif not isinstance(pdu, StandardPDU):
        logger.warning("PDU '%s' of type %s not supported, skipped", pdu.name, type(pdu).__name__)
        report.unsupported(f"pdus.{pdu.name}", reason="LDF frames carry plain signals only")
    else:
        for group in pdu.signal_groups:
            report.unsupported(f"pdus.{pdu.name}.signal_groups.{group.signal_group.name}", reason="signal groups are not supported in LDF output")
        if pdu_inst.bit_position is None:
            logger.warning("PDU '%s' has no bit position in frame '%s', skipped", pdu.name, frame.name)
            report.unsupported(f"{frame_item}.{pdu.name}", reason="the PDU has no bit position in the frame")
        else:
            placed = (pdu, pdu_inst.bit_position)
    return placed


def _signal_position(pdu: StandardPDU, instance: SignalInstance, written_names: set, report: ConverterReport) -> Optional[int]:
    """Return the bit position of ``instance`` in ``pdu``, or None when the signal cannot be written to the LDF."""
    signal = instance.signal
    item = f"pdus.{pdu.name}.signals.{signal.name}"
    reason = None
    if instance.bit_position is None:
        reason = "the signal has no bit position in the PDU"
    elif signal.name in written_names:
        reason = "an LDF signal belongs to exactly one frame"
    if reason is not None:
        logger.warning("Signal '%s' of PDU '%s' skipped: %s", signal.name, pdu.name, reason)
        report.unsupported(item, reason=reason)
    elif _signal_fits(signal, instance, item, report):
        return instance.bit_position
    return None


def _frame_signals(
    bus: LINBus,
    frame: LINFrame,
    pdus: dict,
    publisher: str,
    subscribers: List[str],
    written_names: set,
    report: ConverterReport,
) -> List[_LdfSignal]:
    """Flatten the standard PDUs packed in ``frame`` into LDF signals."""
    frame_item = f"lin_buses.{bus.name}.frames.{frame.name}"
    signals: List[_LdfSignal] = []
    for pdu_inst in frame.packed_pdus:
        placed = _placed_pdu(frame_item, frame, pdu_inst, pdus, report)
        if placed is None:
            continue
        pdu, pdu_position = placed
        for instance in pdu.signals:
            position = _signal_position(pdu, instance, written_names, report)
            if position is None:
                continue
            written_names.add(instance.signal.name)
            signals.append(_LdfSignal(signal=instance.signal, offset=pdu_position + position, publisher=publisher, subscribers=subscribers))
    return signals


def _collect_frames(bus: LINBus, pdus: dict, nodes: _LinNodes, report: ConverterReport) -> List[_LdfFrame]:
    """Return the frames of ``bus`` that have a publisher and at least one signal, with their signals."""
    publishers, subscribers = _frame_participants(nodes)
    default_checksum = "classic" if bus.lin_protocol_version == "1.3" else "enhanced"
    written_names: set = set()
    frames: List[_LdfFrame] = []
    for frame in bus.frames:
        item = f"lin_buses.{bus.name}.frames.{frame.name}"
        frame_publishers = publishers.get(frame.lin_id, [])
        if not frame_publishers:
            logger.warning("Frame '%s' on bus '%s' has no publisher, skipped", frame.name, bus.name)
            report.skipped(item, reason="no LIN interface lists the frame in sender_frames")
            continue
        if len(frame_publishers) > 1:
            report.unsupported(f"{item}.publishers", reason=f"an unconditional frame has one publisher; written with '{frame_publishers[0]}'")
        if frame.checksum_type != default_checksum:
            report.unsupported(f"{item}.checksum_type", reason=f"LDF derives the checksum from the protocol version ({default_checksum})")
        publisher = frame_publishers[0]
        frame_subscribers = [name for name in subscribers.get(frame.lin_id, []) if name != publisher]
        signals = _frame_signals(bus, frame, pdus, publisher, frame_subscribers, written_names, report)
        if not signals:
            logger.warning("Frame '%s' on bus '%s' carries no signal, skipped", frame.name, bus.name)
            report.skipped(item, reason="the frame carries no signal LDF can hold")
            continue
        frames.append(_LdfFrame(frame=frame, publisher=publisher, signals=signals))
    return frames


def _initial_value(ldf_signal: _LdfSignal) -> str:
    """Return the LDF initial value: an unsigned raw integer, or a byte list for byte arrays."""
    value = ldf_signal.signal.initial_value
    if not ldf_signal.is_array:
        raw_mask = (1 << ldf_signal.signal.bit_length) - 1
        return str(int(value) & raw_mask) if isinstance(value, (int, float)) else "0"
    size = ldf_signal.signal.bit_length // 8
    raw = b""
    if isinstance(value, str):
        raw = value.encode()
    elif isinstance(value, bytes):
        raw = value
    raw = raw[:size].ljust(size, b"\x00")
    return "{" + ", ".join(str(byte) for byte in raw) + "}"


def _raw_bounds(signal: Signal) -> Tuple[int, int]:
    """Return the raw range of ``signal``, narrowed by its physical limits when it has any."""
    raw_max = (1 << signal.bit_length) - 1
    low, high = 0, raw_max
    if signal.factor:
        if signal.lower_limit is not None:
            low = round((signal.lower_limit - signal.offset) / signal.factor)
        if signal.upper_limit is not None:
            high = round((signal.upper_limit - signal.offset) / signal.factor)
    low, high = sorted((low, high))
    return max(low, 0), min(high, raw_max)


def _encoding_lines(ldf_signal: _LdfSignal, report: ConverterReport) -> List[str]:
    """Return the ``Signal_encoding_types`` body of a scalar signal, or ``[]`` when it needs none."""
    signal = ldf_signal.signal
    lines: List[str] = []
    encoding = signal.value_encoding
    if isinstance(encoding, TextTable):
        for entry in encoding.entries:
            for value in range(entry.from_value, entry.to_value + 1):
                lines.append(f'logical_value, {value}, "{entry.label}";')
    elif encoding is not None:
        report.unsupported(f"signals.{signal.name}.value_encoding", reason=f"{encoding.type} is not supported in LDF output")
    has_physical = signal.factor != 1 or signal.offset != 0 or signal.unit or signal.lower_limit is not None or signal.upper_limit is not None
    if has_physical:
        low, high = _raw_bounds(signal)
        unit = f', "{signal.unit}"' if signal.unit else ""
        lines.insert(0, f"physical_value, {low}, {high}, {_number(signal.factor)}, {_number(signal.offset)}{unit};")
    return lines


def _header_lines(bus: LINBus) -> List[str]:
    """Return the LDF header."""
    lines = [
        "LIN_description_file;",
        f'LIN_protocol_version = "{_version(bus.lin_protocol_version)}";',
        f'LIN_language_version = "{_version(bus.lin_language_version)}";',
        f"LIN_speed = {_number(bus.baud_rate / 1000)} kbps;",
    ]
    if bus.channel_name:
        lines.append(f'Channel_name = "{bus.channel_name}";')
    return lines


def _nodes_lines(bus: LINBus, nodes: _LinNodes) -> List[str]:
    """Return the ``Nodes`` section."""
    master_name, _ = nodes.master  # type: ignore[misc]
    lines = ["Nodes {", f"{_INDENT}Master: {master_name}, {_number(bus.time_base)} ms, {_number(bus.jitter)} ms;"]
    if nodes.slaves:
        lines.append(f"{_INDENT}Slaves: {', '.join(name for name, _ in nodes.slaves)};")
    lines.append("}")
    return lines


def _signals_lines(frames: List[_LdfFrame]) -> List[str]:
    """Return the ``Signals`` section."""
    lines = ["Signals {"]
    for ldf_frame in frames:
        for sig in ldf_frame.signals:
            participants = ", ".join([sig.publisher, *sig.subscribers])
            lines.append(f"{_INDENT}{sig.signal.name}: {sig.signal.bit_length}, {_initial_value(sig)}, {participants};")
    lines.append("}")
    return lines


def _frames_lines(frames: List[_LdfFrame]) -> List[str]:
    """Return the ``Frames`` section."""
    lines = ["Frames {"]
    for ldf_frame in frames:
        frame = ldf_frame.frame
        lines.append(f"{_INDENT}{frame.name}: 0x{frame.lin_id:02X}, {ldf_frame.publisher}, {frame.length} {{")
        lines.extend(f"{_INDENT * 2}{sig.signal.name}, {sig.offset};" for sig in ldf_frame.signals)
        lines.append(f"{_INDENT}}}")
    lines.append("}")
    return lines


def _product_id(slave: LINSlaveInterface, item: str, report: ConverterReport) -> str:
    """Return the LDF ``product_id`` value (``supplier, function[, variant]``).

    LDF 2.1 requires one per slave, so a missing or unparsable FLYNC ``product_id`` is written as
    ``0x0000, 0x0000`` and recorded in ``report``.
    """
    try:
        parts = [int(part.strip(), 0) for part in (slave.product_id or "").split(",")]
    except ValueError:
        parts = []
    if len(parts) not in (2, 3):
        reason = "no product_id" if slave.product_id is None else "product_id is not 'supplier_id, function_id[, variant]'"
        report.skipped(f"{item}.product_id", reason=f"{reason}; written as 0x0000, 0x0000")
        parts = [0, 0]
    return ", ".join(f"0x{part:04X}" if index < 2 else str(part) for index, part in enumerate(parts))


def _node_attribute_lines(bus: LINBus, nodes: _LinNodes, signal_names: set, report: ConverterReport) -> List[str]:
    """Return the ``Node_attributes`` section for LIN 2.x slaves, or ``[]`` when there is none."""
    lines: List[str] = []
    for ecu_name, slave in nodes.slaves:
        if slave.lin_protocol == "1.3":
            continue
        item = f"lin_buses.{bus.name}.slaves.{ecu_name}"
        lines.extend(
            [
                f"{_INDENT}{ecu_name} {{",
                f'{_INDENT * 2}LIN_protocol = "{_version(slave.lin_protocol)}";',
                f"{_INDENT * 2}configured_NAD = 0x{slave.configured_nad:02X};",
                f"{_INDENT * 2}initial_NAD = 0x{slave.initial_nad:02X};",
                f"{_INDENT * 2}product_id = {_product_id(slave, item, report)};",
            ]
        )
        if slave.response_error in signal_names:
            lines.append(f"{_INDENT * 2}response_error = {slave.response_error};")
        elif slave.response_error is not None:
            report.skipped(f"{item}.response_error", reason=f"signal '{slave.response_error}' is not written to the LDF")
        lines.append(f"{_INDENT}}}")
    return ["Node_attributes {", *lines, "}"] if lines else []


def _schedule_lines(bus: LINBus, frame_names: set, report: ConverterReport) -> List[str]:
    """Return the ``Schedule_tables`` section, or ``[]`` when the bus has no schedule."""
    lines: List[str] = []
    for table in bus.schedule_tables:
        entries = []
        for entry in table.entries:
            if entry.frame_name in frame_names:
                entries.append(f"{_INDENT * 2}{entry.frame_name} delay {_number(entry.period)} ms;")
            else:
                report.skipped(f"lin_buses.{bus.name}.schedule_tables.{table.name}.{entry.frame_name}", reason="frame is not written to the LDF")
        if entries:
            lines.extend([f"{_INDENT}{table.name} {{", *entries, f"{_INDENT}}}"])
    return ["Schedule_tables {", *lines, "}"] if lines else []


def _encoding_sections(frames: List[_LdfFrame], report: ConverterReport) -> List[str]:
    """Return the ``Signal_encoding_types`` and ``Signal_representation`` sections."""
    types: List[str] = []
    representations: List[str] = []
    for ldf_frame in frames:
        for sig in ldf_frame.signals:
            if sig.is_array:
                continue
            body = _encoding_lines(sig, report)
            if not body:
                continue
            name = f"{sig.signal.name}_Encoding"
            types.extend([f"{_INDENT}{name} {{", *(f"{_INDENT * 2}{line}" for line in body), f"{_INDENT}}}"])
            representations.append(f"{_INDENT}{name}: {sig.signal.name};")
    if not types:
        return []
    return ["Signal_encoding_types {", *types, "}", "", "Signal_representation {", *representations, "}"]


def render_ldf(flync_model: FLYNCModel, bus: LINBus, pdus: dict, report: ConverterReport = INACTIVE_REPORT) -> Optional[str]:
    """Return the LDF text of ``bus``, or None when the bus has no master to describe it from."""
    nodes = _collect_nodes(flync_model, bus, report)
    if nodes.master is None:
        logger.warning("LIN bus '%s' has no master interface, no LDF written", bus.name)
        report.skipped(f"lin_buses.{bus.name}", reason="an LDF needs the master node; no LINMasterInterface is attached to the bus")
        return None
    master_name, master = nodes.master
    if master.p2_min or master.st_min:
        report.skipped(
            f"lin_buses.{bus.name}.master.{master_name}", reason="LDF declares P2_min and ST_min per slave; the master's values are not written"
        )
    frames = _collect_frames(bus, pdus, nodes, report)
    signal_names = {sig.signal.name for ldf_frame in frames for sig in ldf_frame.signals}
    sections = [
        _header_lines(bus),
        _nodes_lines(bus, nodes),
        _signals_lines(frames) if signal_names else [],
        _frames_lines(frames) if frames else [],
        _node_attribute_lines(bus, nodes, signal_names, report),
        _schedule_lines(bus, {ldf_frame.frame.name for ldf_frame in frames}, report),
        _encoding_sections(frames, report),
    ]
    return "\n\n".join("\n".join(section) for section in sections if section) + "\n"


def _is_ldf_file(path: Path) -> bool:
    """Return True when ``path`` names an ``.ldf`` file rather than a folder."""
    return path.suffix.casefold() == ".ldf"


def _output_file(configured_path: Path, bus_name: str, bus_count: int) -> Path:
    """Return the file the LDF of ``bus_name`` is written to (see :func:`write_ldf_files`)."""
    if not _is_ldf_file(configured_path):
        return configured_path / f"{bus_name}.ldf"
    if bus_count == 1:
        return configured_path
    return configured_path.parent / f"{configured_path.stem}_{bus_name}.ldf"


def write_ldf_files(flync_model: FLYNCModel, destination_path: str, report: ConverterReport = INACTIVE_REPORT) -> List[Path]:
    """Write one LDF file per LIN bus to an exact file path or to a destination folder.

    If an exact ``.ldf`` path is provided and the model contains one LIN bus, that exact file name is used.
    For multiple LIN buses, files are named ``<selected_stem>_<bus_name>.ldf`` next to the selected file.
    A folder receives ``<bus_name>.ldf`` files.

    Model content that LDF cannot hold and references that cannot be resolved are logged and recorded in
    ``report``, as are the files written (``output_files``).

    Args:
        flync_model: The model to write.
        destination_path: A ``.ldf`` file path or a destination folder.
        report: The converter's report.

    Returns:
        The LDF files written, one per LIN bus that has a master.
    """
    if flync_model.communication is None or flync_model.communication.channels is None:
        logger.warning("Model has no communication channels, no LDF file written")
        report.skipped("communication", reason="model has no communication channels")
        return []

    channels = flync_model.communication.channels
    for can_bus in channels.can_buses or []:
        logger.warning("CAN bus '%s' not supported, skipped", can_bus.name)
        report.unsupported(f"can_buses.{can_bus.name}", reason="LDF describes LIN buses only")
    for container in channels.ethernet_pdu_containers or []:
        logger.warning("Ethernet PDU container '%s' not supported, skipped", container.name)
        report.unsupported(f"ethernet_pdu_containers.{container.name}", reason="LDF describes LIN buses only")
    pdus = {pdu.name: pdu for pdu in channels.pdus or []}
    lin_buses = list(channels.lin_buses or [])
    configured_path = Path(destination_path)
    output_directory = configured_path.parent if _is_ldf_file(configured_path) else configured_path
    output_directory.mkdir(parents=True, exist_ok=True)

    written: List[Path] = []
    for bus in lin_buses:
        content = render_ldf(flync_model, bus, pdus, report)
        if content is None:
            continue
        output_file = _output_file(configured_path, bus.name, len(lin_buses))
        output_file.write_text(content, encoding="utf-8")
        logger.info("Wrote LIN bus '%s' to %s: %d frame(s)", bus.name, output_file, len(bus.frames))
        written.append(output_file)

    if not lin_buses:
        logger.warning("Model has no LIN bus, no LDF file written")
    report.add("output_files", written)
    return written
