from ipaddress import IPv4Address

import pytest
from pydantic import ValidationError

from flync.model.flync_4_bus.can_bus import CANBus
from flync.model.flync_4_bus.lin_bus import LINBus
from flync.model.flync_4_communication.flync_channels import FLYNCChannelConfig
from flync.model.flync_4_communication.flync_communication import FLYNCCommunicationConfig
from flync.model.flync_4_ecu import EthernetInterface, EthernetInterfaceConfig, SocketTCP, VirtualControllerInterface
from flync.model.flync_4_ecu.can_interface import CANFrameRef
from flync.model.flync_4_ecu.controller import Controller
from flync.model.flync_4_ecu.ecu import ECU
from flync.model.flync_4_ecu.ethernet_port import EthernetPort
from flync.model.flync_4_ecu.internal_topology import ECUPortToControllerInterface, InternalTopology
from flync.model.flync_4_ecu.phy import BASET1
from flync.model.flync_4_ecu.socket_container import SocketContainer
from flync.model.flync_4_ecu.sockets import IPv4AddressEndpoint
from flync.model.flync_4_metadata.metadata import BaseVersion, ECUMetadata, EmbeddedMetadata, SystemMetadata
from flync.model.flync_4_signal.frame import CANFrame, LINFrame
from flync.model.flync_4_signal.pdu import PDUInstance, StandardPDU
from flync.model.flync_4_signal.pdu_deployment import PDUReceiver, PDUSender
from flync.model.flync_4_signal.signal import Signal, SignalDataType, SignalInstance
from flync.model.flync_4_topology import EthernetTopology, FLYNCTopology
from flync.model.flync_model import FLYNCModel
from tests.error_assertions import assert_single_error
from tests.model_builders import make_bus_ecu_kwargs, make_can_interface, make_lin_master_interface, with_bus_wiring

_STANDALONE_VERSION = BaseVersion(version="0.16.0")
_EMPTY_TOPOLOGY = FLYNCTopology(ethernet_topology=EthernetTopology(connections=[]))
_SYSTEM_METADATA = SystemMetadata(
    type="system",
    release=_STANDALONE_VERSION,
    author="TestTeam",
    compatible_flync_version=_STANDALONE_VERSION,
)
_EMPTY_COMMUNICATION = FLYNCCommunicationConfig(channels=FLYNCChannelConfig())


def _make_ecu_with_deployment(deployment) -> ECU:
    """Build a minimal single-controller ECU with one Ethernet socket carrying ``deployment``."""
    eth_iface = EthernetInterface(
        name="ETH_IF_1",
        interface_config=EthernetInterfaceConfig(
            virtual_interfaces=[
                VirtualControllerInterface(
                    name="VLAN_1",
                    vlanid=0,
                    addresses=[
                        IPv4AddressEndpoint(
                            address="192.168.1.10",
                            ipv4netmask=IPv4Address("255.255.255.0"),
                            sockets=[],
                        )
                    ],
                    multicast=[],
                )
            ],
        ),
        sockets=[
            SocketContainer(
                name="ETH_CONTAINER_1",
                vlan_id=0,
                sockets=[
                    SocketTCP(
                        name="ETH_SOCKET_1",
                        endpoint_address="192.168.1.10",
                        port_no=2000,
                        tcp_profile=0,
                        deployments=[deployment],
                    )
                ],
            )
        ],
    )
    controller = Controller(
        name="CTRL1",
        controller_metadata=EmbeddedMetadata(
            type="embedded",
            author="TestTeam",
            target_system="Device1",
            compatible_flync_version=_STANDALONE_VERSION,
        ),
        ethernet_interfaces=[eth_iface],
    )
    port = EthernetPort(name="CTRL1_ETH_IF_1_port", mdi_config=BASET1())
    ecu_topology = InternalTopology(
        connections=[
            ECUPortToControllerInterface(
                id="conn_ctrl1_eth_if_1",
                ecu_port=port.name,
                controller_interface="ETH_IF_1",
                controller="CTRL1",
            )
        ]
    )
    return ECU(
        name="ECU1",
        controllers=[controller],
        ethernet_ports=[port],
        topology=ecu_topology,
        ecu_metadata=ECUMetadata(type="ecu", author="TestTeam", compatible_flync_version=_STANDALONE_VERSION),
    )


def test_receiver_invalid_pdu():
    """A PDUReceiver deployment referencing a PDU that does not exist must be rejected."""
    ecu = _make_ecu_with_deployment(PDUReceiver(pdu_ref="NonExistentPDU"))
    wiring = with_bus_wiring(_EMPTY_TOPOLOGY, [ecu])
    with pytest.raises(ValidationError) as exc_info:
        FLYNCModel(ecus=[ecu], topology=wiring, metadata=_SYSTEM_METADATA, communication=_EMPTY_COMMUNICATION)
    assert_single_error(exc_info, "FLYNC-CMN-MAJ-REF-175", "pdu_ref 'NonExistentPDU'")


def test_sender_invalid_pdu():
    """A PDUSender deployment referencing a PDU that does not exist must be rejected."""
    ecu = _make_ecu_with_deployment(PDUSender(pdu_ref="NonExistentPDU"))
    wiring = with_bus_wiring(_EMPTY_TOPOLOGY, [ecu])
    with pytest.raises(ValidationError) as exc_info:
        FLYNCModel(ecus=[ecu], topology=wiring, metadata=_SYSTEM_METADATA, communication=_EMPTY_COMMUNICATION)
    assert_single_error(exc_info, "FLYNC-CMN-MAJ-REF-175", "pdu_ref 'NonExistentPDU'")


def test_invalid_lin_frame_in_can_interface():
    """Test CAN interface incorrectly configured with a LIN frame

    The frame id only resolves on the LIN bus, so referencing it from a CAN interface must not resolve. The check
    is workspace-level (it needs the bus catalog), hence the full model.
    """
    speed_signal = Signal(name="VehicleSpeed", bit_length=16, data_type=SignalDataType.UINT16)
    speed_instance = SignalInstance(signal=speed_signal, bit_position=0)
    pdu = StandardPDU(name="PDU_EngineStatus", length=4, signals=[speed_instance])
    pdu_inst = PDUInstance(pdu_ref=pdu.name)
    lin_frame = LINFrame(name="LIN_EngineFrame", length=8, lin_id=0x12, packed_pdus=[pdu_inst])
    can_frame = CANFrame(name="CAN_EngineFrame", length=8, can_id=0x100, id_format="standard_11bit", packed_pdus=[pdu_inst])

    can_bus = CANBus(name="CAN0", baud_rate=500000, frames=[can_frame])
    lin_bus = LINBus(name="LIN0", lin_protocol_version="2.0", lin_language_version="2.0", baud_rate=19200, frames=[lin_frame])

    # The LIN frame id is declared on LIN0 only - asking for it on the CAN bus cannot resolve.
    can_interface = make_can_interface(
        name="CAN0_IF", bus_ref="CAN0", receiver_frames=[CANFrameRef(frame_ref=lin_frame.lin_id, id_format="standard_11bit")]
    )
    controller = Controller(
        name="EngineController",
        controller_metadata=EmbeddedMetadata(
            type="embedded",
            author="test_team",
            compatible_flync_version=BaseVersion(version_schema="semver", version="0.16.0"),
            target_system="my_system",
        ),
        can_interfaces=[can_interface],
    )
    ecu = ECU(
        name="ECU1",
        controllers=[controller],
        **make_bus_ecu_kwargs(controller),
        ecu_metadata=ECUMetadata(type="ecu", author="test_team", compatible_flync_version=BaseVersion(version="0.16.0")),
    )
    topology = FLYNCTopology(ethernet_topology=EthernetTopology(connections=[]))
    metadata = SystemMetadata(
        type="system",
        release=BaseVersion(version="0.11.0"),
        author="test_team",
        compatible_flync_version=BaseVersion(version="0.16.0"),
    )
    communication = FLYNCCommunicationConfig(channels=FLYNCChannelConfig(can_buses=[can_bus], lin_buses=[lin_bus], pdus=[pdu]))

    wiring = with_bus_wiring(topology, [ecu])
    with pytest.raises(ValidationError) as exc_info:
        FLYNCModel(ecus=[ecu], topology=wiring, metadata=metadata, communication=communication)
    assert_single_error(exc_info, "FLYNC-CMN-MAJ-REF-217", "does not name any frame declared on bus 'CAN0'")


def test_invalid_can_frame_in_lin_interface():
    """Test LIN interface incorrectly configured with a CAN frame"""
    speed_signal = Signal(name="VehicleSpeed", bit_length=16, data_type=SignalDataType.UINT16)
    speed_instance = SignalInstance(signal=speed_signal, bit_position=0)
    pdu = StandardPDU(name="PDU_EngineStatus", length=4, signals=[speed_instance])
    pdu_inst = PDUInstance(pdu_ref=pdu.name)
    can_frame = CANFrame(name="CAN_EngineFrame", length=8, can_id=0x100, id_format="standard_11bit", packed_pdus=[pdu_inst])
    can_frame_ref = CANFrameRef(frame_ref=can_frame.can_id, id_format="standard_11bit")  # invalid: a CAN ref on a LIN interface

    # The rejection happens when the LIN interface itself is built, so that is the call under test.
    with pytest.raises(ValidationError) as exc_info:
        make_lin_master_interface(
            name="LIN0_IF",
            node_type="master",
            bus_ref="LIN0",
            lin_protocol="2.0",
            p2_min=0.001,
            st_min=0.001,
            sender_frames=[can_frame_ref],
        )
    # No error id: the mismatch is reported by the Pydantic union discrimination, not by a FLYNC validator.
    assert_single_error(exc_info, None, "LINFrameRef")
