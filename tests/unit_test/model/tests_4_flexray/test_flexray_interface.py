"""Tests for the FlexRay controller interface model."""

import pytest
from pydantic import ValidationError

from flync.model.flync_4_ecu.flexray_interface import FlexRayFrameRef, FlexRayInterface
from tests.error_assertions import assert_single_error


def _iface(**kwargs) -> FlexRayInterface:
    values = {"name": "fr_iface", "bus_ref": "A_FlexRay"}
    values.update(kwargs)
    return FlexRayInterface(**values)


def test_positive_defaults():
    iface = _iface()
    assert iface.channels == ["A", "B"]
    assert iface.key_slot_usage == "none"
    assert iface.is_startup_node is False
    assert iface.is_sync_node is False


def test_positive_startup_and_sync_node():
    iface = _iface(key_slot_id=65, key_slot_usage="startup_and_sync")
    assert iface.is_startup_node is True
    assert iface.is_sync_node is True


def test_positive_wakeup_channel():
    iface = _iface(wakeup_channel="A")
    assert iface.wakeup_channel == "A"


def test_negative_key_slot_usage_requires_id():
    with pytest.raises(ValidationError) as exc_info:
        _iface(key_slot_usage="sync")
    assert_single_error(exc_info, "FLYNC-ECU-MAJ-REQ-526", "requires key_slot_id")


def test_negative_key_slot_only_requires_id():
    with pytest.raises(ValidationError) as exc_info:
        _iface(key_slot_only_enabled=True)
    assert_single_error(exc_info, "FLYNC-ECU-MAJ-REQ-527", "requires key_slot_id")


def test_negative_wakeup_channel_not_attached():
    with pytest.raises(ValidationError) as exc_info:
        _iface(channels=["A"], wakeup_channel="B")
    assert_single_error(exc_info, "FLYNC-ECU-MAJ-CONS-525", "not attached to that channel")


def test_negative_duplicate_channels():
    with pytest.raises(ValidationError) as exc_info:
        _iface(channels=["A", "A"])
    assert_single_error(exc_info, "FLYNC-ECU-MAJ-UNIQ-524", "duplicate channel")


def test_negative_duplicate_sender_frame():
    sender_frames = [
        FlexRayFrameRef(frame_ref="Frame_1"),
        FlexRayFrameRef(frame_ref="Frame_1"),
    ]
    with pytest.raises(ValidationError) as exc_info:
        _iface(sender_frames=sender_frames)
    assert_single_error(exc_info, "FLYNC-ECU-MAJ-UNIQ-528", "duplicate frame_ref")


def test_negative_invalid_key_slot_id():
    with pytest.raises(ValidationError) as exc_info:
        _iface(key_slot_id=0, key_slot_usage="sync")
    assert_single_error(exc_info, None, "Input should be greater than or equal to 1")
