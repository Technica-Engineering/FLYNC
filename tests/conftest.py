import pytest
from flync.flync_conf_factory import MiiConfig, ValidMiiType, ValidMiiMode, EcuPort, MdiConfig, ValidMdiMode, ValidMdiRole, ValidSpeed, ValidDuplexMode, SwitchPort, Controller, ControllerInterface

@pytest.fixture(autouse=True, scope="session")
def ecu_port():
    ecu_port = EcuPort(
        name='a', 
        mdi_config=MdiConfig(
            mode=ValidMdiMode.base_t1_100, 
            speed=ValidSpeed.mbit_1000, 
            duplex=ValidDuplexMode.full_duplex, 
            role=ValidMdiRole.master, 
            autonegotiation=True
        ),
        mii_config=MiiConfig(type=ValidMiiType.rmii, speed=ValidSpeed.mbit_1000, miimode=ValidMiiMode.mac_mode)
    )
    yield ecu_port

@pytest.fixture(autouse=True, scope="session")
def switch_port():
    switch_port = SwitchPort(name='b', default_vlan_id=1, silicon_port_no=-1)
    yield switch_port

@pytest.fixture(autouse=True, scope='session')
def controller():
    ctrl = Controller(
        name='ctr', 
        interfaces=[
            ControllerInterface(
                name='ci',
                mac_address='de:ad:be:ef:69:69',
                mii_config=dict(
                    type=ValidMiiType.rmii, 
                    speed=ValidSpeed.mbit_1000, 
                    miimode=ValidMiiMode.mac_mode
                ),
                virtual_interfaces=[]
            )
        ])
    yield ctrl
    
