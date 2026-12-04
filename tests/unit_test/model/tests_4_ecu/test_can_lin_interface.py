"""Unit tests for the CAN and LIN controller interface models."""

import pytest
from pydantic import TypeAdapter, ValidationError

from flync.model.flync_4_ecu import ECU, CANPort, Controller, LINPort
from flync.model.flync_4_ecu.can_interface import CANFrameRef, CANInterface
from flync.model.flync_4_ecu.lin_interface import (
    AnyLINInterface,
    LINFrameRef,
    LINMasterInterface,
    LINSlaveInterface,
)
from tests.error_assertions import assert_single_error
from tests.model_builders import (
    make_bus_ecu_kwargs,
    make_can_interface,
    make_controller_metadata,
    make_ecu_metadata,
    make_lin_master_interface,
    make_lin_slave_interface,
)


def _can_forwarder(frame_ref=0x100, bus_ref="DiagCAN", egress_frame=0x200):
    """Build a CANFrameForwarder payload (validated from a dict) with a single CAN-frame egress."""
    return {
        "frame_ref": frame_ref,
        "id_format": "standard_11bit",
        "egresses": [{"egress_type": "can_frame", "bus_ref": bus_ref, "frame_ref": egress_frame, "id_format": "standard_11bit"}],
    }


def test_positive_can_interface_minimal():
    iface = make_can_interface(name="diag_can_iface", bus_ref="DiagCAN")
    assert iface.bus_ref == "DiagCAN"
    assert iface.sender_frames == []
    assert iface.receiver_frames == []
    assert iface.forwarder_frames == []
    assert isinstance(iface, CANInterface)


def test_positive_can_frame_ref_fields():
    ref = CANFrameRef(frame_ref=0x123, id_format="standard_11bit")
    assert ref.id_format == "standard_11bit"
    assert ref.frame_ref == 0x123
    assert isinstance(ref, CANFrameRef)


def test_positive_can_interface_with_sender_and_receiver_frames():
    iface = make_can_interface(
        name="pt_can_iface",
        bus_ref="PowertrainCAN",
        sender_frames=[CANFrameRef(frame_ref=0x100, id_format="standard_11bit")],
        receiver_frames=[CANFrameRef(frame_ref=0x200, id_format="standard_11bit")],
    )
    assert len(iface.sender_frames) == 1
    assert len(iface.receiver_frames) == 1
    assert isinstance(iface, CANInterface)


def test_positive_can_interface_unique_forwarder_frames():
    iface = make_can_interface(
        name="fwd_can_iface",
        bus_ref="DiagCAN",
        forwarder_frames=[_can_forwarder(frame_ref=0x100), _can_forwarder(frame_ref=0x101)],
    )
    assert len(iface.forwarder_frames) == 2
    assert isinstance(iface, CANInterface)


def test_positive_can_interface_model_validate():
    iface = CANInterface.model_validate({"name": "mv_can_iface"})
    assert isinstance(iface, CANInterface)


def test_negative_can_interface_duplicate_forwarder_frame_ref():
    forwarder_1 = _can_forwarder(frame_ref=0x100)
    forwarder_2 = _can_forwarder(frame_ref=0x100)
    with pytest.raises(ValidationError) as exc_info:
        make_can_interface(
            name="dup_fwd_iface",
            bus_ref="DiagCAN",
            forwarder_frames=[forwarder_1, forwarder_2],
        )

    assert_single_error(exc_info, "FLYNC-ECU-MAJ-UNIQ-058", "duplicate frame_ref(s) in forwarder_frames")


def test_positive_lin_master_minimal():
    master = make_lin_master_interface(
        name="body_lin_master",
        bus_ref="BodyLIN",
        lin_protocol="2.1",
        p2_min=50.0,
        st_min=10.0,
    )
    assert master.node_type == "master"
    assert master.bus_ref == "BodyLIN"
    assert master.sender_frames == []
    assert isinstance(master, LINMasterInterface)


def test_positive_lin_slave_minimal():
    slave = make_lin_slave_interface(
        name="body_lin_slave",
        bus_ref="BodyLIN",
        lin_protocol="2.1",
        configured_nad=0x20,
        initial_nad=0x20,
    )
    assert slave.node_type == "slave"
    assert slave.product_id is None
    assert slave.receiver_frames == []
    assert isinstance(slave, LINSlaveInterface)


def test_positive_lin_frame_ref_fields():
    ref = LINFrameRef(frame_ref=0x1A)
    assert ref.frame_ref == 0x1A
    assert isinstance(ref, LINFrameRef)


@pytest.mark.parametrize("protocol", ["1.3", "2.0", "2.1", "2.2A"])
def test_positive_lin_master_all_protocols(protocol):
    master = make_lin_master_interface(
        name=f"lin_master_{protocol}",
        bus_ref="BodyLIN",
        lin_protocol=protocol,
        p2_min=50.0,
        st_min=10.0,
    )
    assert master.lin_protocol == protocol
    assert isinstance(master, LINMasterInterface)


@pytest.mark.parametrize("nad", [0x00, 0x7F, 0xFF])
def test_positive_lin_slave_valid_nad_bounds(nad):
    slave = make_lin_slave_interface(
        name=f"lin_slave_{nad}",
        bus_ref="BodyLIN",
        lin_protocol="2.1",
        configured_nad=nad,
        initial_nad=nad,
    )
    assert slave.configured_nad == nad
    assert isinstance(slave, LINSlaveInterface)


def test_negative_lin_master_missing_timing():
    with pytest.raises(ValidationError) as exc_info:
        make_lin_master_interface(name="no_timing", bus_ref="BodyLIN", lin_protocol="2.1", p2_min=50.0)

    assert_single_error(exc_info, None, "st_min")


def test_negative_lin_invalid_protocol():
    with pytest.raises(ValidationError) as exc_info:
        make_lin_master_interface(name="bad_proto", bus_ref="BodyLIN", lin_protocol="9.9", p2_min=50.0, st_min=10.0)

    assert_single_error(exc_info, None, "Input should be")


@pytest.mark.parametrize(
    "bad_nad,expected_fragment",
    [
        pytest.param(-1, "greater than or equal to 0", id="too_low"),
        pytest.param(0x100, "less than or equal to 255", id="too_high"),
        pytest.param(999, "less than or equal to 255", id="way_high"),
    ],
)
def test_negative_lin_slave_nad_out_of_range(bad_nad, expected_fragment):
    with pytest.raises(ValidationError) as exc_info:
        make_lin_slave_interface(
            name="bad_nad",
            bus_ref="BodyLIN",
            lin_protocol="2.1",
            configured_nad=bad_nad,
            initial_nad=0x20,
        )

    assert_single_error(exc_info, None, expected_fragment)


def test_positive_any_lin_interface_discriminates_master():
    iface = TypeAdapter(AnyLINInterface).validate_python({"name": "m", "node_type": "master", "lin_protocol": "2.1", "p2_min": 50.0, "st_min": 10.0})
    assert isinstance(iface, LINMasterInterface)


def test_positive_any_lin_interface_discriminates_slave():
    iface = TypeAdapter(AnyLINInterface).validate_python(
        {"name": "s", "node_type": "slave", "lin_protocol": "2.1", "configured_nad": 1, "initial_nad": 1}
    )
    assert isinstance(iface, LINSlaveInterface)


def test_negative_any_lin_interface_unknown_node_type():
    adapter = TypeAdapter(AnyLINInterface)
    with pytest.raises(ValidationError) as exc_info:
        adapter.validate_python({"name": "x", "node_type": "gateway", "lin_protocol": "2.1"})

    assert_single_error(exc_info, None, "does not match any of the expected tags")


def _controller(*, can=(), lin=()):
    return Controller(name="c1", controller_metadata=make_controller_metadata(), can_interfaces=list(can), lin_interfaces=list(lin))


def _unwired_ecu(controller, **kwargs):
    """Build an ECU that has ports but no topology connection from them to the controller's CAN/LIN interfaces."""
    return ECU(
        name="E1",
        controllers=[controller],
        can_ports=[CANPort(name="P", transceiver={"type": "can"})],
        lin_ports=[LINPort(name="LP")],
        ecu_metadata=make_ecu_metadata(),
        **kwargs,
    )


def test_negative_can_interface_requires_port_connection():
    controller = _controller(can=[make_can_interface(name="no_port_iface", bus_ref="DiagCAN")])
    with pytest.raises(ValidationError) as exc_info:
        _unwired_ecu(controller)

    assert_single_error(exc_info, "FLYNC-ECU-MAJ-REQ-443", "no_port_iface")


def test_negative_lin_master_requires_port_connection():
    controller = _controller(lin=[make_lin_master_interface(name="m", bus_ref="BodyLIN", lin_protocol="2.1", p2_min=50.0, st_min=10.0)])
    with pytest.raises(ValidationError) as exc_info:
        _unwired_ecu(controller)

    assert_single_error(exc_info, "FLYNC-ECU-MAJ-REQ-443", "m")


def test_negative_lin_slave_requires_port_connection():
    controller = _controller(lin=[make_lin_slave_interface(name="s", bus_ref="BodyLIN", lin_protocol="2.1", configured_nad=1, initial_nad=1)])
    with pytest.raises(ValidationError) as exc_info:
        _unwired_ecu(controller)

    assert_single_error(exc_info, "FLYNC-ECU-MAJ-REQ-443", "s")


def test_positive_interfaces_with_port_connections_build():
    can = make_can_interface(name="can_iface", bus_ref="DiagCAN")
    master = make_lin_master_interface(name="lin_iface", bus_ref="BodyLIN", lin_protocol="2.1", p2_min=50.0, st_min=10.0)
    controller = _controller(can=[can], lin=[master])
    ecu = ECU(name="E1", controllers=[controller], ecu_metadata=make_ecu_metadata(), **make_bus_ecu_kwargs(controller))
    assert [p.name for p in ecu.can_ports] == ["c1_can_iface_port"]
    assert [p.name for p in ecu.lin_ports] == ["c1_lin_iface_port"]
