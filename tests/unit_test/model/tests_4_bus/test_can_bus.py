import pytest
from pydantic import ValidationError

from flync.model.flync_4_bus.can_bus import CANBus
from flync.model.flync_4_signal.frame import CANFDFrame, CANFrame, J1939Frame
from tests.error_assertions import assert_single_error


def _make_can_frame(
    name="frm",
    can_id=0x100,
    id_format="standard_11bit",
    length=8,
):
    return CANFrame(
        name=name,
        can_id=can_id,
        id_format=id_format,
        length=length,
    )


def _make_canfd_frame(name="fd_frm", can_id=0x100, id_format="standard_11bit", length=8):
    return CANFDFrame(name=name, can_id=can_id, id_format=id_format, length=length)


def _make_j1939_frame(name="j1939_frm", pdu_format=240, destination_type="global"):
    return J1939Frame(
        name=name,
        priority=3,
        pdu_format=pdu_format,
        pdu_specific=4,
        data_page=0,
        extended_data_page=0,
        destination_type=destination_type,
        length=8,
    )


def test_positive_can_bus_minimal():
    bus = CANBus(name="CAN_bus_1", baud_rate=500_000)
    assert bus.baud_rate == 500_000
    assert bus.fd_enabled is False
    assert bus.fd_baud_rate is None
    assert bus.frames == []
    assert isinstance(bus, CANBus)


def test_positive_can_bus_with_description():
    bus = CANBus(name="CAN_bus_desc", baud_rate=250_000, description="Body CAN bus")
    assert bus.description == "Body CAN bus"
    assert isinstance(bus, CANBus)


def test_positive_can_bus_with_version():
    bus = CANBus(name="CAN_bus_ver", baud_rate=500_000, version="1.0")
    assert bus.version == "1.0"
    assert isinstance(bus, CANBus)


def test_positive_can_bus_empty_version():
    bus = CANBus(name="CAN_bus_empty_ver", baud_rate=500_000)
    assert bus.version == ""
    assert isinstance(bus, CANBus)


@pytest.mark.parametrize(
    "baud_rate",
    [
        pytest.param(10_000, id="10k"),
        pytest.param(20_000, id="20k"),
        pytest.param(50_000, id="50k"),
        pytest.param(100_000, id="100k"),
        pytest.param(125_000, id="125k"),
        pytest.param(250_000, id="250k"),
        pytest.param(500_000, id="500k"),
        pytest.param(1_000_000, id="1M"),
    ],
)
def test_positive_can_bus_all_valid_baud_rates(baud_rate):
    bus = CANBus(name=f"CAN_br_{baud_rate}", baud_rate=baud_rate)
    assert bus.baud_rate == baud_rate
    assert isinstance(bus, CANBus)


@pytest.mark.parametrize(
    "fd_baud_rate",
    [
        pytest.param(500_000, id="500k"),
        pytest.param(1_000_000, id="1M"),
        pytest.param(2_000_000, id="2M"),
        pytest.param(4_000_000, id="4M"),
        pytest.param(5_000_000, id="5M"),
        pytest.param(8_000_000, id="8M"),
    ],
)
def test_positive_can_bus_all_valid_fd_data_rates(fd_baud_rate):
    bus = CANBus(
        name=f"CAN_fd_{fd_baud_rate}",
        baud_rate=500_000,
        fd_enabled=True,
        fd_baud_rate=fd_baud_rate,
    )
    assert bus.fd_baud_rate == fd_baud_rate
    assert isinstance(bus, CANBus)


def test_positive_can_bus_with_can_frame():
    frm = _make_can_frame("bus_frm_1")
    bus = CANBus(name="CAN_frm_bus", baud_rate=500_000, frames=[frm])
    assert len(bus.frames) == 1
    assert isinstance(bus, CANBus)


def test_positive_can_bus_fd_with_canfd_frame():
    fd_frm = _make_canfd_frame("bus_fd_frm", length=64)
    bus = CANBus(
        name="CAN_fd_bus",
        baud_rate=500_000,
        fd_enabled=True,
        fd_baud_rate=2_000_000,
        frames=[fd_frm],
    )
    assert len(bus.frames) == 1
    assert isinstance(bus, CANBus)


def test_positive_can_bus_model_validate():
    data = {"name": "CAN_mv_bus", "baud_rate": 250_000}
    bus = CANBus.model_validate(data)
    assert isinstance(bus, CANBus)


@pytest.mark.parametrize(
    "bad_baud",
    [
        pytest.param(9_600, id="9600"),
        pytest.param(300_000, id="300k"),
        pytest.param(0, id="zero"),
        pytest.param(2_000_000, id="2M_wrong_field"),
    ],
)
def test_negative_can_bus_invalid_baud_rate(bad_baud):
    with pytest.raises(ValidationError) as exc_info:
        CANBus(name=f"bad_br_{bad_baud}", baud_rate=bad_baud)
    assert_single_error(exc_info, None, "Input should be 10000, 20000, 50000, 100000, 125000, 250000, 500000 or 1000000")


def test_negative_can_bus_fd_enabled_missing_fd_baud_rate():
    with pytest.raises(ValidationError) as exc_info:
        CANBus(name="CAN_fd_no_rate", baud_rate=500_000, fd_enabled=True)
    assert_single_error(exc_info, "FLYNC-BUS-MAJ-REQ-050", "fd_baud_rate must be set")


def test_negative_can_bus_fd_baud_rate_without_fd_enabled():
    with pytest.raises(ValidationError) as exc_info:
        CANBus(
            name="CAN_rate_no_fd",
            baud_rate=500_000,
            fd_enabled=False,
            fd_baud_rate=2_000_000,
        )
    assert_single_error(exc_info, "FLYNC-BUS-MAJ-CONS-051", "fd_baud_rate must be None")


@pytest.mark.parametrize(
    "bad_fd_rate",
    [
        pytest.param(3_000_000, id="3M"),
        pytest.param(6_000_000, id="6M"),
        pytest.param(10_000_000, id="10M"),
    ],
)
def test_negative_can_bus_invalid_fd_baud_rate(bad_fd_rate):
    with pytest.raises(ValidationError) as exc_info:
        CANBus(
            name=f"bad_fd_br_{bad_fd_rate}",
            baud_rate=500_000,
            fd_enabled=True,
            fd_baud_rate=bad_fd_rate,
        )
    assert_single_error(exc_info, "FLYNC-BUS-MIN-VAL-052", "not a standard CAN FD data-phase rate")


def test_negative_can_bus_canfd_frame_without_fd_enabled():
    fd_frm = _make_canfd_frame("bad_fd_frm")
    with pytest.raises(ValidationError) as exc_info:
        CANBus(
            name="CAN_no_fd_bus",
            baud_rate=500_000,
            fd_enabled=False,
            frames=[fd_frm],
        )
    assert_single_error(exc_info, "FLYNC-BUS-MAJ-CONS-053", "fd_enabled is False")


def test_negative_can_bus_duplicate_can_ids():
    frm1 = _make_can_frame("unique_frm_a", can_id=0x100, id_format="standard_11bit")
    frm2 = _make_can_frame("unique_frm_b", can_id=0x100, id_format="standard_11bit")
    with pytest.raises(ValidationError) as exc_info:
        CANBus(name="CAN_dup_ids", baud_rate=500_000, frames=[frm1, frm2])
    assert_single_error(exc_info, "FLYNC-BUS-MAJ-UNIQ-054", "duplicate CAN identifier")


def test_positive_can_bus_same_id_different_format_is_allowed():
    frm1 = _make_can_frame("id_std", can_id=0x100, id_format="standard_11bit")
    frm2 = _make_can_frame("id_ext", can_id=0x100, id_format="extended_29bit")
    bus = CANBus(name="CAN_mixed_fmt", baud_rate=500_000, frames=[frm1, frm2])
    assert len(bus.frames) == 2


def test_positive_can_bus_with_j1939_frame_only():
    j1939 = _make_j1939_frame("bus_j1939")
    bus = CANBus(name="J1939_only", baud_rate=250_000, frames=[j1939])
    assert len(bus.frames) == 1
    assert isinstance(bus.frames[0], J1939Frame)


def test_positive_can_bus_mixed_j1939_and_can_frame():
    j1939 = _make_j1939_frame("bus_j1939")
    can = _make_can_frame("bus_can", can_id=0x100, id_format="extended_29bit")
    bus = CANBus(name="J1939_mixed", baud_rate=250_000, frames=[j1939, can])
    assert len(bus.frames) == 2


def test_positive_can_bus_mixed_frames_keep_concrete_types():
    j1939 = _make_j1939_frame("bus_j1939")
    can = _make_can_frame("bus_can", can_id=0x100, id_format="extended_29bit")
    can_fd = _make_canfd_frame("bus_can_fd", can_id=0x200, id_format="extended_29bit")
    bus = CANBus(name="J1939_mixed", baud_rate=250_000, fd_enabled=True, fd_baud_rate=5_000_000, frames=[j1939, can, can_fd])
    assert isinstance(bus.frames[0], J1939Frame)
    assert isinstance(bus.frames[1], CANFrame)
    assert isinstance(bus.frames[2], CANFDFrame)


def test_positive_can_bus_mixed_frames_from_dicts_resolve_concrete_types():
    bus = CANBus(
        name="J1939_mixed",
        baud_rate=250_000,
        fd_enabled=True,
        fd_baud_rate=5_000_000,
        frames=[
            {
                "name": "j1939",
                "type": "j1939",
                "priority": 3,
                "pdu_format": 240,
                "pdu_specific": 4,
                "data_page": 0,
                "extended_data_page": 0,
                "destination_type": "global",
                "length": 8,
            },
            {"name": "can", "type": "can", "can_id": 0x100, "id_format": "extended_29bit", "length": 8},
            {"name": "can_fd", "type": "can_fd", "can_id": 0x200, "id_format": "extended_29bit", "length": 64},
        ],
    )
    assert isinstance(bus.frames[0], J1939Frame)
    assert isinstance(bus.frames[1], CANFrame)
    assert isinstance(bus.frames[2], CANFDFrame)


def test_positive_can_bus_duplicate_can_id_check_ignores_j1939_frames():
    j1939_a = _make_j1939_frame("j1939_a")
    j1939_b = _make_j1939_frame("j1939_b")
    bus = CANBus(name="J1939_no_canid", baud_rate=250_000, frames=[j1939_a, j1939_b])
    assert len(bus.frames) == 2


def test_positive_can_bus_duplicate_can_id_still_detected_with_j1939_present():
    can1 = _make_can_frame("dup_can_1", can_id=0x100, id_format="extended_29bit")
    can2 = _make_can_frame("dup_can_2", can_id=0x100, id_format="extended_29bit")
    j1939 = _make_j1939_frame("j1939_frm")
    with pytest.raises(ValidationError) as exc_info:
        CANBus(name="CAN_dup_id_j1939", baud_rate=250_000, frames=[can1, can2, j1939])
    assert_single_error(exc_info, "FLYNC-BUS-MAJ-UNIQ-054", "duplicate CAN identifier")


def test_negative_can_bus_duplicate_j1939_frame_names():
    first = _make_j1939_frame("dup_j1939", pdu_format=240)
    second = _make_j1939_frame("dup_j1939", pdu_format=241)
    with pytest.raises(ValidationError) as exc_info:
        CANBus(name="J1939_dup_names", baud_rate=250_000, frames=[first, second])
    assert_single_error(exc_info, "FLYNC-BUS-MAJ-UNIQ-426", "duplicate J1939 frame name")


def test_positive_can_bus_duplicate_can_frame_names_allowed():
    shared_name = "shared_name"
    first = _make_can_frame(shared_name, can_id=0x100)
    second = _make_can_frame(shared_name, can_id=0x101)
    bus = CANBus(name="CAN_shared_names", baud_rate=500_000, frames=[first, second])
    assert len(bus.frames) == 2


def test_positive_can_bus_j1939_name_may_match_can_frame_name():
    shared_name = "shared_name"
    j1939 = _make_j1939_frame(shared_name)
    can = _make_can_frame(shared_name, can_id=0x100)
    bus = CANBus(name="J1939_shared_name", baud_rate=250_000, frames=[j1939, can])
    assert len(bus.frames) == 2
