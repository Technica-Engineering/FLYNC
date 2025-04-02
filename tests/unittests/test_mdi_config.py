import pytest

from flync.flync_model import BaseT1s10, BaseT1100, BaseT11000, EcuPort, Mii


def test_positive_100baset1_config():
    mdi_config = {'speed': 100, 'autonegotiation': False, 'duplex': "full", 'role': "master"}

    ecu_port = EcuPort.model_validate({
        'name': "test_ecu_port1",
        'mii_config': Mii(mode="PHY"),
        'mdi_config': mdi_config
    })

    assert isinstance(ecu_port.mdi_config, BaseT1100)

def test_positive_1000baset1_config():
    mdi_config = {'speed': 1000, 'autonegotiation': False, 'duplex': "full", 'role': "master"}

    ecu_port = EcuPort.model_validate({
        'name': "test_ecu_port1",
        'mii_config': Mii(mode="PHY"),
        'mdi_config': mdi_config
    })

    assert isinstance(ecu_port.mdi_config, BaseT11000)

def test_positive_10baset1s_config():
    mdi_config = {'speed': 10, 'autonegotiation': False, 'duplex': "half", 'role': "master"}

    ecu_port = EcuPort.model_validate({
        'name': "test_ecu_port1",
        'mii_config': Mii(mode="PHY"),
        'mdi_config': mdi_config
    })

    assert isinstance(ecu_port.mdi_config, BaseT1s10)
    
