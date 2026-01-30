import pytest
from flync.model.datatypes.ipaddress import Ipv4AddressEntry, Ipv6AddressEntry
from flync.model.flync_4_ecu.controller import (
    VirtualControllerInterface,
    Controller,
    ControllerInterface,
)

from flync import *
from flync.model.flync_4_someip.service_interface import (
    SDTimings,
)
from flync.model.flync_4_ecu.switch import (
    MulticastGroup,
    SwitchPort,
    VlanEntry,
)
from flync.model.flync_4_ecu.port import EcuPort
from flync.model.flync_4_ecu.phy import Mii, BaseT1
from flync.model.flync_4_ecu.sockets import (
    Ipv4AddressEndpoint,
    Ipv6AddressEndpoint,
    Socket,
    SocketTcp,
    SocketUdp,
    TcpOption,
    UdpOption,
)
from flync.model.flync_4_tsn.qos import (
    CbsShaper,
    AtsShaper,
    AtsInstance,
    SingleRateTwoColorMarker,
    SingleRateThreeColorMarker,
    DoubleRateThreeColorMarker,
)
from flync.model.flync_4_ecu.phy import Mii
from flync.model.flync_4_security.macsec import (
    IntegrityWithConfidentiality,
    IntegrityWithoutConfidentiality,
)
from flync.model.flync_4_metadata.metadata import BaseMetadata


@pytest.fixture(scope="session")
def metadata_entry():
    metadata_entry = dict(
        {
            "author": "Dev",
            "compatible_flync_version": {
                "version_schema": "semver",
                "version": "1.0.0",
            },
        }
    )
    yield metadata_entry


@pytest.fixture(scope="session")
def embedded_metadata_entry():
    embedded_metadata_entry = dict(
        {
            "author": "Dev",
            "compatible_flync_version": {
                "version_schema": "semver",
                "version": "1.0.0",
            },
            "target_system": "every",
        }
    )
    yield embedded_metadata_entry


@pytest.fixture(scope="session")
def ipv4_entry():
    ipv4_entry = Ipv4AddressEntry(
        address="10.0.0.1", ipv4netmask="255.255.255.0"
    )
    yield ipv4_entry


@pytest.fixture(scope="session")
def ipv4_addressendpoint():
    ipv4_address_endpoint = Ipv4AddressEndpoint(
        address="10.0.0.1", ipv4netmask="255.255.255.0"
    )
    yield ipv4_address_endpoint


@pytest.fixture(scope="session")
def ipv6_address_endpoint():

    ipv6_address_endpoint = Ipv6AddressEndpoint(
        address="2001:0db8:85a3:0000:0000:8a2e:0370:7334", ipv6prefix=128
    )
    yield ipv6_address_endpoint


@pytest.fixture(scope="session")
def CBSShaper_entry():
    CBSShaper_entry = CbsShaper(type="cbs", idleslope=200000)
    yield CBSShaper_entry


@pytest.fixture(scope="session")
def AtsShaper_entry():
    AtsShaper_entry = AtsShaper(type="ats")
    yield AtsShaper_entry


@pytest.fixture(scope="session")
def SingleRateTwoColorMarker_entry():
    SingleRateTwoColorMarker_entry = SingleRateTwoColorMarker(
        type="single_rate_two_color",
        cir=1000,
        cbs=1000,
        ebs=1000,
        eir=0,
        coupling=False,
    )
    yield SingleRateTwoColorMarker_entry


@pytest.fixture(scope="session")
def SingleRateThreeColorMarker_entry():
    SingleRateThreeColorMarker_entry = SingleRateThreeColorMarker(
        type="single_rate_three_color",
        cir=1000,
        cbs=1000,
        ebs=1000,
        eir=0,
        coupling=True,
    )
    yield SingleRateThreeColorMarker_entry


@pytest.fixture(scope="session")
def DoubleRateThreeColorMarker_entry():
    DoubleRateThreeColorMarker_entry = DoubleRateThreeColorMarker(
        type="double_rate_three_color",
        cir=1000,
        cbs=1000,
        ebs=2000,
        eir=1000,
        coupling=False,
    )
    yield DoubleRateThreeColorMarker_entry


@pytest.fixture(scope="session")
def AtsInstance_entry():
    AtsShaper_entry = AtsInstance(
        committed_information_rate=100,
        committed_burst_size=100,
        max_residence_time=1,
    )
    yield AtsShaper_entry


@pytest.fixture(scope="session")
def integrity_without_confidentiality_entry():
    integrity_without_confidentiality_entry = IntegrityWithoutConfidentiality(
        type="integrity_without_confidentiality", offset_preference=0
    )
    yield integrity_without_confidentiality_entry


@pytest.fixture(scope="session")
def integrity_with_confidentiality_entry():
    integrity_with_confidentiality_entry = IntegrityWithConfidentiality(
        type="integrity_with_confidentiality", offset_preference=0
    )
    yield integrity_with_confidentiality_entry


@pytest.fixture(scope="session")
def MII_entry():
    MII_entry = Mii(type="mii", speed=100, mode="mac")
    yield MII_entry


@pytest.fixture(scope="session")
def ipv6_entry():
    ipv6_entry = Ipv6AddressEntry(
        address="2001:0db8:85a3:0000:0000:8a2e:0370:7334", ipv6prefix=128
    )
    yield ipv6_entry


@pytest.fixture(scope="session")
def vlan_entry():
    vlan_entry = VlanEntry(
        name="vlan_test",
        id=10,
        default_priority=1,
        ports=["port1"],
        multicast=None,
    )
    yield vlan_entry


@pytest.fixture(scope="session")
def mcastv4_group():
    multicast_group = MulticastGroup(
        address="224.0.0.1", ports=["port1, port2"]
    )
    yield multicast_group


@pytest.fixture(scope="session")
def mcastv6_group():
    multicast_group = MulticastGroup(address="FF02::1", ports=["port1, port2"])
    yield multicast_group


@pytest.fixture(scope="session")
def ecu_port():
    ecu_port = EcuPort(
        name="valid_ecu_port",
        mdi_config=BaseT1(speed=100, role="slave"),
        mii_config=Mii(mode="phy"),
    )
    yield ecu_port


@pytest.fixture(scope="session")
def virtual_controller_interface(ipv4_addressendpoint, ipv6_address_endpoint):
    virtual_controller_interface = VirtualControllerInterface(
        name="valid_virtual_ctrl_iface",
        vlanid=20,
        addresses=[ipv4_addressendpoint, ipv6_address_endpoint],
        multicast=["224.0.0.1", "224.0.0.2", "224.0.0.2"],
    )
    yield virtual_controller_interface


@pytest.fixture(scope="session")
def switch_port():
    switch_port = SwitchPort(
        name="valid_switch_port", default_vlan_id=1, silicon_port_no=1
    )
    yield switch_port


@pytest.fixture(scope="session")
def switch_host_controller_example(virtual_controller_interface):
    host_ctrl = {
        "name": "iface1",
        "mac_address": "10:10:10:22:22:22",
        "virtual_interfaces": [virtual_controller_interface],
    }

    yield host_ctrl


@pytest.fixture(scope="session")
def controller(virtual_controller_interface):
    ctrl = Controller(
        name="valid_controller",
        interfaces=[
            ControllerInterface(
                name="ci",
                mac_address="de:ad:be:ef:69:69",
                mii_config=Mii(mode="mac"),
                virtual_interfaces=[],
            )
        ],
    )
    yield ctrl


@pytest.fixture(scope="session")
def tcp_socket_entry_ipv4():
    tcp_options = TcpOption(tcp_profile_id=1)
    tcp_socket_entry_ipv4 = SocketTcp(
        endpoint_address="10.0.1.1",
        name="my_socket",
        port_no=4400,
        tcp_profile=1,
        protocol="tcp",
    )
    yield tcp_socket_entry_ipv4


@pytest.fixture(scope="session")
def udp_socket_entry_ipv4():
    udp_socket_entry_ipv4 = SocketUdp(
        endpoint_address="10.0.1.1",
        name="my_socket",
        port_no=4400,
        udp_options=UdpOption(),
        protocol="udp",
    )
    yield udp_socket_entry_ipv4


@pytest.fixture(scope="session")
def tcp_socket_entry_ipv6():
    tcp_options = TcpOption(tcp_profile_id=1)
    tcp_socket_entry_ipv6 = SocketTcp(
        endpoint_address="2001:db8:85a3::8a2e:370:7334",
        name="my_socket",
        port_no=4400,
        tcp_profile=1,
        protocol="tcp",
    )
    yield tcp_socket_entry_ipv6


@pytest.fixture(scope="session")
def udp_socket_entry_ipv6():
    udp_socket_entry_ipv6 = SocketUdp(
        endpoint_address="2001:db8:85a3::8a2e:370:7334",
        name="my_socket",
        port_no=4400,
        udp_options=UdpOption(),
        protocol="udp",
    )
    yield udp_socket_entry_ipv6


# @pytest.fixture(scope="session")
# def someip_timings_profile_entry():
#     someip_timings_profile_entry = SomeIPTimings(
#         time_domain=1, sd_timings=SDTimings()
#     )
#     yield someip_timings_profile_entry


@pytest.fixture(scope="session")
def someip_sd_server_timings_profile_entry():
    someip_sd_timings_profile_entry = SDTimings(
        profile_id="server_default",
        initial_delay_min=0.050,
        initial_delay_max=0.100,
        repetitions_base_delay=0.300,
        repetitions_max=3,
        request_response_delay_min=0.050,
        request_response_delay_max=0.100,
        offer_cyclic_delay=1,
        offer_ttl=3,
    )
    yield someip_sd_timings_profile_entry


@pytest.fixture(scope="session")
def someip_sd_client_timings_profile_entry():
    someip_sd_timings_profile_entry = SDTimings(
        profile_id="client_default",
        initial_delay_min=0.050,
        initial_delay_max=0.100,
        repetitions_base_delay=0.300,
        repetitions_max=3,
        request_response_delay_min=0.050,
        request_response_delay_max=0.100,
        find_ttl=3,
        subscribe_ttl=3,
    )
    yield someip_sd_timings_profile_entry


@pytest.fixture(scope="session")
def someip_timings_profile_entry():
    someip_timings_profile_entry = SomeIPTimings(
        time_domain=1,
        debounce_time=0,
        max_occupancy_time=0,
        sd_timings=SDTimings(
            initial_delay=10,
            repetitions_base_delay=30,
            repetitions_max=3,
            offer_cyclic_delay=100,
            ttl=3000,
            request_response_delay=10,
        ),
    )
    yield someip_timings_profile_entry
