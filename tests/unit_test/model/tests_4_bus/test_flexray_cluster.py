"""Tests for the FlexRay cluster and frame schedule model."""

import pytest
from pydantic import ValidationError

from flync.core.utils.exceptions_handling import validate_with_policy
from flync.model.flync_4_bus import (
    FlexRayCluster,
    FlexRayClusterTiming,
    FlexRayFrame,
    FlexRayFrameChannel,
    FlexRayFrameTiming,
    FlexRayStaticSegmentTiming,
)
from tests.error_assertions import assert_no_findings, assert_single_error, assert_single_warning, assert_warnings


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


def _full_timing(static=None, dynamic=None, **kwargs) -> dict:
    """Segment durations that fill the 5000 macroticks exactly: 60 * 50 + 289 * 6 + 0 + 266."""
    values = {
        "cycle": 0.005,
        "macrotick_duration": 1e-6,
        "static_segment": {"slot_duration": 50, "action_point_offset": 2, **(static or {})},
        "dynamic_segment": {"minislot_duration": 6, "action_point_offset": 2, **(dynamic or {})},
        "network_idle_time": 266,
        "symbol_window": 0,
    }
    values.update(kwargs)
    return values


_NO_TIMING = object()


def _cluster_data(frames=None, timing=None, **kwargs) -> dict:
    """A 5 ms cycle of 5000 macroticks: 60 static slots, then 289 minislots (slots 61 to 349), fully timed by default."""
    values = {
        "name": "A_FlexRay",
        "static_slot_count": 60,
        "static_payload_length": 16,
        "minislot_count": 289,
        "frames": frames or [],
    }
    if timing is not _NO_TIMING:
        values["timing"] = _full_timing() if timing is None else timing
    values.update(kwargs)
    return values


def _cluster(frames=None, timing=None, **kwargs) -> FlexRayCluster:
    return FlexRayCluster(**_cluster_data(frames, timing, **kwargs))


def _validate(frames=None, timing=None, **kwargs):
    return validate_with_policy(FlexRayCluster, _cluster_data(frames, timing, **kwargs), path=None)


# --- positive ---------------------------------------------------------------------------------------------------------------------------


def test_positive_minimal_cluster():
    cluster = _cluster()
    assert cluster.name == "A_FlexRay"
    assert cluster.channels == ["A", "B"]
    assert cluster.baud_rate == 10_000_000
    assert cluster.cycle_count_max == 63


def test_positive_fully_timed_cluster_has_no_findings():
    result = _validate(frames=[_frame()])
    assert_no_findings(result)
    cluster = result[0]
    assert cluster.macro_per_cycle == 5000
    assert cluster.segment_macroticks() == 5000
    assert cluster.static_frames == [cluster.frames[0]]
    assert cluster.dynamic_frames == []


def test_positive_cluster_without_timing_uses_defaults_and_warns():
    result = _validate(timing=_NO_TIMING)
    assert_single_warning(result, "FLYNC-BUS-WARN-REQ-563", "has no timing")
    cluster = result[0]
    assert cluster.timing.cycle == 0.005
    assert cluster.timing.macrotick_duration == 1e-6
    assert cluster.timing.static_segment is None
    assert cluster.macro_per_cycle == 5000


def test_positive_static_only_cluster_needs_no_dynamic_timing():
    timing = _full_timing(dynamic_segment=None, network_idle_time=2000)
    result = _validate(timing=timing, minislot_count=0)
    assert_no_findings(result)
    assert result[0].timing.minislot_duration is None


def test_positive_action_point_difference_is_counted():
    cluster = _cluster(timing=_full_timing(static={"action_point_offset": 5}, network_idle_time=263))
    assert cluster.action_point_difference == 3
    assert cluster.segment_macroticks() == 5000


def test_positive_segments_may_leave_room_without_network_idle_time():
    cluster = _cluster(timing=_full_timing(network_idle_time=None))
    assert cluster.segment_macroticks() < cluster.macro_per_cycle


# --- warnings: incomplete timing ---------------------------------------------------------------------------------------------------------


def test_warning_timing_without_cycle_and_macrotick():
    timing = _full_timing()
    del timing["cycle"], timing["macrotick_duration"]
    assert_single_warning(_validate(timing=timing), "FLYNC-BUS-WARN-REQ-564", "does not set cycle, macrotick_duration")


def test_warning_timing_without_segments_lists_missing_parts():
    result = _validate(timing={"cycle": 0.005, "macrotick_duration": 1e-6})
    assert_single_warning(result, "FLYNC-BUS-WARN-REQ-565", "static_segment.slot_duration (segment budget not checked)")
    message = result[1][0]["msg"]
    for part in ("dynamic_segment.minislot_duration", "dynamic_segment.action_point_offset", "network_idle_time", "symbol_window"):
        assert part in message


def test_warning_missing_dynamic_parts_not_listed_without_minislots():
    result = _validate(timing={"cycle": 0.005, "macrotick_duration": 1e-6}, minislot_count=0)
    assert "dynamic_segment" not in result[1][0]["msg"]


def test_warning_dynamic_timing_without_minislots():
    result = _validate(timing=_full_timing(network_idle_time=None), minislot_count=0)
    assert_warnings(result, "FLYNC-BUS-WARN-REQ-565", "FLYNC-BUS-WARN-CONS-566")


def test_positive_cycle_multiplexing_is_not_a_duplicate():
    frame = _frame(timings=[_timing(slot_id=10, base_cycle=0, cycle_repetition=2), _timing(slot_id=10, base_cycle=1, cycle_repetition=2)])
    cluster = _cluster(frames=[frame])
    assert len(cluster.frames[0].timings) == 2


def test_positive_cycle_multiplexing_between_frames():
    first = _frame(name="Frame_Even", timings=[_timing(slot_id=10, base_cycle=0, cycle_repetition=2)])
    second = _frame(name="Frame_Odd", timings=[_timing(slot_id=10, base_cycle=1, cycle_repetition=2)])
    assert len(_cluster(frames=[first, second]).frames) == 2


def test_positive_flexray_3_cycle_repetition():
    frame = _frame(timings=[_timing(slot_id=10, base_cycle=4, cycle_repetition=5)])
    assert frame.timings[0].transmission_cycles(15) == [4, 9, 14]


def test_positive_in_cycle_repetition():
    frame = _frame(timings=[_timing(slot_id=12), _timing(slot_id=13)])
    assert len(_cluster(frames=[frame]).frames[0].timings) == 2


def test_positive_dynamic_frame():
    frame = _frame(name="Frame_Dynamic", length=32, timings=[_timing(slot_id=120, channel="A")], message_id=291)
    result = _validate(frames=[frame])
    assert_no_findings(result)
    assert result[0].dynamic_frames == [result[0].frames[0]]
    assert result[0].get_frame("Frame_Dynamic") is result[0].frames[0]
    assert result[0].get_frame("missing") is None


def test_positive_last_dynamic_slot():
    cluster = _cluster(frames=[_frame(length=8, timings=[_timing(slot_id=349, channel="B")])])
    assert cluster.dynamic_frames


def test_frame_timing_physical_channels():
    assert _timing(channel="A").physical_channels() == frozenset({"A"})
    assert _timing(channel="B").physical_channels() == frozenset({"B"})
    assert _timing(channel="AB").physical_channels() == frozenset({"A", "B"})
    assert 4 in _timing(channel=FlexRayFrameChannel.AB).transmission_cycles()
    assert _timing(base_cycle=1, cycle_repetition=4).transmission_cycles(7) == [1, 5]


# --- negative: frame and timing -----------------------------------------------------------------------------------------------------------


def test_negative_base_cycle_not_below_repetition():
    with pytest.raises(ValidationError) as exc_info:
        _timing(base_cycle=2, cycle_repetition=2)
    assert_single_error(exc_info, "FLYNC-BUS-MAJ-VAL-551", "must be less than cycle_repetition")


def test_negative_cycle_repetition_not_allowed():
    with pytest.raises(ValidationError) as exc_info:
        _timing(cycle_repetition=3)
    assert_single_error(exc_info, None, "Input should be")


def test_negative_duplicate_identical_timing():
    timings = [_timing(), _timing()]
    with pytest.raises(ValidationError) as exc_info:
        _frame(timings=timings)
    assert_single_error(exc_info, "FLYNC-BUS-MIN-CONS-548", "overlapping cycle")


def test_negative_overlapping_timings_in_one_frame():
    timings = [_timing(slot_id=10), _timing(slot_id=10, base_cycle=1, cycle_repetition=2)]
    with pytest.raises(ValidationError) as exc_info:
        _frame(timings=timings)
    assert_single_error(exc_info, "FLYNC-BUS-MIN-CONS-548", "overlapping cycle")


def test_negative_single_and_dual_channel_timings_overlap():
    timings = [_timing(slot_id=10, channel="A"), _timing(slot_id=10, channel="AB")]
    with pytest.raises(ValidationError) as exc_info:
        _frame(timings=timings)
    assert_single_error(exc_info, "FLYNC-BUS-MIN-CONS-548", "on channel A")


# --- negative: cluster parameters -----------------------------------------------------------------------------------------------------------


def test_negative_even_cycle_count_max():
    with pytest.raises(ValidationError) as exc_info:
        _cluster(cycle_count_max=32)
    assert_single_error(exc_info, "FLYNC-BUS-MAJ-VAL-552", "must be odd")


@pytest.mark.parametrize(
    "field, value",
    [
        pytest.param("static_slot_count", 1, id="one-static-slot"),
        pytest.param("static_payload_length", 15, id="odd-payload-length"),
        pytest.param("baud_rate", 1_000_000, id="unknown-bit-rate"),
        pytest.param("timing", _full_timing(macrotick_duration=0.5e-6), id="macrotick-too-short"),
        pytest.param("timing", _full_timing(cycle=0.02), id="cycle-too-long"),
        pytest.param("timing", _full_timing(dynamic={"minislot_duration": 1}), id="minislot-too-short"),
        pytest.param("timing", _full_timing(static={"slot_duration": 700}), id="static-slot-too-long"),
    ],
)
def test_negative_parameter_out_of_spec_range(field, value):
    with pytest.raises(ValidationError) as exc_info:
        _cluster(**{field: value})
    assert_single_error(exc_info, None, "Input should be")


def test_negative_minislots_without_duration():
    timing = _full_timing(dynamic_segment=None)
    with pytest.raises(ValidationError) as exc_info:
        _cluster(timing=timing)
    assert_single_error(exc_info, "FLYNC-BUS-MAJ-REQ-553", "no timing.dynamic_segment.minislot_duration")


def test_positive_minislots_without_duration_when_budget_not_checked():
    result = _validate(timing=_full_timing(static_segment=None, dynamic_segment=None))
    assert_single_warning(result, "FLYNC-BUS-WARN-REQ-565", "dynamic_segment.minislot_duration")


def test_negative_action_point_outside_static_slot():
    with pytest.raises(ValidationError) as exc_info:
        FlexRayStaticSegmentTiming(slot_duration=4, action_point_offset=4)
    assert_single_error(exc_info, "FLYNC-BUS-MAJ-CONS-554", "less than slot_duration")


def test_negative_minislot_action_point_outside_minislot():
    timing = _full_timing(dynamic={"action_point_offset": 6})
    with pytest.raises(ValidationError) as exc_info:
        _cluster(timing=timing)
    assert_single_error(exc_info, "FLYNC-BUS-MAJ-CONS-555", "less than minislot_duration")


def test_negative_cycle_not_a_whole_number_of_macroticks():
    with pytest.raises(ValidationError) as exc_info:
        FlexRayClusterTiming(cycle=0.005, macrotick_duration=1.375e-6)
    assert_single_error(exc_info, "FLYNC-BUS-MIN-CONS-535", "not an integer multiple")


def test_negative_segments_overflow_the_cycle():
    timing = _full_timing(static={"slot_duration": 100}, network_idle_time=None)
    with pytest.raises(ValidationError) as exc_info:
        _cluster(timing=timing)
    assert_single_error(exc_info, "FLYNC-BUS-MAJ-VAL-536", "need 7734 macroticks")


def test_negative_segments_do_not_fill_the_cycle():
    timing = _full_timing(network_idle_time=200)
    with pytest.raises(ValidationError) as exc_info:
        _cluster(timing=timing)
    assert_single_error(exc_info, "FLYNC-BUS-MAJ-VAL-536", "must be equal")


# --- negative: frame placement --------------------------------------------------------------------------------------------------------------


def test_negative_static_frame_too_long():
    frame = _frame(name="Frame_Long", length=20, timings=[_timing(slot_id=1)])
    with pytest.raises(ValidationError) as exc_info:
        _cluster(frames=[frame], static_payload_length=16)
    assert_single_error(exc_info, "FLYNC-BUS-MAJ-VAL-531", "longer than the cluster static_payload_length")


def test_negative_dynamic_frame_without_minislots():
    frame = _frame(name="Frame_Dynamic", length=32, timings=[_timing(slot_id=120, channel="A")])
    with pytest.raises(ValidationError) as exc_info:
        _cluster(frames=[frame], minislot_count=0)
    assert_single_error(exc_info, "FLYNC-BUS-MAJ-CONS-532", "declares no minislots")


def test_negative_frame_spanning_static_and_dynamic_segments():
    frame = _frame(timings=[_timing(slot_id=1, channel="A"), _timing(slot_id=120, channel="A")])
    with pytest.raises(ValidationError) as exc_info:
        _cluster(frames=[frame])
    assert_single_error(exc_info, "FLYNC-BUS-MAJ-CONS-530", "both in the static and the dynamic segment")


def test_negative_frame_channel_not_declared():
    frame = _frame(timings=[_timing(channel="B")])
    with pytest.raises(ValidationError) as exc_info:
        _cluster(frames=[frame], channels=["A"])
    assert_single_error(exc_info, "FLYNC-BUS-MAJ-REF-527", "uses channel(s)")


def test_negative_cluster_without_channels():
    with pytest.raises(ValidationError) as exc_info:
        _cluster(channels=[])
    assert_single_error(exc_info, "FLYNC-BUS-MAJ-REQ-526", "at least one physical channel")


def test_negative_base_cycle_above_cycle_count_max():
    frame = _frame(timings=[_timing(slot_id=3, base_cycle=10, cycle_repetition=16)])
    with pytest.raises(ValidationError) as exc_info:
        _cluster(frames=[frame], cycle_count_max=7)
    assert_single_error(exc_info, "FLYNC-BUS-MAJ-VAL-528", "above the cluster cycle_count_max")


def test_negative_cycle_repetition_above_cycle_count():
    frame = _frame(timings=[_timing(slot_id=3, cycle_repetition=16)])
    with pytest.raises(ValidationError) as exc_info:
        _cluster(frames=[frame], cycle_count_max=7)
    assert_single_error(exc_info, "FLYNC-BUS-MIN-VAL-529", "transmits only in base_cycle")


def test_negative_slot_collision_between_frames():
    first = _frame(name="Frame_A", timings=[_timing(slot_id=5)])
    second = _frame(name="Frame_B", timings=[_timing(slot_id=5, channel="B")])
    with pytest.raises(ValidationError) as exc_info:
        _cluster(frames=[first, second])
    assert_single_error(exc_info, "FLYNC-BUS-MAJ-UNIQ-534", "slot 5 on channel B in cycle 0")


def test_negative_message_id_on_static_frame():
    frame = _frame(timings=[_timing(slot_id=5)], message_id=1)
    with pytest.raises(ValidationError) as exc_info:
        _cluster(frames=[frame])
    assert_single_error(exc_info, "FLYNC-BUS-MIN-CONS-533", "dynamic-segment feature")


def test_negative_duplicate_frame_names():
    frames = [_frame(name="Same"), _frame(name="Same", timings=[_timing(slot_id=2)])]
    with pytest.raises(ValidationError) as exc_info:
        _cluster(frames=frames)
    assert_single_error(exc_info, "FLYNC-CMN-MAJ-UNIQ-009", "Duplicates found")


def test_negative_dynamic_slot_beyond_last_minislot():
    frame = _frame(length=8, timings=[_timing(slot_id=350, channel="A")])
    with pytest.raises(ValidationError) as exc_info:
        _cluster(frames=[frame])
    assert_single_error(exc_info, "FLYNC-BUS-MAJ-VAL-549", "beyond the last dynamic slot 349")


def test_warning_dynamic_frame_on_both_channels():
    frame = _frame(name="Frame_Dynamic", length=32, timings=[_timing(slot_id=120)])
    result = _validate(frames=[frame])
    assert_single_warning(result, "FLYNC-BUS-WARN-COMP-556", "on both channels")
