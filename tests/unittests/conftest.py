import pytest
from flync.flync_model import Mii, Rmii, Sgmii, Rgmii, EcuPort, BaseT1100, BaseT11000, BaseT1s10, SwitchPort, Controller, ControllerInterface

@pytest.fixture(autouse=True, scope="session")
def ecu_port():
    ecu_port = EcuPort(
        name='valid_ecu_port', 
        mdi_config=BaseT1100(role="slave"),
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
    
