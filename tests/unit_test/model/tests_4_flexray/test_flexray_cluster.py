"""Tests for the FlexRay cluster and frame schedule model."""

import pytest
from pydantic import ValidationError

from flync.model.flync_4_flexray import (
    FlexRayCluster,
    FlexRayFrame,
    FlexRayFrameChannel,
    FlexRayFrameTiming,
)
from tests.error_assertions import assert_single_error


def _timing(
    slot_id: int = 1,
    base_cycle: int = 0,
    cycle_repetition: int = 1,
    channel: str = "AB",
) -> FlexRayFrameTiming:
    return FlexRayFrameTiming(
        slot_id=slot_id,
        base_cycle=base_cycle,
        cycle_repetition=cycle_repetition,
        channel=channel,
    )


def _frame(name: str = "Frame_1", length: int = 8, timings=None, **kwargs) -> FlexRayFrame:
    return FlexRayFrame(name=name, length=length, timings=timings or [_timing()], **kwargs)


def _cluster(frames=None, **kwargs) -> FlexRayCluster:
    values = {
        "name": "A_FlexRay",
        "cycle": 0.005,
        "macrotick_duration": 1.375e-6,
        "static_slot_count": 91,
        "static_payload_length": 16,
        "minislot_count": 289,
        "minislot_duration": 5,
        "frames": frames or [],
    }
    values.update(kwargs)
    return FlexRayCluster(**values)


def test_positive_minimal_cluster():
    cluster = _cluster()
    assert cluster.name == "A_FlexRay"
    assert cluster.channels == ["A", "B"]


def test_positive_static_only_cluster_needs_no_minislot_config():
    cluster = FlexRayCluster(
        name="StaticOnly",
        cycle=0.005,
        macrotick_duration=1.375e-6,
        static_slot_count=91,
        static_payload_length=16,
    )
    assert cluster.minislot_count == 0
    assert cluster.minislot_duration == 1


def test_positive_bmw_style_cluster():
    cluster = _cluster(
        frames=[_frame()],
        static_slot_duration=24,
        action_point_offset=2,
        minislot_action_point_offset=2,
        network_idle_time=7,
        symbol_window=0,
    )
    assert cluster.macro_per_cycle == 3636
    assert cluster.static_frames == [cluster.frames[0]]
    assert cluster.dynamic_frames == []


def test_positive_cycle_multiplexing_is_not_a_duplicate():
    frame = _frame(
        timings=[
            _timing(slot_id=10, base_cycle=0, cycle_repetition=2),
            _timing(slot_id=10, base_cycle=1, cycle_repetition=2),
        ]
    )
    cluster = _cluster(frames=[frame])
    assert len(cluster.frames[0].timings) == 2


def test_positive_in_cycle_repetition():
    frame = _frame(timings=[_timing(slot_id=12), _timing(slot_id=13)])
    cluster = _cluster(frames=[frame])
    assert len(cluster.frames[0].timings) == 2


def test_positive_dynamic_frame():
    frame = _frame(name="Frame_Dynamic", length=32, timings=[_timing(slot_id=120)], message_id=291)
    cluster = _cluster(frames=[frame])
    assert cluster.dynamic_frames == [frame]


def test_negative_duplicate_identical_timing():
    timings = [_timing(), _timing()]
    with pytest.raises(ValidationError) as exc_info:
        _frame(timings=timings)
    assert_single_error(exc_info, "FLYNC-FRX-MIN-CONS-543", "overlapping cycle")


def test_negative_overlapping_timings_in_one_frame():
    timings = [
        _timing(slot_id=10),
        _timing(slot_id=10, base_cycle=1, cycle_repetition=1),
    ]
    with pytest.raises(ValidationError) as exc_info:
        _frame(timings=timings)
    assert_single_error(exc_info, "FLYNC-FRX-MIN-CONS-543", "overlapping cycle")


def test_negative_static_frame_too_long():
    frame = _frame(name="Frame_Long", length=20, timings=[_timing(slot_id=1)])
    with pytest.raises(ValidationError) as exc_info:
        _cluster(frames=[frame], static_payload_length=16)
    assert_single_error(
        exc_info,
        "FLYNC-FRX-MAJ-VAL-516",
        "longer than the cluster static_payload_length",
    )


def test_negative_dynamic_frame_without_minislots():
    frame = _frame(name="Frame_Dynamic", length=32, timings=[_timing(slot_id=120)])
    with pytest.raises(ValidationError) as exc_info:
        _cluster(frames=[frame], minislot_count=0)
    assert_single_error(exc_info, "FLYNC-FRX-MAJ-CONS-517", "declares no minislots")


def test_negative_frame_spanning_static_and_dynamic_segments():
    frame = _frame(timings=[_timing(slot_id=1), _timing(slot_id=120)])
    with pytest.raises(ValidationError) as exc_info:
        _cluster(frames=[frame])
    assert_single_error(exc_info, "FLYNC-FRX-MAJ-CONS-515", "both in the static and the dynamic segment")


def test_negative_frame_channel_not_declared():
    frame = _frame(timings=[_timing(channel="B")])
    with pytest.raises(ValidationError) as exc_info:
        _cluster(frames=[frame], channels=["A"])
    assert_single_error(exc_info, "FLYNC-FRX-MAJ-REF-512", "uses channel(s)")


def test_negative_slot_collision_between_frames():
    first = _frame(name="Frame_A", timings=[_timing(slot_id=5)])
    second = _frame(name="Frame_B", timings=[_timing(slot_id=5)])
    with pytest.raises(ValidationError) as exc_info:
        _cluster(frames=[first, second])
    assert_single_error(exc_info, "FLYNC-FRX-MAJ-UNIQ-519", "scheduling collision")


def test_negative_message_id_on_static_frame():
    frame = _frame(timings=[_timing(slot_id=5)], message_id=1)
    with pytest.raises(ValidationError) as exc_info:
        _cluster(frames=[frame])
    assert_single_error(exc_info, "FLYNC-FRX-MIN-CONS-518", "dynamic-segment feature")


def test_negative_duplicate_frame_names():
    frames = [
        _frame(name="Same"),
        _frame(name="Same", timings=[_timing(slot_id=2)]),
    ]
    with pytest.raises(ValidationError) as exc_info:
        _cluster(frames=frames)
    assert_single_error(exc_info, "FLYNC-CMN-MAJ-UNIQ-009", "Duplicates found")


def test_positive_last_dynamic_slot():
    cluster = _cluster(frames=[_frame(length=8, timings=[_timing(slot_id=380)])])
    assert cluster.dynamic_frames


def test_negative_dynamic_slot_beyond_last_minislot():
    frame = _frame(length=8, timings=[_timing(slot_id=381)])
    with pytest.raises(ValidationError) as exc_info:
        _cluster(frames=[frame])
    assert_single_error(exc_info, "FLYNC-FRX-MAJ-VAL-544", "beyond the last dynamic slot")


def test_frame_timing_physical_channels():
    assert _timing(channel="A").physical_channels() == frozenset({"A"})
    assert _timing(channel="B").physical_channels() == frozenset({"B"})
    assert _timing(channel="AB").physical_channels() == frozenset({"A", "B"})
    assert 4 in _timing(channel=FlexRayFrameChannel.AB).transmission_cycles
