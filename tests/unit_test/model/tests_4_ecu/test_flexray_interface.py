"""Tests for the FlexRay controller interface and port models."""

import pytest
from pydantic import ValidationError

from flync.model.flync_4_ecu.flexray_interface import FlexRayFrameRef, FlexRayInterface
from flync.model.flync_4_ecu.flexray_port import FlexRayPort
from tests.error_assertions import assert_single_error


def _iface(**kwargs) -> FlexRayInterface:
    values = {"name": "fr_iface"}
    values.update(kwargs)
    return FlexRayInterface(**values)


def test_positive_defaults():
    iface = _iface()
    assert iface.key_slot_usage == "none"
    assert iface.is_startup_node is False
    assert iface.is_sync_node is False
    assert iface.bus_ref is None
    assert iface.channels == []
    assert iface.ports == []


def test_positive_startup_and_sync_node():
    iface = _iface(key_slot_id=65, key_slot_usage="startup_and_sync")
    assert iface.is_startup_node is True
    assert iface.is_sync_node is True


def test_positive_sync_node():
    iface = _iface(key_slot_id=3, key_slot_usage="sync")
    assert iface.is_startup_node is False
    assert iface.is_sync_node is True


def test_positive_channels_follow_the_ports():
    iface = _iface()
    iface._ports = [FlexRayPort(name="p_b", channel="B"), FlexRayPort(name="p_a", channel="A")]
    assert iface.channels == ["A", "B"]


def test_positive_port_defaults():
    port = FlexRayPort(name="p", channel="A")
    assert port.transceiver.max_baud_rate == 10_000_000
    assert port.bus_name is None


def test_negative_startup_only_key_slot_usage_is_rejected():
    with pytest.raises(ValidationError) as exc_info:
        _iface(key_slot_id=1, key_slot_usage="startup")
    assert_single_error(exc_info, None, "Input should be")


def test_negative_key_slot_usage_requires_id():
    with pytest.raises(ValidationError) as exc_info:
        _iface(key_slot_usage="sync")
    assert_single_error(exc_info, "FLYNC-ECU-MAJ-REQ-538", "requires key_slot_id")


def test_negative_key_slot_only_requires_id():
    with pytest.raises(ValidationError) as exc_info:
        _iface(key_slot_only_enabled=True)
    assert_single_error(exc_info, "FLYNC-ECU-MAJ-REQ-539", "requires key_slot_id")


def test_positive_frame_ref_defaults():
    ref = FlexRayFrameRef(slot_id=7)
    assert ref.key == (7, 0, 1, "AB")
    assert ref.label() == "slot 7, base_cycle 0, cycle_repetition 1, channel AB"


def test_positive_same_slot_in_other_cycles_is_not_a_duplicate():
    sender_frames = [FlexRayFrameRef(slot_id=5, cycle_repetition=2), FlexRayFrameRef(slot_id=5, base_cycle=1, cycle_repetition=2)]
    assert len(_iface(sender_frames=sender_frames).sender_frames) == 2


def test_negative_duplicate_sender_frame():
    sender_frames = [FlexRayFrameRef(slot_id=5), FlexRayFrameRef(slot_id=5, base_cycle=0, cycle_repetition=1, channel="AB")]
    with pytest.raises(ValidationError) as exc_info:
        _iface(sender_frames=sender_frames)
    assert_single_error(exc_info, "FLYNC-ECU-MAJ-UNIQ-540", "same placement more than once in sender_frames")


def test_negative_frame_ref_base_cycle_not_below_repetition():
    with pytest.raises(ValidationError) as exc_info:
        FlexRayFrameRef(slot_id=5, base_cycle=2, cycle_repetition=2)
    assert_single_error(exc_info, "FLYNC-BUS-MAJ-VAL-551", "base_cycle 2 must be less than cycle_repetition 2")


def test_negative_frame_ref_by_name_is_rejected():
    with pytest.raises(ValidationError) as exc_info:
        FlexRayFrameRef(frame_ref="Frame_1")
    messages = sorted(f"{error['loc'][0]}: {error['msg']}" for error in exc_info.value.errors())
    assert messages == ["frame_ref: Extra inputs are not permitted", "slot_id: Field required"]


@pytest.mark.parametrize("slot", [0, 1024])
def test_negative_key_slot_id_outside_static_range(slot):
    with pytest.raises(ValidationError) as exc_info:
        _iface(key_slot_id=slot, key_slot_usage="sync")
    assert_single_error(exc_info, None, "Input should be")


def test_negative_port_without_channel():
    with pytest.raises(ValidationError) as exc_info:
        FlexRayPort(name="p")
    assert_single_error(exc_info, None, "Field required")


def test_negative_bus_ref_is_not_authored():
    with pytest.raises(ValidationError) as exc_info:
        _iface(bus_ref="A_FlexRay")
    assert_single_error(exc_info, None, "Extra inputs are not permitted")
