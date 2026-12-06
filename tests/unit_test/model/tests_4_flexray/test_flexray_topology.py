"""Tests for the runtime-derived FlexRay topology and its validation."""

from types import SimpleNamespace

import pytest
from pydantic_core import PydanticCustomError

from flync.model.flync_4_ecu.flexray_interface import FlexRayFrameRef, FlexRayInterface
from flync.model.flync_4_flexray import FlexRayCluster, FlexRayFrame, FlexRayFrameTiming
from flync.model.flync_4_topology.flexray_topology import (
    build_flexray_topologies,
    validate_flexray_topologies,
)
from tests.error_assertions import assert_bind_error


def _controller(name="ctrl", interfaces=None):
    return SimpleNamespace(name=name, flexray_interfaces=interfaces or [])


def _ecu(name, controllers):
    return SimpleNamespace(name=name, controllers=controllers)


def _model(ecus, clusters):
    channels = SimpleNamespace(flexray_clusters=clusters)
    return SimpleNamespace(ecus=ecus, communication=SimpleNamespace(channels=channels))


def _frame(name="Frame_1", slot_id=5, channel="AB"):
    return FlexRayFrame(
        name=name,
        length=8,
        timings=[FlexRayFrameTiming(slot_id=slot_id, channel=channel)],
    )


def _cluster(frames=None):
    return FlexRayCluster(
        name="A_FlexRay",
        cycle=0.005,
        macrotick_duration=1.375e-6,
        static_slot_count=91,
        static_payload_length=16,
        minislot_count=289,
        minislot_duration=5,
        frames=frames or [],
    )


def _iface(name, **kwargs):
    values = {
        "name": name,
        "bus_ref": "A_FlexRay",
        "key_slot_id": 1,
        "key_slot_usage": "startup_and_sync",
    }
    values.update(kwargs)
    return FlexRayInterface(**values)


def test_builds_two_node_topology():
    a = _iface("fr_a")
    b = _iface("fr_b", key_slot_id=2)
    model = _model(
        [_ecu("E1", [_controller("C1", [a])]), _ecu("E2", [_controller("C2", [b])])],
        [_cluster([_frame()])],
    )
    topologies, defs = build_flexray_topologies(model)
    validate_flexray_topologies(topologies, defs)
    assert len(topologies) == 1
    assert len(topologies[0].attachments) == 2
    assert {a.interface_name for a in topologies[0].startup_nodes} == {"fr_a", "fr_b"}


def test_unknown_cluster():
    a = _iface("fr_a", bus_ref="Missing")
    model = _model([_ecu("E1", [_controller("C1", [a])])], [_cluster([])])
    topologies, defs = build_flexray_topologies(model)
    with pytest.raises(PydanticCustomError) as exc_info:
        validate_flexray_topologies(topologies, defs)
    assert_bind_error(exc_info, "FLYNC-TOP-MAJ-REF-221", "unknown cluster")


def test_node_channel_not_on_cluster():
    a = _iface("fr_a", channels=["B"])
    cluster = FlexRayCluster(
        name="A_FlexRay",
        cycle=0.005,
        macrotick_duration=1.375e-6,
        static_slot_count=91,
        static_payload_length=16,
        minislot_count=0,
        minislot_duration=5,
        channels=["A"],
    )
    model = _model([_ecu("E1", [_controller("C1", [a])])], [cluster])
    topologies, defs = build_flexray_topologies(model)
    with pytest.raises(PydanticCustomError) as exc_info:
        validate_flexray_topologies(topologies, defs)
    assert_bind_error(exc_info, "FLYNC-TOP-MAJ-REF-534", "not declared on the cluster")


def test_duplicate_key_slot():
    a = _iface("fr_a", key_slot_id=1)
    b = _iface("fr_b", key_slot_id=1)
    model = _model(
        [_ecu("E1", [_controller("C1", [a])]), _ecu("E2", [_controller("C2", [b])])],
        [_cluster([_frame()])],
    )
    topologies, defs = build_flexray_topologies(model)
    with pytest.raises(PydanticCustomError) as exc_info:
        validate_flexray_topologies(topologies, defs)
    assert_bind_error(exc_info, "FLYNC-TOP-MAJ-UNIQ-537", "unique per channel")


def test_unknown_frame_reference():
    a = _iface("fr_a", sender_frames=[FlexRayFrameRef(frame_ref="Missing")])
    model = _model([_ecu("E1", [_controller("C1", [a])])], [_cluster([_frame()])])
    topologies, defs = build_flexray_topologies(model)
    with pytest.raises(PydanticCustomError) as exc_info:
        validate_flexray_topologies(topologies, defs)
    assert_bind_error(exc_info, "FLYNC-TOP-MAJ-REF-540", "unknown frame")


def test_frame_channel_not_reachable_by_node():
    a = _iface("fr_a", channels=["B"], sender_frames=[FlexRayFrameRef(frame_ref="Frame_A")])
    model = _model(
        [_ecu("E1", [_controller("C1", [a])])],
        [_cluster([_frame(name="Frame_A", slot_id=5, channel="A")])],
    )
    topologies, defs = build_flexray_topologies(model)
    with pytest.raises(PydanticCustomError) as exc_info:
        validate_flexray_topologies(topologies, defs)
    assert_bind_error(exc_info, "FLYNC-TOP-MAJ-CONS-541", "scheduled on channel(s)")


def test_sender_must_reach_every_frame_channel():
    a = _iface("fr_a", channels=["A"], sender_frames=[FlexRayFrameRef(frame_ref="Frame_AB")])
    model = _model(
        [_ecu("E1", [_controller("C1", [a])])],
        [_cluster([_frame(name="Frame_AB", slot_id=5, channel="AB")])],
    )
    topologies, defs = build_flexray_topologies(model)
    with pytest.raises(PydanticCustomError) as exc_info:
        validate_flexray_topologies(topologies, defs)
    assert_bind_error(exc_info, "FLYNC-TOP-MAJ-CONS-541", "scheduled on channel(s)")


def test_key_slot_outside_static_segment():
    a = _iface("fr_a", key_slot_id=120)
    model = _model([_ecu("E1", [_controller("C1", [a])])], [_cluster([_frame()])])
    topologies, defs = build_flexray_topologies(model)
    with pytest.raises(PydanticCustomError) as exc_info:
        validate_flexray_topologies(topologies, defs)
    assert_bind_error(exc_info, "FLYNC-TOP-MAJ-CONS-536", "outside the static segment")
