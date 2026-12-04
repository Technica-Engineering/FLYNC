"""Tests for flync_converter.converters.ldf.

Each test builds a validated FLYNC model with one LIN bus and parses the written LDF back with ldfparser.
"""

from types import SimpleNamespace
from typing import Optional

import ldfparser
import pytest

from flync.model.flync_4_bus.lin_bus import LINBus, LINScheduleEntry, LINScheduleTable
from flync.model.flync_4_communication.flync_channels import FLYNCChannelConfig
from flync.model.flync_4_communication.flync_communication import FLYNCCommunicationConfig
from flync.model.flync_4_ecu import ECU, Controller
from flync.model.flync_4_ecu.lin_interface import LINFrameRef, LINMasterInterface, LINSlaveInterface
from flync.model.flync_4_signal import StandardPDU
from flync.model.flync_4_signal.frame import LINFrame
from flync.model.flync_4_signal.pdu import ContainerPDU, ContainerPDUHeader, PDUInstance
from flync.model.flync_4_signal.signal import Signal, SignalDataType, SignalInstance
from flync.model.flync_4_signal.value_encoding import TextEntry, TextTable
from flync_converter.base import ConverterConfig, ConverterReport
from flync_converter.converters.ldf import LdfConverter, write_ldf_files
from flync_converter.converters.ldf.encoder import _output_file
from flync_converter.registry import ConverterFactoryRegistry
from tests.model_builders import (
    make_bus_ecu_kwargs,
    make_controller_metadata,
    make_ecu_metadata,
    make_lin_master_interface,
    make_lin_slave_interface,
    make_model,
)

BUS = "BodyLIN"
CMD_ID = 0x10
STATUS_ID = 0x20


def _refs(*lin_ids: int) -> list:
    return [LINFrameRef(frame_ref=lin_id) for lin_id in lin_ids]


def _master(sender=(CMD_ID,), receiver=(STATUS_ID,)) -> LINMasterInterface:
    return make_lin_master_interface(
        name="lin0", bus_ref=BUS, lin_protocol="2.1", p2_min=0, st_min=0, sender_frames=_refs(*sender), receiver_frames=_refs(*receiver)
    )


def _slave(nad: int, sender=(), receiver=(CMD_ID,), **fields) -> LINSlaveInterface:
    return make_lin_slave_interface(
        name="lin0",
        bus_ref=BUS,
        lin_protocol="2.1",
        configured_nad=nad,
        initial_nad=nad,
        sender_frames=_refs(*sender),
        receiver_frames=_refs(*receiver),
        **fields,
    )


def _ecu(name: str, iface) -> ECU:
    controller = Controller(name=f"{name}_ctrl", controller_metadata=make_controller_metadata(), ethernet_interfaces=[], lin_interfaces=[iface])
    return ECU(name=name, controllers=[controller], **make_bus_ecu_kwargs(controller), ecu_metadata=make_ecu_metadata())


def _signal(name: str, bits: int, position: Optional[int], endianness: str = "LE", **fields) -> SignalInstance:
    fields.setdefault("data_type", SignalDataType.UINT16 if bits > 8 else SignalDataType.UINT8)
    return SignalInstance(signal=Signal(name=name, bit_length=bits, **fields), bit_position=position, endianness=endianness)


def _cmd_signals() -> list:
    mode = TextTable(entries=[TextEntry(value=0, label="Off"), TextEntry(from_value=1, to_value=2, label="On")])
    return [
        _signal("Speed", 16, 0, factor=0.01, unit="km/h", initial_value=5),
        _signal("Mode", 4, 16, value_encoding=mode),
    ]


def _status_signals() -> list:
    return [_signal("Position", 8, 0), _signal("Serial", 16, 8, data_type=SignalDataType.BYTEARRAY, initial_value=b"\x01\x02")]


def _model(cmd_signals: Optional[list] = None, master=None, slaves=None, extra_frames=(), schedule=None, buses=None):
    pdus = [
        StandardPDU(name="CmdPdu", length=5, signals=cmd_signals if cmd_signals is not None else _cmd_signals()),
        StandardPDU(name="StatusPdu", length=3, signals=_status_signals()),
    ]
    frames = [
        LINFrame(name="MasterCmd", lin_id=CMD_ID, length=5, packed_pdus=[PDUInstance(pdu_ref="CmdPdu", bit_position=0)]),
        LINFrame(name="SeatStatus", lin_id=STATUS_ID, length=4, packed_pdus=[PDUInstance(pdu_ref="StatusPdu", bit_position=8)]),
        *extra_frames,
    ]
    tables = (
        schedule
        if schedule is not None
        else [
            LINScheduleTable(
                name="Normal", entries=[LINScheduleEntry(frame_name="MasterCmd", period=10), LINScheduleEntry(frame_name="SeatStatus", period=20)]
            )
        ]
    )
    bus = LINBus(name=BUS, baud_rate=19200, lin_protocol_version="2.1", lin_language_version="2.1", frames=frames, schedule_tables=tables)
    ecus = [_ecu("Gateway", master or _master())] if master is not False else []
    for name, iface in slaves or [
        ("SeatLeft", _slave(1, sender=(STATUS_ID,), product_id="0x1E, 0x2")),
        ("SeatRight", _slave(2, receiver=(CMD_ID, STATUS_ID), product_id="0x1E, 0x3")),
    ]:
        ecus.append(_ecu(name, iface))
    channels = FLYNCChannelConfig(lin_buses=buses or [bus], pdus=pdus)
    return make_model(ecus=ecus, communication=FLYNCCommunicationConfig(channels=channels))


def _write_and_parse(tmp_path, model, report=None):
    written = write_ldf_files(model, str(tmp_path), report or ConverterReport())
    assert written == [tmp_path / f"{BUS}.ldf"]
    return ldfparser.parse_ldf(str(written[0]))


class TestLdfContent:
    """The LDF written for a valid bus parses back with the model's content."""

    def test_header_and_nodes(self, tmp_path):
        ldf = _write_and_parse(tmp_path, _model())

        assert str(ldf.get_protocol_version()) == "2.1"
        assert ldf.get_baudrate() == 19200
        assert ldf.get_master().name == "Gateway"
        assert ldf.get_master().timebase == pytest.approx(0.005)
        assert [slave.name for slave in ldf.get_slaves()] == ["SeatLeft", "SeatRight"]

    def test_frames_have_their_publisher_and_signal_offsets(self, tmp_path):
        ldf = _write_and_parse(tmp_path, _model())

        cmd = ldf.get_unconditional_frame("MasterCmd")
        status = ldf.get_unconditional_frame("SeatStatus")
        assert (cmd.frame_id, cmd.publisher.name, cmd.length) == (CMD_ID, "Gateway", 5)
        assert (status.frame_id, status.publisher.name, status.length) == (STATUS_ID, "SeatLeft", 4)
        assert [(offset, sig.name) for offset, sig in cmd.signal_map] == [(0, "Speed"), (16, "Mode")]
        assert [(offset, sig.name) for offset, sig in status.signal_map] == [(8, "Position"), (16, "Serial")]

    def test_frame_the_master_sends_is_published_by_the_master(self, tmp_path):
        slaves = [("SeatLeft", _slave(1, product_id="0x1E, 0x2")), ("SeatRight", _slave(2, product_id="0x1E, 0x3"))]

        ldf = _write_and_parse(tmp_path, _model(master=_master(sender=(CMD_ID, STATUS_ID), receiver=()), slaves=slaves))

        assert ldf.get_unconditional_frame("SeatStatus").publisher.name == "Gateway"
        assert ldf.get_signal("Position").publisher.name == "Gateway"

    def test_frame_a_slave_sends_to_a_slave_has_no_master_subscriber(self, tmp_path):
        ldf = _write_and_parse(tmp_path, _model(master=_master(receiver=())))

        status = ldf.get_unconditional_frame("SeatStatus")
        assert status.publisher.name == "SeatLeft"
        assert [node.name for node in ldf.get_signal("Position").subscribers] == ["SeatRight"]

    def test_signals_have_subscribers_and_initial_values(self, tmp_path):
        ldf = _write_and_parse(tmp_path, _model())

        speed = ldf.get_signal("Speed")
        serial = ldf.get_signal("Serial")
        assert speed.publisher.name == "Gateway"
        assert sorted(node.name for node in speed.subscribers) == ["SeatLeft", "SeatRight"]
        assert speed.init_value == 5
        assert serial.is_array()
        assert serial.init_value == [1, 2]
        assert sorted(node.name for node in serial.subscribers) == ["Gateway", "SeatRight"]

    def test_signal_encodings(self, tmp_path):
        ldf = _write_and_parse(tmp_path, _model())

        speed = ldf.get_signal("Speed")
        assert speed.encoding_type.decode(1000, speed) == pytest.approx(10.0)
        assert speed.encoding_type.get_converters()[0].unit == "km/h"
        mode = ldf.get_signal("Mode")
        assert [mode.encoding_type.decode(raw, mode) for raw in (0, 1, 2)] == ["Off", "On", "On"]
        assert ldf.get_signal("Position").encoding_type is None

    def test_node_attributes_and_schedule(self, tmp_path):
        ldf = _write_and_parse(tmp_path, _model())

        left = ldf.get_slave("SeatLeft")
        assert (left.configured_nad, left.initial_nad) == (1, 1)
        assert (left.product_id.supplier_id, left.product_id.function_id) == (0x1E, 0x2)
        table = ldf.get_schedule_table("Normal")
        assert [(entry.frame.name, entry.delay) for entry in table.schedule] == [
            ("MasterCmd", pytest.approx(0.01)),
            ("SeatStatus", pytest.approx(0.02)),
        ]


class TestLdfReport:
    """Content LDF cannot hold is left out of the file and recorded in the report."""

    def test_bus_without_master_writes_no_file(self, tmp_path):
        report = ConverterReport()

        assert write_ldf_files(_model(master=False, schedule=[]), str(tmp_path), report) == []
        assert report.as_mapping()["skipped"] == [
            {"item": f"lin_buses.{BUS}", "reason": "an LDF needs the master node; no LINMasterInterface is attached to the bus"},
        ]

    def test_frame_without_publisher_is_dropped_with_its_schedule_entry(self, tmp_path):
        orphan = LINFrame(name="Orphan", lin_id=0x30, length=1)
        schedule = [
            LINScheduleTable(
                name="Normal",
                entries=[
                    LINScheduleEntry(frame_name="MasterCmd", period=10),
                    LINScheduleEntry(frame_name="SeatStatus", period=20),
                    LINScheduleEntry(frame_name="Orphan", period=10),
                ],
            )
        ]
        report = ConverterReport()

        ldf = _write_and_parse(tmp_path, _model(extra_frames=[orphan], schedule=schedule), report)

        assert [frame.name for frame in ldf.get_unconditional_frames()] == ["MasterCmd", "SeatStatus"]
        assert [entry.frame.name for entry in ldf.get_schedule_table("Normal").schedule] == ["MasterCmd", "SeatStatus"]
        assert report.as_mapping()["skipped"] == [
            {"item": f"lin_buses.{BUS}.frames.Orphan", "reason": "no LIN interface lists the frame in sender_frames"},
            {"item": f"lin_buses.{BUS}.schedule_tables.Normal.Orphan", "reason": "frame is not written to the LDF"},
        ]

    @pytest.mark.parametrize(
        "instance, reason",
        [
            (_signal("Big", 8, 0, endianness="BE"), "LIN signals are little-endian"),
            (_signal("Ratio", 32, 0, data_type=SignalDataType.FLOAT32), "LDF has no floating point signals"),
            (_signal("Wide", 24, 0, data_type=SignalDataType.UINT32), "LDF scalar signals are at most 16 bits"),
        ],
    )
    def test_unsupported_signal_is_left_out(self, tmp_path, instance, reason):
        report = ConverterReport()

        kept = _signal("Kept", 8, 32)

        ldf = _write_and_parse(tmp_path, _model(cmd_signals=[instance, kept]), report)

        assert instance.signal.name not in [sig.name for sig in ldf.get_signals()]
        assert report.as_mapping()["unsupported"] == [{"item": f"pdus.CmdPdu.signals.{instance.signal.name}", "reason": reason}]

    def test_missing_product_id_is_written_as_zero(self, tmp_path):
        slaves = [("SeatLeft", _slave(1, sender=(STATUS_ID,)))]
        report = ConverterReport()

        ldf = _write_and_parse(tmp_path, _model(slaves=slaves), report)

        product_id = ldf.get_slave("SeatLeft").product_id
        assert (product_id.supplier_id, product_id.function_id) == (0, 0)
        assert report.as_mapping()["skipped"] == [
            {"item": f"lin_buses.{BUS}.slaves.SeatLeft.product_id", "reason": "no product_id; written as 0x0000, 0x0000"},
        ]

    def test_frame_two_slaves_send_is_written_with_the_first(self, tmp_path):
        slaves = [
            ("SeatLeft", _slave(1, sender=(STATUS_ID,), product_id="0x1E, 0x2")),
            ("SeatRight", _slave(2, sender=(STATUS_ID,), product_id="0x1E, 0x3")),
        ]
        report = ConverterReport()

        ldf = _write_and_parse(tmp_path, _model(slaves=slaves), report)

        assert ldf.get_unconditional_frame("SeatStatus").publisher.name == "SeatLeft"
        assert report.as_mapping()["unsupported"] == [
            {"item": f"lin_buses.{BUS}.frames.SeatStatus.publishers", "reason": "an unconditional frame has one publisher; written with 'SeatLeft'"},
        ]

    def test_signal_without_bit_position_is_left_out(self, tmp_path):
        report = ConverterReport()

        ldf = _write_and_parse(tmp_path, _model(cmd_signals=[_signal("Loose", 8, None), _signal("Kept", 8, 8)]), report)

        assert [(offset, sig.name) for offset, sig in ldf.get_unconditional_frame("MasterCmd").signal_map] == [(8, "Kept")]
        assert report.as_mapping()["unsupported"] == [{"item": "pdus.CmdPdu.signals.Loose", "reason": "the signal has no bit position in the PDU"}]

    def test_pdu_without_bit_position_is_left_out(self, tmp_path):
        loose = LINFrame(name="Loose", lin_id=0x30, length=5, packed_pdus=[PDUInstance(pdu_ref="CmdPdu")])
        schedule = [
            LINScheduleTable(
                name="Normal",
                entries=[
                    LINScheduleEntry(frame_name="MasterCmd", period=10),
                    LINScheduleEntry(frame_name="SeatStatus", period=20),
                    LINScheduleEntry(frame_name="Loose", period=10),
                ],
            )
        ]
        report = ConverterReport()

        ldf = _write_and_parse(tmp_path, _model(master=_master(sender=(CMD_ID, 0x30)), extra_frames=[loose], schedule=schedule), report)

        assert [frame.name for frame in ldf.get_unconditional_frames()] == ["MasterCmd", "SeatStatus"]
        assert report.as_mapping()["unsupported"] == [
            {"item": f"lin_buses.{BUS}.frames.Loose.CmdPdu", "reason": "the PDU has no bit position in the frame"},
        ]

    def test_ethernet_pdu_containers_are_reported(self, tmp_path):
        model = _model()
        header = ContainerPDUHeader.model_construct(id_length_bits=16, length_field_bits=16)
        container = ContainerPDU.model_construct(name="Box", length=8, pdu_id=0, header=header, contained_pdus=[], type="container")
        channels = model.communication.channels.model_copy(update={"ethernet_pdu_containers": [container]})
        report = ConverterReport()

        write_ldf_files(SimpleNamespace(communication=SimpleNamespace(channels=channels), ecus=model.ecus), str(tmp_path), report)

        assert report.as_mapping()["unsupported"] == [{"item": "ethernet_pdu_containers.Box", "reason": "LDF describes LIN buses only"}]

    def test_signed_signal_is_written_unsigned(self, tmp_path):
        report = ConverterReport()
        temp = _signal("Temp", 8, 0, data_type=SignalDataType.INT8, initial_value=-1)

        ldf = _write_and_parse(tmp_path, _model(cmd_signals=[temp]), report)

        assert ldf.get_signal("Temp").width == 8
        assert ldf.get_signal("Temp").init_value == 0xFF
        assert report.as_mapping()["skipped"] == [
            {"item": "pdus.CmdPdu.signals.Temp.data_type", "reason": "LDF signals are unsigned; written as an unsigned raw value"},
        ]


class TestLdfFiles:
    """Output file naming and converter registration."""

    def test_exact_file_path_for_one_bus(self, tmp_path):
        target = tmp_path / "out" / "body.ldf"

        assert write_ldf_files(_model(), str(target)) == [target]
        assert target.is_file()

    @pytest.mark.parametrize(
        "configured, bus_count, expected",
        [
            ("out", 2, "out/{bus}.ldf"),
            ("out/body.ldf", 1, "out/body.ldf"),
            ("out/body.ldf", 2, "out/body_{bus}.ldf"),
        ],
    )
    def test_output_file_name(self, tmp_path, configured, bus_count, expected):
        assert _output_file(tmp_path / configured, BUS, bus_count) == tmp_path / expected.format(bus=BUS)

    def test_converter_writes_through_config(self, tmp_path):
        converter = LdfConverter(ConverterConfig(config_path=str(tmp_path)))

        converter.encode(_model())

        assert (tmp_path / f"{BUS}.ldf").is_file()
        assert not converter.can_decode()
        with pytest.raises(NotImplementedError):
            converter.decode()

    def test_registered_as_builtin(self):
        registry = ConverterFactoryRegistry()
        registry.load_builtin()
        registry.load_plugins()

        assert isinstance(registry["ldf"], LdfConverter)
