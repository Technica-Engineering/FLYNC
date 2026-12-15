"""Unit tests for the power planes, the ECU power files and the system-level power and wake-up checks."""

import pytest
from pydantic import TypeAdapter, ValidationError

from flync.core.utils.exceptions_handling import validate_with_policy
from flync.model.flync_4_bus import CANBus
from flync.model.flync_4_communication.flync_channels import FLYNCChannelConfig
from flync.model.flync_4_communication.flync_communication import FLYNCCommunicationConfig
from flync.model.flync_4_power import (
    CANWakeFilter,
    CANWakeInput,
    ECUPower,
    EthernetWakeInput,
    LINWakeInput,
    PinWakeInput,
    PowerInputWakeInput,
    PowerOutput,
    PowerPlane,
    TimerWakeInput,
    WakeInput,
    WakeOutput,
)
from flync.model.flync_4_signal.frame import CANFrame
from flync.model.flync_4_topology.ethernet_topology import EthernetPointToPointConnection, EthernetTopology
from flync.model.flync_4_topology.flync_topology import FLYNCTopology
from flync.model.flync_model import FLYNCModel
from tests.error_assertions import assert_no_findings, assert_single_error, assert_single_warning
from tests.model_builders import make_can_ecu, make_model, make_single_port_ecu, make_system_metadata, with_bus_wiring

UNIQUE = "FLYNC-CMN-MAJ-UNIQ-009"
KL30 = {"name": "KL30", "nominal_voltage": 12, "source": "battery"}
KL15 = {"name": "KL15", "nominal_voltage": 12, "source": "ignition"}
KL30g = {"name": "KL30g", "nominal_voltage": 12}
SUPPLY = {"name": "supply", "power_plane": "KL30"}
SENSE = {"name": "sense", "power_plane": "KL15", "usage": "sense"}
OUT = {"name": "out", "fed_from": "supply", "supplies": "KL30g"}
CAN_PORT = "CTRL0_can0_port"
FILTER = {"can_id": 0x510, "id_format": "standard_11bit"}


def _power(**fields):
    """Return an ECU power dict with one KL30 supply input, extended or overridden by *fields*."""
    return {"power_inputs": [SUPPLY], **fields}


# --------------------------------------------------------------------------- single classes


@pytest.mark.parametrize(
    "payload, expected",
    [
        ({"type": "pin", "name": "w", "pin": "X1.1"}, PinWakeInput),
        ({"type": "ethernet", "name": "w", "port": "p1"}, EthernetWakeInput),
        ({"type": "can", "name": "w", "port": "can", "mechanism": "partial_networking", "wake_filters": [FILTER]}, CANWakeInput),
        ({"type": "lin", "name": "w", "port": "lin"}, LINWakeInput),
        ({"type": "timer", "name": "w", "interval_s": 60}, TimerWakeInput),
        ({"type": "power_input", "name": "w", "input": "sense"}, PowerInputWakeInput),
    ],
)
def test_wake_input_type_selects_class(payload, expected):
    assert isinstance(TypeAdapter(WakeInput).validate_python(payload), expected)


@pytest.mark.parametrize(
    "adapter, payload",
    [
        (WakeInput, {"type": "timer", "name": "w", "interval_s": 0}),
        (WakeInput, {"type": "ethernet", "name": "w", "port": "p1", "mechanism": "bogus"}),
        (WakeInput, {"type": "controller", "name": "w"}),
        (WakeOutput, {"type": "timer", "name": "w", "interval_s": 60}),
        (WakeOutput, {"type": "power_input", "name": "w", "input": "sense"}),
    ],
)
def test_invalid_wake_payload_is_rejected(adapter, payload):
    type_adapter = TypeAdapter(adapter)
    with pytest.raises(ValidationError):
        type_adapter.validate_python(payload)


@pytest.mark.parametrize(
    "adapter, payload, field",
    [
        (WakeInput, {"type": "can", "name": "w", "port": "can", "mechanism": "partial_networking"}, "wake_filters"),
        (WakeInput, {"type": "can", "name": "w", "port": "can", "wake_filters": [FILTER]}, "wake_filters"),
        (WakeOutput, {"type": "can", "name": "w", "port": "can", "mechanism": "partial_networking"}, "wake_frames"),
        (
            WakeOutput,
            {"type": "can", "name": "w", "port": "can", "wake_frames": [{"frame_ref": 0x510, "id_format": "standard_11bit"}]},
            "wake_frames",
        ),
    ],
)
def test_can_wake_frames_only_with_partial_networking(adapter, payload, field):
    type_adapter = TypeAdapter(adapter)
    with pytest.raises(ValidationError) as exc_info:
        type_adapter.validate_python(payload)
    assert_single_error(exc_info, "FLYNC-PWR-MAJ-CONS-505", f"{field} must be given exactly")


@pytest.mark.parametrize(
    "fields, fragment",
    [
        ({"can_id": 0x800}, "can_id 0x800 is out of range for id_format 'standard_11bit'"),
        ({"id_mask": 0xFFF}, "id_mask 0xfff is out of range"),
        ({"can_id": 0x20000000, "id_format": "extended_29bit"}, "can_id 0x20000000 is out of range for id_format 'extended_29bit'"),
    ],
)
def test_can_wake_filter_id_range(fields, fragment):
    with pytest.raises(ValidationError) as exc_info:
        CANWakeFilter(**{**FILTER, **fields})
    assert_single_error(exc_info, "FLYNC-PWR-MAJ-VAL-519", fragment)


@pytest.mark.parametrize("data_mask", [[0] * 9, [256]])
def test_can_wake_filter_data_mask_is_at_most_eight_bytes(data_mask):
    with pytest.raises(ValidationError):
        CANWakeFilter(**FILTER, data_mask=data_mask)


@pytest.mark.parametrize(
    "fields, can_id, id_format, expected",
    [
        ({}, 0x510, "standard_11bit", True),
        ({}, 0x511, "standard_11bit", False),
        ({}, 0x510, "extended_29bit", False),
        ({"id_mask": 0x7F0}, 0x51F, "standard_11bit", True),
        ({"id_mask": 0x7F0}, 0x520, "standard_11bit", False),
    ],
)
def test_can_wake_filter_matches_id_under_mask(fields, can_id, id_format, expected):
    assert CANWakeFilter(**FILTER, **fields).matches(can_id, id_format) is expected


def test_plane_voltage_range_must_be_ordered():
    with pytest.raises(ValidationError) as exc_info:
        PowerPlane(**KL30, voltage_range=[18, 6])
    assert_single_error(exc_info, "FLYNC-PWR-MAJ-VAL-521", "minimum 18")


def test_operating_voltage_range_must_be_ordered():
    inputs = [{**SUPPLY, "operating_voltage_range": [16, 9]}]
    with pytest.raises(ValidationError) as exc_info:
        ECUPower(power_inputs=inputs)
    assert_single_error(exc_info, "FLYNC-PWR-MAJ-VAL-522", "minimum 16")


@pytest.mark.parametrize("extra", [{"default_state": "on"}, {"active_in": {"group": "VEHICLE", "relevance_bits": ["Comfort"]}}])
def test_pass_through_output_cannot_be_switched(extra):
    with pytest.raises(ValidationError) as exc_info:
        PowerOutput(**OUT, switch="none", **extra)
    assert_single_error(exc_info, "FLYNC-PWR-MAJ-CONS-504", "pass-through")


# --------------------------------------------------------------------------- one ECU power file


@pytest.mark.parametrize("inputs", [[], [SENSE]])
def test_ecu_power_needs_a_supply_input(inputs):
    with pytest.raises(ValidationError) as exc_info:
        ECUPower(power_inputs=inputs)
    assert_single_error(exc_info, "FLYNC-PWR-MAJ-REQ-507", "at least one supply")


@pytest.mark.parametrize(
    "fields, error_id, fragment",
    [
        ({"power_inputs": [SUPPLY, SENSE], "power_outputs": [{**OUT, "fed_from": "sense"}]}, "FLYNC-PWR-MAJ-REF-501", "fed from 'sense'"),
        ({"wake_inputs": [{"type": "power_input", "name": "w", "input": "supply"}]}, "FLYNC-PWR-MAJ-REF-502", "refers to 'supply'"),
        ({"wake_outputs": [{"type": "pin", "name": "o", "pin": "X2", "triggered_by": ["ghost"]}]}, "FLYNC-PWR-MAJ-REF-503", "'ghost'"),
        ({"wake_inputs": [{"type": "timer", "name": "supply", "interval_s": 5}]}, UNIQUE, "ECU power (name)"),
        ({"power_inputs": [{**SUPPLY, "pin": "X1"}], "wake_inputs": [{"type": "pin", "name": "w", "pin": "X1"}]}, UNIQUE, "ECU power (pin)"),
    ],
)
def test_ecu_power_references(fields, error_id, fragment):
    power = _power(**fields)
    with pytest.raises(ValidationError) as exc_info:
        ECUPower(**power)
    assert_single_error(exc_info, error_id, fragment)


def test_application_triggered_wake_output_without_wake_inputs():
    power = ECUPower(**_power(wake_outputs=[{"type": "can", "name": "o", "port": "diag_can"}]))
    assert power.wake_inputs == []
    assert power.wake_outputs[0].triggered_by == []


@pytest.mark.parametrize(
    "wake, error_id, fragment",
    [
        ({"type": "ethernet", "name": "w", "port": "ghost"}, "FLYNC-PWR-MAJ-REF-520", "'ghost', which is not a Ethernet port"),
        ({"type": "can", "name": "w", "port": "a_p1"}, "FLYNC-PWR-MAJ-REF-520", "'a_p1', which is not a CAN port"),
        ({"type": "lin", "name": "w", "port": "a_p1"}, "FLYNC-PWR-MAJ-REF-520", "'a_p1', which is not a LIN port"),
        ({"type": "ethernet", "name": "w", "port": "a_p1", "mechanism": "OPEN-TC14"}, "FLYNC-PWR-MAJ-COMP-506", "needs a base_t1s port"),
    ],
)
def test_wake_port_and_medium(wake, error_id, fragment):
    power = _power(wake_inputs=[wake])
    with pytest.raises(ValidationError) as exc_info:
        make_single_port_ecu("A", "a_p1", "00:00:5e:00:53:01", power=power)
    assert_single_error(exc_info, error_id, fragment)


# --------------------------------------------------------------------------- system


def _system(*ecus, planes=(KL30, KL15, KL30g)):
    ecus = list(ecus)
    return make_model(ecus=ecus, topology=with_bus_wiring(FLYNCTopology(power_planes=list(planes)), ecus))


def _zone_and_lamp(zone_power=None, lamp_power=None):
    """A zone ECU that switches KL30g on when KL15 wakes it, and a lamp ECU supplied by KL30g."""
    zone = zone_power or _power(
        startup_time_ms=150,
        power_inputs=[SUPPLY, SENSE],
        power_outputs=[OUT],
        wake_inputs=[{"type": "power_input", "name": "ign", "input": "sense"}],
    )
    lamp = lamp_power or {"startup_time_ms": 50, "power_inputs": [{"name": "supply", "power_plane": "KL30g"}]}
    return make_can_ecu(name="zone", power=zone), make_can_ecu(name="lamp", can_interfaces=("can1",), power=lamp)


def test_system_derives_feeder():
    model = _system(*_zone_and_lamp())
    planes = {plane.name: plane for plane in model.topology.power_planes}
    assert planes["KL30g"].fed_by == "zone.out"
    assert planes["KL30"].fed_by is None


def test_planes_without_ecu_power_are_not_checked_for_feeders():
    assert _system(make_can_ecu()).topology.power_planes[2].fed_by is None


def test_ecus_without_power_file_are_fine():
    zone, _ = _zone_and_lamp(zone_power=_power())
    bare = make_can_ecu(name="bare", can_interfaces=("can1",))
    assert_no_findings(_validate(zone, bare, planes=(KL30,)))


@pytest.mark.parametrize(
    "zone_fields, planes, error_id, fragment",
    [
        ({"power_inputs": [{**SUPPLY, "power_plane": "KL99"}]}, (KL30, KL15, KL30g), "FLYNC-PWR-MAJ-REF-508", "unknown power plane 'KL99'"),
        ({"power_outputs": [{**OUT, "supplies": "KL99"}]}, (KL30, KL15, KL30g), "FLYNC-PWR-MAJ-REF-509", "unknown power plane 'KL99'"),
        ({"power_outputs": [{**OUT, "supplies": "KL15"}]}, (KL30, KL15, KL30g), "FLYNC-PWR-MAJ-CONS-510", "source 'ignition'"),
        ({"power_outputs": [OUT, {**OUT, "name": "out2"}]}, (KL30, KL15, KL30g), "FLYNC-PWR-MAJ-CONS-510", "'zone.out'"),
        ({}, (KL30, KL15, KL30g, {"name": "ORPHAN", "nominal_voltage": 12}), "FLYNC-PWR-MAJ-CONS-511", "'ORPHAN'"),
        (
            {"power_inputs": [{**SUPPLY, "operating_voltage_range": [13, 16]}]},
            (KL30, KL15, KL30g),
            "FLYNC-PWR-MAJ-COMP-513",
            "outside its operating range",
        ),
        (
            {"power_outputs": [{**OUT, "active_in": {"group": "GHOST", "relevance_bits": ["x"]}}]},
            (KL30, KL15, KL30g),
            "FLYNC-PWR-MAJ-REF-515",
            "unknown state management group 'GHOST'",
        ),
    ],
)
def test_system_plane_rules(zone_fields, planes, error_id, fragment):
    zone, lamp = _zone_and_lamp(zone_power=_power(**{"power_outputs": [OUT], **zone_fields}))
    with pytest.raises(ValidationError) as exc_info:
        _system(zone, lamp, planes=planes)
    assert_single_error(exc_info, error_id, fragment)


def test_plane_cycle_is_rejected():
    a = make_can_ecu(
        name="a", power={"power_inputs": [{"name": "in", "power_plane": "P2"}], "power_outputs": [{**OUT, "fed_from": "in", "supplies": "P1"}]}
    )
    b = make_can_ecu(
        name="b",
        can_interfaces=("can1",),
        power={"power_inputs": [{"name": "in", "power_plane": "P1"}], "power_outputs": [{**OUT, "fed_from": "in", "supplies": "P2"}]},
    )
    planes = ({"name": "P1", "nominal_voltage": 12}, {"name": "P2", "nominal_voltage": 12})
    with pytest.raises(ValidationError) as exc_info:
        _system(a, b, planes=planes)
    assert_single_error(exc_info, "FLYNC-PWR-MAJ-CONS-512", "P1 -> P2 -> P1")


def _validate(*ecus, connections=(), planes=(KL30, KL15, KL30g), frames=()):
    topology = FLYNCTopology(power_planes=list(planes), ethernet_topology=EthernetTopology(connections=list(connections)) if connections else None)
    topology = with_bus_wiring(topology, ecus)
    can_buses = [CANBus(name="BodyCAN", baud_rate=500000, frames=list(frames))] if any(ecu.controllers[0].can_interfaces for ecu in ecus) else []
    communication = FLYNCCommunicationConfig(channels=FLYNCChannelConfig(can_buses=can_buses))
    data = {"ecus": list(ecus), "topology": topology, "metadata": make_system_metadata(), "communication": communication}
    return validate_with_policy(FLYNCModel, data, path=None)


def test_current_budget_warning():
    zone, lamp = _zone_and_lamp(
        zone_power=_power(power_outputs=[{**OUT, "max_current_a": 1}]),
        lamp_power={"power_inputs": [{"name": "supply", "power_plane": "KL30g", "nominal_current_a": 1.5}]},
    )
    assert_single_warning(_validate(zone, lamp), "FLYNC-PWR-WARN-VAL-514", "draws 1.5 A")


LINK = EthernetPointToPointConnection(id="link", ecu1_port="a_p1", ecu2_port="b_p1")


def _linked(b_wake_inputs):
    a = make_single_port_ecu(
        "A",
        "a_p1",
        "00:00:5e:00:53:01",
        role="master",
        power=_power(
            startup_time_ms=100,
            wake_inputs=[{"type": "timer", "name": "t", "interval_s": 60}],
            wake_outputs=[{"type": "ethernet", "name": "o", "port": "a_p1", "triggered_by": ["t"]}],
        ),
    )
    b = make_single_port_ecu("B", "b_p1", "00:00:5e:00:53:02", power=_power(startup_time_ms=30, wake_inputs=b_wake_inputs))
    return _validate(a, b, connections=[LINK], planes=(KL30,))


def test_ethernet_wake_output_received():
    assert_no_findings(_linked([{"type": "ethernet", "name": "w", "port": "b_p1"}]))


def test_ethernet_wake_output_not_received():
    result = _linked([{"type": "timer", "name": "t", "interval_s": 60}])
    assert_single_warning(result, "FLYNC-PWR-WARN-CONS-518", "has no Ethernet wake input on port 'b_p1'")


def test_ethernet_wake_output_to_non_wake_capable_partner_is_fine():
    assert_no_findings(_linked([]))


# --------------------------------------------------------------------------- CAN partial networking

NM_FRAMES = (
    CANFrame(name="Frame_Nm_A", length=8, can_id=0x510, id_format="standard_11bit"),
    CANFrame(name="Frame_Nm_B", length=2, can_id=0x511, id_format="standard_11bit"),
)


def _can_wake_ecu(wake, *, output=False):
    """One ECU on BodyCAN with a single partial-networking CAN wake input (or output) on its CAN port."""
    key = "wake_outputs" if output else "wake_inputs"
    return make_can_ecu(
        name="zone", power=_power(**{key: [{"type": "can", "name": "w", "port": CAN_PORT, "mechanism": "partial_networking", **wake}]})
    )


def _can_peer():
    """A second node on BodyCAN without a power file, so the bus is not a single-node bus."""
    return make_can_ecu(name="peer", can_interfaces=("can1",))


def _can_wake(wake, *, output=False):
    """Validate the ECU of :func:`_can_wake_ecu` with policy, returning ``(model, findings)``."""
    return _validate(_can_wake_ecu(wake, output=output), _can_peer(), planes=(KL30,), frames=NM_FRAMES)


def _can_wake_model(wake, *, output=False):
    """Build the model of :func:`_can_wake_ecu` strictly, so a major error raises."""
    ecu = _can_wake_ecu(wake, output=output)
    communication = FLYNCCommunicationConfig(
        channels=FLYNCChannelConfig(can_buses=[CANBus(name="BodyCAN", baud_rate=500000, frames=list(NM_FRAMES))])
    )
    return make_model(ecus=[ecu, _can_peer()], topology=FLYNCTopology(power_planes=[KL30]), communication=communication)


@pytest.mark.parametrize(
    "wake, output",
    [
        ({"wake_filters": [FILTER]}, False),
        ({"wake_filters": [{**FILTER, "can_id": 0x51F, "id_mask": 0x7F0, "data_mask": [0, 1]}]}, False),
        ({"wake_frames": [{"frame_ref": 0x511, "id_format": "standard_11bit"}]}, True),
    ],
)
def test_can_wake_frames_of_the_bus(wake, output):
    assert_no_findings(_can_wake(wake, output=output))


def test_can_wake_output_frame_must_be_on_the_bus():
    with pytest.raises(ValidationError) as exc_info:
        _can_wake_model({"wake_frames": [{"frame_ref": 0x512, "id_format": "standard_11bit"}]}, output=True)
    assert_single_error(exc_info, "FLYNC-PWR-MAJ-REF-523", "0x512 (standard_11bit), which is not a frame of bus 'BodyCAN'")


@pytest.mark.parametrize("fields", [{"can_id": 0x512}, {"id_format": "extended_29bit"}])
def test_can_wake_filter_must_match_a_frame_of_the_bus(fields):
    with pytest.raises(ValidationError) as exc_info:
        _can_wake_model({"wake_filters": [{**FILTER, **fields}]})
    assert_single_error(exc_info, "FLYNC-PWR-MAJ-REF-524", "matches no frame of bus 'BodyCAN'")


def test_can_wake_filter_data_mask_longer_than_frame_warns():
    result = _can_wake({"wake_filters": [{**FILTER, "can_id": 0x511, "data_mask": [0, 0, 1]}]})
    assert_single_warning(result, "FLYNC-PWR-WARN-VAL-525", "more than the 2 bytes of frame 'Frame_Nm_B'")
