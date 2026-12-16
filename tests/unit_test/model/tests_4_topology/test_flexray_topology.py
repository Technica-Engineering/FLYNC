"""The FlexRay wiring of the system topology (:mod:`~flync.model.flync_4_topology.flexray_topology`), checked on a whole system."""

from typing import Any, Optional

import pytest
from pydantic import ValidationError

from flync.core.utils.exceptions_handling import validate_with_policy
from flync.model.flync_4_bus import FlexRayCluster, FlexRayFrame, FlexRayFrameTiming
from flync.model.flync_4_communication.flync_channels import FLYNCChannelConfig
from flync.model.flync_4_communication.flync_communication import FLYNCCommunicationConfig
from flync.model.flync_4_ecu.controller import Controller
from flync.model.flync_4_ecu.ecu import ECU
from flync.model.flync_4_ecu.flexray_interface import FlexRayInterface
from flync.model.flync_4_ecu.flexray_port import FlexRayPort
from flync.model.flync_4_ecu.internal_topology import InternalTopology
from flync.model.flync_4_topology import FlexRayTopology, FLYNCTopology
from flync.model.flync_model import FLYNCModel
from tests.error_assertions import assert_no_findings, assert_single_error, assert_single_warning, assert_warnings
from tests.model_builders import make_controller_metadata, make_ecu_metadata, make_system_metadata

CLUSTER = "PT_FlexRay"


def _frame(name: str, slot_id: int, channel: str = "AB", **timing: Any) -> FlexRayFrame:
    return FlexRayFrame(name=name, length=8, timings=[FlexRayFrameTiming(slot_id=slot_id, channel=channel, **timing)])


def _default_frames() -> list[FlexRayFrame]:
    """A sync frame in each node's key slot (1, 2) and one data frame of node 1 (slot 5)."""
    return [_frame("Sync_1", 1), _frame("Sync_2", 2), _frame("Data_1", 5)]


def _cluster(frames: Optional[list[FlexRayFrame]] = None, **kwargs: Any) -> FlexRayCluster:
    values: dict[str, Any] = {
        "name": CLUSTER,
        "static_slot_count": 60,
        "static_payload_length": 16,
        "minislot_count": 289,
        "timing": {
            "cycle": 0.005,
            "macrotick_duration": 1e-6,
            "static_segment": {"slot_duration": 50, "action_point_offset": 2},
            "dynamic_segment": {"minislot_duration": 6, "action_point_offset": 2},
            "network_idle_time": 266,
            "symbol_window": 0,
        },
        "frames": _default_frames() if frames is None else frames,
    }
    values.update(kwargs)
    return FlexRayCluster(**values)


def _ref(slot_id: int, channel: str = "AB", **schedule: Any) -> dict[str, Any]:
    """A placement reference in *slot_id* on *channel*."""
    return {"slot_id": slot_id, "channel": channel, **schedule}


def _node_iface(index: int, sync_channel: str = "AB", data_channel: str = "AB", **kwargs: Any) -> FlexRayInterface:
    """Node *index* is a coldstart node with key slot *index*, sending ``Sync_<index>``; node 1 also sends ``Data_1`` (slot 5)."""
    values: dict[str, Any] = {
        "name": "fr",
        "key_slot_id": index,
        "key_slot_usage": "startup_and_sync",
        "sender_frames": [_ref(index, sync_channel), *([_ref(5, data_channel)] if index == 1 else [])],
        "receiver_frames": [] if index == 1 else [_ref(5, data_channel)],
    }
    values.update(kwargs)
    return FlexRayInterface(**values)


def _ecu(index: int, iface: Optional[FlexRayInterface] = None, channels: tuple[str, ...] = ("A", "B"), **port_kwargs: Any) -> ECU:
    """ECU ``ecu<index>`` whose FlexRay interface runs on one port per channel, named ``n<index>_<channel>``."""
    controller = Controller(name=f"c{index}", controller_metadata=make_controller_metadata(), flexray_interfaces=[iface or _node_iface(index)])
    ports = [FlexRayPort(name=f"n{index}_{channel.lower()}", channel=channel, **port_kwargs) for channel in channels]
    connections = [
        {"type": "ecu_port_to_controller_interface", "id": f"{port.name}_conn", "ecu_port": port.name, "controller_interface": "fr"}
        for port in ports
    ]
    return ECU(
        name=f"ecu{index}",
        controllers=[controller],
        ecu_metadata=make_ecu_metadata(),
        flexray_ports=ports,
        topology=InternalTopology.model_validate({"connections": connections}),
    )


def _wiring(ecus: list[ECU], cluster: str = CLUSTER) -> list[dict]:
    return [{"type": "flexray_cluster", "id": cluster, "nodes": [{"ecu_port": port.name} for ecu in ecus for port in ecu.flexray_ports]}]


def _model_data(
    ecus: Optional[list[ECU]] = None,
    cluster: Optional[FlexRayCluster] = None,
    wiring: Optional[list[dict]] = None,
    clusters_declared: bool = True,
) -> dict:
    ecus = ecus if ecus is not None else [_ecu(1), _ecu(2)]
    topology = FLYNCTopology(flexray_topology=FlexRayTopology.model_validate({"connections": wiring if wiring is not None else _wiring(ecus)}))
    channels = FLYNCChannelConfig(flexray_clusters=[cluster or _cluster()]) if clusters_declared else FLYNCChannelConfig()
    return {"ecus": ecus, "topology": topology, "metadata": make_system_metadata(), "communication": FLYNCCommunicationConfig(channels=channels)}


def _validate(**kwargs: Any):
    return validate_with_policy(FLYNCModel, _model_data(**kwargs), path=None)


# --- positive ---------------------------------------------------------------------------------------------------------------------------


def test_wired_ports_put_the_interfaces_on_the_cluster():
    result = _validate()
    assert_no_findings(result)

    model, _ = result
    conn = model.get_flexray_cluster_topology(CLUSTER)
    assert conn is not None
    assert conn._bus is model.communication.channels.flexray_clusters[0]
    assert [node.channel for node in conn.nodes] == ["A", "B", "A", "B"]
    assert [node.label for node in conn.nodes] == ["ecu1/n1_a", "ecu1/n1_b", "ecu2/n2_a", "ecu2/n2_b"]
    iface = model.ecus[0].controllers[0].flexray_interfaces[0]
    assert iface.bus_ref == CLUSTER
    assert iface.channels == ["A", "B"]
    assert [port.name for port in iface.ports] == ["n1_a", "n1_b"]
    assert model.ecus[0].flexray_ports[0].bus_name == CLUSTER
    assert conn.interfaces == [iface, model.ecus[1].controllers[0].flexray_interfaces[0]]
    assert len(conn.startup_nodes) == 2
    assert len(conn.sync_nodes) == 2
    assert conn.nodes[0].controller_name == "c1"
    assert model.get_flexray_cluster_topology("unknown") is None


def test_single_channel_cluster():
    frames = [_frame("Sync_1", 1, "A"), _frame("Sync_2", 2, "A"), _frame("Data_1", 5, "A")]
    ecus = [_ecu(1, _node_iface(1, "A", "A"), channels=("A",)), _ecu(2, _node_iface(2, "A", "A"), channels=("A",))]
    result = _validate(ecus=ecus, cluster=_cluster(frames, channels=["A"]))
    assert_no_findings(result)


def test_wakeup_channel_on_a_port_channel():
    assert_no_findings(_validate(ecus=[_ecu(1, _node_iface(1, wakeup_channel="B")), _ecu(2)]))


# --- ECU: ports and interfaces ----------------------------------------------------------------------------------------------------------


def test_two_ports_of_one_channel_for_one_interface_are_rejected():
    with pytest.raises(ValidationError) as exc_info:
        _ecu(1, channels=("A", "A"))
    assert_single_error(exc_info, "FLYNC-CMN-MAJ-UNIQ-009", "Duplicates found")  # the port names collide first

    controller = Controller(name="c1", controller_metadata=make_controller_metadata(), flexray_interfaces=[_node_iface(1)])
    ports = [FlexRayPort(name="p1", channel="A"), FlexRayPort(name="p2", channel="A")]
    connections = [
        {"type": "ecu_port_to_controller_interface", "id": f"{name}_conn", "ecu_port": name, "controller_interface": "fr"} for name in ("p1", "p2")
    ]
    ecu_metadata = make_ecu_metadata()
    topology = InternalTopology.model_validate({"connections": connections})
    with pytest.raises(ValidationError) as exc_info:
        ECU(name="ecu1", controllers=[controller], ecu_metadata=ecu_metadata, flexray_ports=ports, topology=topology)
    assert_single_error(exc_info, "FLYNC-ECU-MAJ-UNIQ-557", "two ports of channel A")


def test_interface_without_port_is_rejected():
    controller = Controller(name="c1", controller_metadata=make_controller_metadata(), flexray_interfaces=[_node_iface(1)])
    ecu_metadata = make_ecu_metadata()
    with pytest.raises(ValidationError) as exc_info:
        ECU(name="ecu1", controllers=[controller], ecu_metadata=ecu_metadata)
    assert_single_error(exc_info, "FLYNC-ECU-MAJ-REQ-443", "FlexRay interface 'fr'")


def test_wakeup_channel_without_port_is_rejected():
    iface = _node_iface(1, wakeup_channel="B")
    with pytest.raises(ValidationError) as exc_info:
        _ecu(1, iface, channels=("A",))
    assert_single_error(exc_info, "FLYNC-ECU-MAJ-CONS-537", "has no port on that channel")


def test_flexray_port_cannot_run_a_can_interface():
    controller = Controller(
        name="c1", controller_metadata=make_controller_metadata(), can_interfaces=[{"name": "can"}], flexray_interfaces=[_node_iface(1)]
    )
    connections = [
        {"type": "ecu_port_to_controller_interface", "id": "fr_conn", "ecu_port": "p1", "controller_interface": "fr"},
        {"type": "ecu_port_to_controller_interface", "id": "can_conn", "ecu_port": "p1", "controller_interface": "can"},
    ]
    ecu_metadata = make_ecu_metadata()
    topology = InternalTopology.model_validate({"connections": connections})
    flexray_port = FlexRayPort(name="p1", channel="A")
    with pytest.raises(ValidationError) as exc_info:
        ECU(
            name="ecu1",
            controllers=[controller],
            ecu_metadata=ecu_metadata,
            flexray_ports=[flexray_port],
            topology=topology,
        )
    assert_single_error(exc_info, "FLYNC-ECU-MAJ-COMP-487", "FlexRay port 'p1'")


# --- system topology --------------------------------------------------------------------------------------------------------------------


def test_unknown_cluster_is_rejected():
    ecus = [_ecu(1), _ecu(2)]
    data = _model_data(ecus=ecus, wiring=_wiring(ecus, "Other"))
    with pytest.raises(ValidationError) as exc_info:
        FLYNCModel.model_validate(data)
    assert_single_error(exc_info, "FLYNC-TOP-MAJ-REF-495", "names no FlexRay bus")


def test_can_port_on_a_flexray_cluster_is_rejected():
    ecus = [_ecu(1), _ecu(2)]
    can_ecu = ECU(
        name="ecu3",
        controllers=[Controller(name="c3", controller_metadata=make_controller_metadata(), can_interfaces=[{"name": "can"}])],
        ecu_metadata=make_ecu_metadata(),
        can_ports=[{"name": "can_p", "transceiver": {"type": "can"}}],
        topology=InternalTopology.model_validate(
            {"connections": [{"type": "ecu_port_to_controller_interface", "id": "c", "ecu_port": "can_p", "controller_interface": "can"}]}
        ),
    )
    wiring = _wiring(ecus)
    wiring[0]["nodes"].append({"ecu_port": "can_p"})
    data = _model_data(ecus=[*ecus, can_ecu], wiring=wiring)
    with pytest.raises(ValidationError) as exc_info:
        FLYNCModel.model_validate(data)
    assert_single_error(exc_info, "FLYNC-TOP-MAJ-COMP-492", "is a CAN port and cannot sit on FlexRay bus")


def test_plain_node_needs_no_key_slot():
    plain = _node_iface(3, key_slot_id=None, key_slot_usage="none", sender_frames=[], receiver_frames=[_ref(5)])
    assert_no_findings(_validate(ecus=[_ecu(1), _ecu(2), _ecu(3, plain)]))


def test_unwired_port_is_reported():
    ecus = [_ecu(1), _ecu(2)]
    wiring = [{"type": "flexray_cluster", "id": CLUSTER, "nodes": [{"ecu_port": name} for name in ("n1_a", "n1_b", "n2_a")]}]
    assert_single_warning(_validate(ecus=ecus, wiring=wiring), "FLYNC-TOP-WARN-STRUCT-497", "'n2_b'")


def test_cluster_cannot_be_verified_without_declarations():
    result = _validate(clusters_declared=False)
    assert_single_warning(result, "FLYNC-TOP-WARN-REF-222", "cannot be verified")


def test_unused_cluster_is_reported():
    assert_warnings(_validate(ecus=[], wiring=[]), "FLYNC-TOP-WARN-CONS-226")


def test_single_node_cluster_is_reported():
    frames = [_frame("Sync_1", 1), _frame("Data_1", 5)]
    result = _validate(ecus=[_ecu(1)], cluster=_cluster(frames))
    assert_single_warning(result, "FLYNC-TOP-WARN-CONS-550", "only a single attached node (ecu1/fr)")


def test_interface_on_two_clusters_is_rejected():
    ecus = [_ecu(1), _ecu(2)]
    wiring = [
        {"type": "flexray_cluster", "id": CLUSTER, "nodes": [{"ecu_port": "n1_a"}, {"ecu_port": "n2_a"}, {"ecu_port": "n2_b"}]},
        {"type": "flexray_cluster", "id": "Other", "nodes": [{"ecu_port": "n1_b"}]},
    ]
    other = _cluster([], name="Other")
    data = _model_data(ecus=ecus, wiring=wiring)
    data["communication"] = FLYNCCommunicationConfig(channels=FLYNCChannelConfig(flexray_clusters=[_cluster(), other]))
    with pytest.raises(ValidationError) as exc_info:
        FLYNCModel.model_validate(data)
    assert_single_error(exc_info, "FLYNC-TOP-MAJ-CONS-559", "has ports on cluster")


def test_port_on_undeclared_channel_is_rejected():
    frames = [_frame("Sync_1", 1, "A"), _frame("Sync_2", 2, "A"), _frame("Data_1", 5, "A")]
    ecus = [_ecu(1, _node_iface(1, "A", "A")), _ecu(2, _node_iface(2, "A", "A"))]
    data = _model_data(ecus=ecus, cluster=_cluster(frames, channels=["A"]))
    with pytest.raises(ValidationError) as exc_info:
        FLYNCModel.model_validate(data)
    assert_single_error(exc_info, "FLYNC-TOP-MAJ-REF-541", "'n1_b' of ECU 'ecu1' is on channel B")


def test_slow_bus_driver_is_rejected():
    ecus = [_ecu(1, transceiver={"max_baud_rate": 5_000_000}), _ecu(2)]
    data = _model_data(ecus=ecus)
    with pytest.raises(ValidationError) as exc_info:
        FLYNCModel.model_validate(data)
    assert_single_error(exc_info, "FLYNC-TOP-MAJ-COMP-558", "supports at most 5000000 bit/s")


def test_slow_cluster_accepts_slower_bus_drivers():
    ecus = [_ecu(1, transceiver={"max_baud_rate": 5_000_000}), _ecu(2, transceiver={"max_baud_rate": 5_000_000})]
    assert_no_findings(_validate(ecus=ecus, cluster=_cluster(baud_rate=5_000_000)))


# --- key slots and startup --------------------------------------------------------------------------------------------------------------


def test_key_slot_outside_static_segment_is_rejected():
    ecus = [_ecu(1, _node_iface(1, key_slot_id=61)), _ecu(2)]
    data = _model_data(ecus=ecus)
    with pytest.raises(ValidationError) as exc_info:
        FLYNCModel.model_validate(data)
    assert_single_error(exc_info, "FLYNC-TOP-MAJ-CONS-542", "outside the static segment")


def test_shared_key_slot_is_rejected():
    ecus = [_ecu(1), _ecu(2, _node_iface(2, key_slot_id=1))]
    data = _model_data(ecus=ecus)
    with pytest.raises(ValidationError) as exc_info:
        FLYNCModel.model_validate(data)
    assert_single_error(exc_info, "FLYNC-TOP-MAJ-UNIQ-543", "key slot 1 on channel A")


def test_sync_node_without_key_slot_frame_is_rejected():
    ecus = [_ecu(1), _ecu(2, _node_iface(2, sender_frames=[]))]
    data = _model_data(ecus=ecus)
    with pytest.raises(ValidationError) as exc_info:
        FLYNCModel.model_validate(data)
    assert_single_error(exc_info, "FLYNC-TOP-MAJ-CONS-560", "does not send a frame in its key slot 2")


def test_sync_frame_in_every_cycle_is_required():
    frames = [_frame("Sync_1", 1), _frame("Sync_2", 2, base_cycle=0, cycle_repetition=2), _frame("Data_1", 5)]
    ecus = [_ecu(1), _ecu(2, _node_iface(2, sender_frames=[_ref(2, cycle_repetition=2)]))]
    data = _model_data(ecus=ecus, cluster=_cluster(frames))
    with pytest.raises(ValidationError) as exc_info:
        FLYNCModel.model_validate(data)
    assert_single_error(exc_info, "FLYNC-TOP-MAJ-CONS-560", "in every cycle on channel(s) ['A', 'B']")


def test_single_startup_node_is_reported():
    ecus = [_ecu(1), _ecu(2, _node_iface(2, key_slot_usage="sync"))]
    assert_warnings(_validate(ecus=ecus), "FLYNC-TOP-WARN-CONS-545", "FLYNC-TOP-WARN-CONS-545")


def test_no_startup_node_is_reported():
    ecus = [_ecu(1, _node_iface(1, key_slot_usage="sync")), _ecu(2, _node_iface(2, key_slot_usage="sync"))]
    assert_warnings(_validate(ecus=ecus), "FLYNC-TOP-WARN-CONS-544", "FLYNC-TOP-WARN-CONS-544")


# --- frame references -------------------------------------------------------------------------------------------------------------------


def test_unknown_placement_reference_is_rejected():
    ecus = [_ecu(1), _ecu(2, _node_iface(2, receiver_frames=[_ref(5, base_cycle=1, cycle_repetition=2)]))]
    data = _model_data(ecus=ecus)
    with pytest.raises(ValidationError) as exc_info:
        FLYNCModel.model_validate(data)
    assert_single_error(
        exc_info,
        "FLYNC-TOP-MAJ-REF-546",
        "references slot 5, base_cycle 1, cycle_repetition 2, channel AB, where no frame is scheduled. Placements in slot 5: "
        "['slot 5, base_cycle 0, cycle_repetition 1, channel AB (Data_1)']",
    )


def test_reference_in_an_empty_slot_is_rejected():
    ecus = [_ecu(1), _ecu(2, _node_iface(2, receiver_frames=[_ref(9)]))]
    data = _model_data(ecus=ecus)
    with pytest.raises(ValidationError) as exc_info:
        FLYNCModel.model_validate(data)
    assert_single_error(exc_info, "FLYNC-TOP-MAJ-REF-546", "Placements in slot 9: none")


def test_reference_must_match_the_channel():
    frames = [_frame("Sync_1", 1), _frame("Sync_2", 2), _frame("Data_1", 5, "A")]
    data = _model_data(cluster=_cluster(frames))
    with pytest.raises(ValidationError) as exc_info:
        FLYNCModel.model_validate(data)
    assert_single_error(exc_info, "FLYNC-TOP-MAJ-REF-546", "slot 5, base_cycle 0, cycle_repetition 1, channel A (Data_1)")


def test_sender_must_reach_every_frame_channel():
    frames = [_frame("Sync_1", 1, "A"), _frame("Sync_2", 2), _frame("Data_1", 5)]
    ecus = [_ecu(1, _node_iface(1, sync_channel="A"), channels=("A",)), _ecu(2)]
    data = _model_data(ecus=ecus, cluster=_cluster(frames))
    with pytest.raises(ValidationError) as exc_info:
        FLYNCModel.model_validate(data)
    assert_single_error(
        exc_info,
        "FLYNC-TOP-MAJ-CONS-547",
        "sender_frames of node 'ecu1/fr' references slot 5, base_cycle 0, cycle_repetition 1, channel AB (frame 'Data_1'), "
        "but the node is attached to channel(s) ['A']",
    )


def test_receiver_needs_one_frame_channel():
    frames = [_frame("Sync_1", 1), _frame("Sync_2", 2, "B"), _frame("Data_1", 5)]
    result = _validate(ecus=[_ecu(1), _ecu(2, _node_iface(2, sync_channel="B"), channels=("B",))], cluster=_cluster(frames))
    # node 2 receives Data_1 (A and B) on B alone; channel A is then left with a single coldstart node
    assert_single_warning(result, "FLYNC-TOP-WARN-CONS-545", "only one startup (coldstart) node on channel A")


def test_receiver_on_a_channel_of_another_placement_is_rejected():
    frame = FlexRayFrame(name="Data_1", length=8, timings=[FlexRayFrameTiming(slot_id=5, channel="A"), FlexRayFrameTiming(slot_id=6, channel="B")])
    frames = [_frame("Sync_1", 1), _frame("Sync_2", 2), frame]
    ecu1 = _ecu(1, _node_iface(1, sender_frames=[_ref(1), _ref(5, "A"), _ref(6, "B")]))
    ecu3 = _ecu(3, _node_iface(3, key_slot_id=None, key_slot_usage="none", sender_frames=[], receiver_frames=[_ref(6, "B")]), channels=("A",))
    ecus = [ecu1, _ecu(2, _node_iface(2, data_channel="A")), ecu3]
    data = _model_data(ecus=ecus, cluster=_cluster(frames))
    with pytest.raises(ValidationError) as exc_info:
        FLYNCModel.model_validate(data)
    assert_single_error(exc_info, "FLYNC-TOP-MAJ-CONS-547", "receiver_frames of node 'ecu3/fr' references slot 6")


def test_placement_with_two_senders_is_rejected():
    ecus = [_ecu(1), _ecu(2, _node_iface(2, sender_frames=[_ref(2), _ref(5)], receiver_frames=[]))]
    data = _model_data(ecus=ecus)
    with pytest.raises(ValidationError) as exc_info:
        FLYNCModel.model_validate(data)
    assert_single_error(
        exc_info,
        "FLYNC-TOP-MAJ-UNIQ-561",
        "slot 5, base_cycle 0, cycle_repetition 1, channel AB (frame 'Data_1') is sent by both 'ecu1/fr' and 'ecu2/fr'",
    )


def test_placements_of_one_frame_may_have_different_senders():
    timings = [FlexRayFrameTiming(slot_id=5, cycle_repetition=2), FlexRayFrameTiming(slot_id=5, base_cycle=1, cycle_repetition=2)]
    frames = [_frame("Sync_1", 1), _frame("Sync_2", 2), FlexRayFrame(name="Data_1", length=8, timings=timings)]
    even, odd = _ref(5, cycle_repetition=2), _ref(5, base_cycle=1, cycle_repetition=2)
    ecus = [
        _ecu(1, _node_iface(1, sender_frames=[_ref(1), even], receiver_frames=[odd])),
        _ecu(2, _node_iface(2, sender_frames=[_ref(2), odd], receiver_frames=[even])),
    ]
    assert_no_findings(_validate(ecus=ecus, cluster=_cluster(frames)))


def test_sync_check_counts_only_referenced_placements():
    # Sync_2 is scheduled in every cycle, but node 2 only references its even-cycle placement.
    timings = [FlexRayFrameTiming(slot_id=2, cycle_repetition=2), FlexRayFrameTiming(slot_id=2, base_cycle=1, cycle_repetition=2)]
    frames = [_frame("Sync_1", 1), FlexRayFrame(name="Sync_2", length=8, timings=timings), _frame("Data_1", 5)]
    ecus = [_ecu(1), _ecu(2, _node_iface(2, sender_frames=[_ref(2, cycle_repetition=2)]))]
    data = _model_data(ecus=ecus, cluster=_cluster(frames))
    with pytest.raises(ValidationError) as exc_info:
        FLYNCModel.model_validate(data)
    assert_single_error(exc_info, "FLYNC-TOP-MAJ-CONS-560", "does not send a frame in its key slot 2 in every cycle")


def test_received_placement_without_sender_is_reported():
    frames = [*_default_frames(), _frame("Orphan", 9)]
    ecus = [_ecu(1), _ecu(2, _node_iface(2, receiver_frames=[_ref(9)]))]
    result = _validate(ecus=ecus, cluster=_cluster(frames))
    assert_single_warning(result, "FLYNC-TOP-WARN-CONS-562", "receives slot 9, base_cycle 0, cycle_repetition 1, channel AB (frame 'Orphan')")
