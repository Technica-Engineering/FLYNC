"""
Cross-model checks of the power planes, the ECU power files and the wake-up links.
"""

from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, Union

from flync.core.utils.exceptions import Category, err_major, warn
from flync.core.validators.generic import validate_list_items_unique
from flync.model.flync_4_power.power import (
    CANWakeFilter,
    CANWakeInput,
    CANWakeOutput,
    ECUPower,
    EthernetWakeInput,
    EthernetWakeOutput,
    LINWakeInput,
    LINWakeOutput,
    PowerInput,
    PowerOutput,
    PowerPlane,
)

if TYPE_CHECKING:  # pragma: no cover
    from flync.model.flync_4_ecu.ecu import ECU
    from flync.model.flync_model import FLYNCModel

_MEDIUM_OF_MECHANISM = {"OPEN-TC10": "base_t1", "OPEN-TC14": "base_t1s"}

_PortWake = Union[EthernetWakeInput, EthernetWakeOutput, CANWakeInput, CANWakeOutput, LINWakeInput, LINWakeOutput]
_PORT_WAKES = (EthernetWakeInput, EthernetWakeOutput, CANWakeInput, CANWakeOutput, LINWakeInput, LINWakeOutput)
_ETHERNET_WAKES = (EthernetWakeInput, EthernetWakeOutput)
_CAN_WAKES = (CANWakeInput, CANWakeOutput)

_VISITING = 1
_DONE = 2


# --------------------------------------------------------------------------- per ECU


def _port_kind(wake: _PortWake) -> str:
    """Return the port kind a wake input or output refers to: ``Ethernet``, ``CAN`` or ``LIN``."""
    if isinstance(wake, _ETHERNET_WAKES):
        return "Ethernet"
    if isinstance(wake, _CAN_WAKES):
        return "CAN"
    return "LIN"


def _ports_by_kind(ecu: ECU) -> dict[str, dict[str, Any]]:
    """Return the ports of *ecu* keyed by kind and then by name."""
    return {
        "Ethernet": {port.name: port for port in ecu.ethernet_ports or []},
        "CAN": {port.name: port for port in ecu.can_ports or []},
        "LIN": {port.name: port for port in ecu.lin_ports or []},
    }


def _resolve_port(ecu_name: str, wake: _PortWake, ports: Mapping[str, Mapping[str, Any]]) -> Any:
    """Return the port *wake* names, or raise error 520 when the ECU has no port of that kind with that name."""
    kind = _port_kind(wake)
    port = ports[kind].get(wake.port)
    if port is None:
        raise err_major(
            "Wake '{wake}' of ECU '{ecu}' refers to '{port}', which is not a {kind} port of the ECU.",
            category=Category.REFERENCE,
            error_number="520",
            wake=wake.name,
            ecu=ecu_name,
            port=wake.port,
            kind=kind,
        )
    return port


def _check_ethernet_medium(ecu_name: str, wake: EthernetWakeInput | EthernetWakeOutput, port: Any) -> None:
    """Raise error 506 when the mechanism of an Ethernet wake does not fit the medium of its port."""
    medium = _MEDIUM_OF_MECHANISM.get(wake.mechanism)
    if medium is not None and port.mdi_config.mode != medium:
        raise err_major(
            "Wake '{wake}' of ECU '{ecu}' uses {mechanism}, which needs a {medium} port, but port '{port}' is {mode}.",
            category=Category.COMPATIBILITY,
            error_number="506",
            wake=wake.name,
            ecu=ecu_name,
            mechanism=wake.mechanism,
            medium=medium,
            port=wake.port,
            mode=port.mdi_config.mode,
        )


def _port_wakes(power: ECUPower) -> list[_PortWake]:
    """Return the wake inputs and outputs of *power* that name a port."""
    return [wake for wake in [*power.wake_inputs, *power.wake_outputs] if isinstance(wake, _PORT_WAKES)]


def validate_ecu_power(ecu: ECU) -> None:
    """
    Validate that every Ethernet, CAN and LIN wake input and output of *ecu* names a port of the ECU of its kind, and that
    the mechanism of an Ethernet wake fits the port's medium: ``OPEN-TC10`` needs a ``base_t1`` port, ``OPEN-TC14`` a ``base_t1s``
    port.
    """

    if ecu.power is None:
        return
    ports = _ports_by_kind(ecu)
    for wake in _port_wakes(ecu.power):
        port = _resolve_port(ecu.name, wake, ports)
        if isinstance(wake, _ETHERNET_WAKES):
            _check_ethernet_medium(ecu.name, wake, port)


# --------------------------------------------------------------------------- system


def validate_system_power(model: FLYNCModel) -> None:
    """Run every system-level power rule and derive the plane feeders."""

    planes = list(model.topology.power_planes or [])
    validate_list_items_unique([plane.name for plane in planes], "Power planes (name)")
    for plane in planes:
        plane._fed_by = None
    powered = {ecu.name: ecu.power for ecu in model.ecus if ecu.power is not None}
    if not powered:
        return

    planes_by_name = {plane.name: plane for plane in planes}
    _check_plane_references(powered, planes_by_name)
    _check_plane_hierarchy(powered, planes_by_name)
    _check_currents(powered)
    _check_activations(model, powered)
    _check_ethernet_partners(powered, _ethernet_links(model))
    _check_can_wake_frames(model)


# --------------------------------------------------------------------------- planes


def _check_plane_references(powered: Mapping[str, ECUPower], planes: Mapping[str, PowerPlane]) -> None:
    """Resolve the planes of every input and output, derive ``fed_by``, and check the nominal voltage of each input."""

    for ecu_name, power in powered.items():
        for power_input in power.power_inputs:
            _check_input_plane(ecu_name, power_input, planes)
        for output in power.power_outputs:
            _feed_plane(ecu_name, output, planes)
    for plane in planes.values():
        if plane.source is None and plane._fed_by is None:
            raise err_major(
                "Power plane '{plane}' has no source and no ECU power output supplies it.",
                category=Category.CONSISTENCY,
                error_number="511",
                plane=plane.name,
            )


def _check_input_plane(ecu_name: str, power_input: PowerInput, planes: Mapping[str, PowerPlane]) -> None:
    """Raise error for an unknown plane, or when the plane's nominal voltage is outside the input's range."""
    plane = planes.get(power_input.power_plane)
    if plane is None:
        raise err_major(
            "Power input '{ecu}.{name}' is connected to the unknown power plane '{plane}'.",
            category=Category.REFERENCE,
            error_number="508",
            ecu=ecu_name,
            name=power_input.name,
            plane=power_input.power_plane,
        )
    limits = power_input.operating_voltage_range
    if limits is not None and not limits[0] <= plane.nominal_voltage <= limits[1]:
        raise err_major(
            "Power input '{ecu}.{name}': the nominal voltage {voltage} V of plane '{plane}' is outside its operating range "
            "[{minimum}, {maximum}] V.",
            category=Category.COMPATIBILITY,
            error_number="513",
            ecu=ecu_name,
            name=power_input.name,
            voltage=plane.nominal_voltage,
            plane=plane.name,
            minimum=limits[0],
            maximum=limits[1],
        )


def _feed_plane(ecu_name: str, output: PowerOutput, planes: Mapping[str, PowerPlane]) -> None:
    """Make the ECU output the single feeder of the plane it supplies; raise unknown power plane or if multiple feeders are defined."""
    plane = planes.get(output.supplies)
    if plane is None:
        raise err_major(
            "Power output '{ecu}.{name}' supplies the unknown power plane '{plane}'.",
            category=Category.REFERENCE,
            error_number="509",
            ecu=ecu_name,
            name=output.name,
            plane=output.supplies,
        )
    feeder = f"{ecu_name}.{output.name}"
    if plane.source is not None or plane._fed_by is not None:
        raise err_major(
            "Power plane '{plane}' is supplied by '{feeder}' but already fed by {other}; a plane has exactly one feeder.",
            category=Category.CONSISTENCY,
            error_number="510",
            plane=plane.name,
            feeder=feeder,
            other=f"its source '{plane.source}'" if plane.source is not None else f"'{plane._fed_by}'",
        )
    plane._fed_by = feeder


def _plane_children(powered: Mapping[str, ECUPower]) -> dict[str, set[str]]:
    """Map every plane to the planes its ECU outputs supply."""
    children: dict[str, set[str]] = {}
    for power in powered.values():
        input_plane = {i.name: i.power_plane for i in power.power_inputs}
        for output in power.power_outputs:
            children.setdefault(input_plane[output.fed_from], set()).add(output.supplies)
    return children


def _visit_plane(plane: str, path: list[str], children: Mapping[str, set[str]], state: dict[str, int]) -> None:
    """Depth-first walk of the plane tree; raise error when a plane is reached again while still being visited."""
    state[plane] = _VISITING
    for child in sorted(children.get(plane, ())):
        if state.get(child) == _VISITING:
            cycle = path[path.index(child) :] + [child]
            raise err_major(
                "Power planes form a cycle: {cycle}.",
                category=Category.CONSISTENCY,
                error_number="512",
                cycle=" -> ".join(cycle),
            )
        if child not in state:
            _visit_plane(child, [*path, child], children, state)
    state[plane] = _DONE


def _check_plane_hierarchy(powered: Mapping[str, ECUPower], planes: Mapping[str, PowerPlane]) -> None:
    """The planes form a tree: an output fed from a plane must not, directly or indirectly, feed that plane again."""

    children = _plane_children(powered)
    state: dict[str, int] = {}
    for plane in sorted(planes):
        if plane not in state:
            _visit_plane(plane, [plane], children, state)


# --------------------------------------------------------------------------- currents and activation


def _supply_load(powered: Mapping[str, ECUPower]) -> dict[str, float]:
    """Sum the nominal currents of the supply inputs per plane."""
    load: dict[str, float] = {}
    for power in powered.values():
        for power_input in power.power_inputs:
            if power_input.usage == "supply" and power_input.nominal_current_a is not None:
                load[power_input.power_plane] = load.get(power_input.power_plane, 0.0) + power_input.nominal_current_a
    return load


def _check_currents(powered: Mapping[str, ECUPower]) -> None:
    """Warn when the nominal currents of the supply inputs on a switched plane exceed the rating of its feeding output."""

    load = _supply_load(powered)
    for ecu_name, power in powered.items():
        for output in power.power_outputs:
            demand = load.get(output.supplies, 0.0)
            if output.max_current_a is not None and demand > output.max_current_a:
                warn(
                    f"Power plane '{output.supplies}' draws {round(demand, 3)} A nominal, more than the {output.max_current_a} A rating of "
                    f"'{ecu_name}.{output.name}'.",
                    category=Category.VALUE_RANGE,
                    error_number="514",
                )


def _check_active_in(ecu_name: str, output: PowerOutput, groups: Mapping[str, Any], pdu_catalog: Mapping[str, Any]) -> None:
    """Raise error for an unknown state management group, or for a relevance bit that is not a flag of its NM PDU."""
    from flync.core.validators.state_management import _bitmask_flag_labels

    active_in = output.active_in
    if active_in is None:
        return
    group = groups.get(active_in.group)
    if group is None:
        raise err_major(
            "Power output '{ecu}.{output}' is active in the unknown state management group '{group}'.",
            category=Category.REFERENCE,
            error_number="515",
            ecu=ecu_name,
            output=output.name,
            group=active_in.group,
        )
    flags = _bitmask_flag_labels(pdu_catalog.get(group.nm_pdu))
    unknown = [bit for bit in active_in.relevance_bits if flags and bit not in flags]
    if unknown:
        raise err_major(
            "Power output '{ecu}.{output}' is active in relevance bit '{bit}', which is not a flag of NM PDU '{pdu}' of group '{group}'.",
            category=Category.REFERENCE,
            error_number="516",
            ecu=ecu_name,
            output=output.name,
            bit=unknown[0],
            pdu=group.nm_pdu,
            group=group.name,
        )


def _check_activations(model: FLYNCModel, powered: Mapping[str, ECUPower]) -> None:
    """Every ``active_in`` names a state management group and relevance bits that are flags of the group's NM PDU."""

    from flync.core.validators.forwarder import _build_pdu_catalog

    outputs = [(ecu_name, output) for ecu_name, power in powered.items() for output in power.power_outputs if output.active_in is not None]
    if not outputs:
        return
    config = model.communication.state_management if model.communication else None
    groups = {group.name: group for group in (config.groups if config else [])}
    pdu_catalog = _build_pdu_catalog(model)
    for ecu_name, output in outputs:
        _check_active_in(ecu_name, output, groups, pdu_catalog)


# --------------------------------------------------------------------------- wake links


def _ethernet_links(model: FLYNCModel) -> dict[str, list[tuple[str, str]]]:
    """Map every ECU port name to the ``(ecu, port)`` of its link partners: point-to-point peers and multidrop segment members."""

    links: dict[str, list[tuple[str, str]]] = {}
    for ecu in model.ecus:
        for port in ecu.ethernet_ports or []:
            links.setdefault(port.name, []).extend(_link_partners(ecu, port))
    return links


def _link_partners(ecu: ECU, port: Any) -> list[tuple[str, str]]:
    """Return the ``(ecu, port)`` of every port connected to *port* that belongs to another ECU."""
    from flync.model.flync_4_ecu.port import ECUPort

    return [
        (component._ecu.name, component.name)
        for component in port._connected_components
        if isinstance(component, ECUPort) and component._ecu is not None and component._ecu is not ecu
    ]


def _ethernet_inputs(power: ECUPower, port: str) -> list[EthernetWakeInput]:
    """Return the Ethernet wake inputs of *power* on *port*."""
    return [w for w in power.wake_inputs if isinstance(w, EthernetWakeInput) and w.port == port]


def _check_partner(ecu_name: str, output: EthernetWakeOutput, peer_ecu: str, peer_port: str, powered: Mapping[str, ECUPower]) -> None:
    """Warn when a wake-capable link partner has no Ethernet wake input on the port the wake output reaches."""
    peer_power = powered.get(peer_ecu)
    if peer_power is None or not peer_power.wake_inputs:
        return
    if not _ethernet_inputs(peer_power, peer_port):
        warn(
            f"Wake output '{ecu_name}.{output.name}' on port '{output.port}' is not received: '{peer_ecu}' has no Ethernet "
            f"wake input on port '{peer_port}'.",
            category=Category.CONSISTENCY,
            error_number="518",
        )


def _check_ethernet_partners(powered: Mapping[str, ECUPower], links: Mapping[str, list[tuple[str, str]]]) -> None:
    """
    An Ethernet wake output must reach a wake input on every wake-capable link partner.

    A partner without any wake input is not wake-capable by design (it starts with its supply plane) and is skipped.
    """

    for ecu_name, power in powered.items():
        for output in power.wake_outputs:
            if isinstance(output, EthernetWakeOutput):
                for peer_ecu, peer_port in links.get(output.port, []):
                    _check_partner(ecu_name, output, peer_ecu, peer_port, powered)


# --------------------------------------------------------------------------- CAN partial networking


def _partial_networking_wakes(power: ECUPower) -> list[CANWakeInput | CANWakeOutput]:
    """Return the CAN wake inputs and outputs of *power* that use partial networking."""
    return [wake for wake in [*power.wake_inputs, *power.wake_outputs] if isinstance(wake, _CAN_WAKES) and wake.mechanism == "partial_networking"]


def _matching_frames(wake_filter: CANWakeFilter, frames: Mapping[Any, Any]) -> list[Any]:
    """Return the frames of a bus catalog whose identifier passes *wake_filter*. Catalog keys are ``(id_format, can_id)``."""
    return [frame for key, frame in frames.items() if isinstance(key, tuple) and wake_filter.matches(key[1], key[0])]


def _check_wake_output_frames(ecu_name: str, wake: CANWakeOutput, bus: str, frames: Mapping[Any, Any]) -> None:
    """Raise error for a wake frame that is not a frame of the bus."""
    for ref in wake.wake_frames:
        if (ref.id_format, ref.frame_ref) not in frames:
            raise err_major(
                "Wake output '{ecu}.{wake}' sends the frame {can_id} ({id_format}), which is not a frame of bus '{bus}'.",
                category=Category.REFERENCE,
                error_number="523",
                ecu=ecu_name,
                wake=wake.name,
                can_id=hex(ref.frame_ref),
                id_format=ref.id_format,
                bus=bus,
            )


def _check_wake_filter(ecu_name: str, wake: CANWakeInput, wake_filter: CANWakeFilter, bus: str, frames: Mapping[Any, Any]) -> None:
    """Raise error for a filter that matches no frame of the bus; warn when its data mask is longer than a matched frame."""
    matched = _matching_frames(wake_filter, frames)
    if not matched:
        raise err_major(
            "Wake input '{ecu}.{wake}': the filter {can_id}/{mask} ({id_format}) matches no frame of bus '{bus}'.",
            category=Category.REFERENCE,
            error_number="524",
            ecu=ecu_name,
            wake=wake.name,
            can_id=hex(wake_filter.can_id),
            mask=hex(wake_filter.effective_id_mask),
            id_format=wake_filter.id_format,
            bus=bus,
        )
    shortest = min(matched, key=lambda frame: frame.length)
    if len(wake_filter.data_mask) > shortest.length:
        warn(
            f"Wake input '{ecu_name}.{wake.name}': the data_mask of the filter {hex(wake_filter.can_id)} has "
            f"{len(wake_filter.data_mask)} bytes, more than the {shortest.length} bytes of frame '{shortest.name}'.",
            category=Category.VALUE_RANGE,
            error_number="525",
        )


def _check_wake_on_bus(ecu_name: str, wake: CANWakeInput | CANWakeOutput, bus: str, frames: Mapping[Any, Any]) -> None:
    """Check one partial-networking CAN wake against the frames of its bus."""
    if isinstance(wake, CANWakeOutput):
        _check_wake_output_frames(ecu_name, wake, bus, frames)
        return
    for wake_filter in wake.wake_filters:
        _check_wake_filter(ecu_name, wake, wake_filter, bus, frames)


def _check_can_wake_frames(model: FLYNCModel) -> None:
    """
    Check partial-networking CAN wakes against the frames of the port's bus.

    Every frame a wake output sends must be a frame of the bus, every wake filter must match at least one frame of the
    bus, and a filter's ``data_mask`` should not be longer than the frames it matches. J1939 frames are not considered. A
    port on no bus, or a bus without frames in ``communication.channels``, is skipped.
    """

    from flync.core.validators.interface import _build_can_frames_by_bus

    catalog = _build_can_frames_by_bus(model)
    for ecu in model.ecus:
        if ecu.power is None:
            continue
        ports = {port.name: port for port in ecu.can_ports or []}
        for wake in _partial_networking_wakes(ecu.power):
            port = ports.get(wake.port)
            bus = port.bus_name if port is not None else None
            if bus is None:
                continue
            frames = catalog.get(bus)
            if frames:
                _check_wake_on_bus(ecu.name, wake, bus, frames)
