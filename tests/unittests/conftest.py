import pytest
from flync.flync_model import Mii, EcuPort, BaseT1, SwitchPort, Controller, ControllerInterface, VirtualInterfaceController, Ipv4AddressEntry

@pytest.fixture(autouse=True, scope="session")
def ecu_port():
    ecu_port = EcuPort(
        name='valid_ecu_port', 
        mdi_config=BaseT1(speed=100,role="slave"),
        mii_config=Mii(mode="PHY")
    )
    yield ecu_port

@pytest.fixture(autouse=True, scope="session")
def switch_port():
    switch_port = SwitchPort(name='valid_switch_port', default_vlan_id=1, silicon_port_no=-1)
    yield switch_port

@pytest.fixture(autouse=True, scope='session')
def controller():
    ctrl = Controller(
        name='valid_controller', 
        interfaces=[
            ControllerInterface(
                name='ci',
                mac_address='de:ad:be:ef:69:69',
                mii_config=Mii(mode="MAC"),
                virtual_interfaces=[]
            )
        ])
    yield ctrl

# @pytest.fixture(autouse=True, scope='session')
# def viface():
#     viface = VirtualInterfaceController(
#         name = 'valid_viface',
#         vlanid = 10,
#         addresses = [
#             IpAddressEntry(
#                 ipentry=Ipv4AddressEntry(
#                     address="10.0.0.100",
#                     ipv4netmask="255.255.255.0"
#                 )
#             )

#         ],
#         multicast = []
#         )      
#     yield viface
    
