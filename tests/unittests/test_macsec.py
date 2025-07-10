import pytest
from pydantic import ValidationError
from flync.flync_4_ecu.controller import ControllerInterface
from flync.flync_4_ecu.switch import SwitchPort
from flync.flync_4_security.macsec import MacsecConfig

def test_macsec_positive_vlan_bypass_entry(virtual_controller_interface):
    macsec_example = {'vlan_bypass': [1,2,3], 'mka_enabled': True, 
                        'hello_time': 1000, 'bounded_hello_time': 2000,
                          'life_time': 100000, 'sak_retire_time': 20000,
                             'macsec_mode': 'integrity','kay_on': True,
                                'key_role': 'key_server', 'delay_protect': False,
                                    'participant_activation': 'always'
                    } 
    
    controller_iface = ControllerInterface.model_validate({
        'name': 'iface1',
        'mac_address': "00:11:22:33:44:55",
        'mii_config': None,
        'virtual_interfaces': [virtual_controller_interface],
        'macsec_config': macsec_example
    })

    assert isinstance(controller_iface.macsec_config, MacsecConfig)

def test_negative_vlan_bypass_entry(virtual_controller_interface):
    macsec_example = {'vlan_bypass': [10000,2,3], 'mka_enabled': True, 
                        'hello_time': 1000, 'bounded_hello_time': 2000,
                          'life_time': 100000, 'sak_retire_time': 20000,
                             'macsec_mode': 'integrity','kay_on': True,
                                'key_role': 'key_server', 'delay_protect': False,
                                    'participant_activation': 'always'
                    } 
    with pytest.raises(ValidationError) as e:
        controller_iface = ControllerInterface.model_validate({
            'name': 'iface1',
            'mac_address': "00:11:22:33:44:55",
            'mii_config': None,
            'virtual_interfaces': [virtual_controller_interface],
            'macsec_config': macsec_example
        })

    
