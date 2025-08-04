import pytest

from pydantic import ValidationError
from flync.flync_4_ecu.controller import ControllerInterface, VirtualControllerInterface
from flync.flync_4_tsn.timesync import PtpPort
from flync.flync_4_ecu.switch import SwitchPort


@pytest.fixture(autouse=True)
def reset_unique_name_cache():
    SwitchPort.NAMES = set()
    ControllerInterface.NAMES = set()
    
def test_positive_ptp_config_controller_time_transmitter(virtual_controller_interface: VirtualControllerInterface):
    ptp_port = {'domain_id': 0, 'src_port_identity': 'src_port1', 
                'sync_config':{'type': 'time_transmitter', 'log_tx_period': -3, 'two_step': True, 'tlv': None},
                'pdelay_config': {'log_tx_period': 0}} 
    
    controller_iface = ControllerInterface.model_validate({
        'name': 'iface1',
        'mac_address': "00:11:22:33:44:55",
        'mii_config': None,
        'virtual_interfaces': [virtual_controller_interface],
        'ptp_config': [ptp_port]
    })

    assert isinstance(controller_iface.ptp_config[0], PtpPort)

def test_positive_ptp_config_controller_time_receiver(virtual_controller_interface: VirtualControllerInterface):
    ptp_port = {'domain_id': 0, 'src_port_identity': 'src_port1', 
                'sync_config':{'type': 'time_receiver', 'sync_timeout': 3, 'followup_timeout': 10},
                'pdelay_config': {'log_tx_period': 0}} 
    
    controller_iface = ControllerInterface.model_validate({
        'name': 'iface1',
        'mac_address': "00:11:22:33:44:55",
        'mii_config': None,
        'virtual_interfaces': [virtual_controller_interface],
        'ptp_config': [ptp_port]
    })

    assert isinstance(controller_iface.ptp_config[0], PtpPort)

def test_positive_two_domain_different_roles(virtual_controller_interface: VirtualControllerInterface):
    ptp_port1 = {'domain_id': 0, 'src_port_identity': 'src_port1', 
                'sync_config':{'type': 'time_transmitter', 'log_tx_period': -3, 'two_step': True, 'tlv': None},
                'pdelay_config': {'log_tx_period': 0}}
    ptp_port2 = {'domain_id': 1, 'src_port_identity': 'src_port2', 
                'sync_config':{'type': 'time_receiver', 'sync_timeout': 3, 'followup_timeout': 10},
                'pdelay_config': {'log_tx_period': 0}} 
    
    controller_iface = ControllerInterface.model_validate({
        'name': 'iface1',
        'mac_address': "00:11:22:33:44:55",
        'mii_config': None,
        'virtual_interfaces': [virtual_controller_interface],
        'ptp_config': [ptp_port1, ptp_port2 ]
    })
    all_domains_valid = False
    for port in controller_iface.ptp_config:
        if isinstance(port, PtpPort):
            all_domains_valid = True

    assert all_domains_valid

def test_negative_missing_domain_id_controller(virtual_controller_interface: VirtualControllerInterface):
    ptp_port = {'src_port_identity': 'src_port1', 
                'sync_config':{'type': 'time_transmitter', 'log_tx_period': -3, 'two-step': True, 'tlv': None},
                'pdelay_config': {'log_tx_period': 0}} 
    
    with pytest.raises(ValidationError) as e:
        controller_iface = ControllerInterface.model_validate({
        'name': 'iface1',
        'mac_address': "00:11:22:33:44:55",
        'mii_config': None,
        'virtual_interfaces': [virtual_controller_interface],
        'ptp_config': [ptp_port]
    })
        
def test_negative_wrong_src_port_identity_controller(virtual_controller_interface: VirtualControllerInterface):
    ptp_port = {'domain_id': 0,
                'src_port_identity': 2, 
                'sync_config':{'type': 'time_transmitter', 'log_tx_period': -3, 'two-step': True, 'tlv': None},
                'pdelay_config': {'log_tx_period': 0}} 
    
    with pytest.raises(ValidationError) as e:
        controller_iface = ControllerInterface.model_validate({
        'name': 'iface1',
        'mac_address': "00:11:22:33:44:55",
        'mii_config': None,
        'virtual_interfaces': [virtual_controller_interface],
        'ptp_config': [ptp_port]
    })
        
def test_negative_time_transmitter_no_sync_interval_controller(virtual_controller_interface: VirtualControllerInterface):
    ptp_port = {'domain_id': 0,
                'src_port_identity': 'src_port1', 
                'sync_config':{'type': 'time_transmitter','two-step': True, 'tlv': None},
                'pdelay_config': {'log_tx_period': 0}} 
    
    with pytest.raises(ValidationError) as e:
        controller_iface = ControllerInterface.model_validate({
        'name': 'iface1',
        'mac_address': "00:11:22:33:44:55",
        'mii_config': None,
        'virtual_interfaces': [virtual_controller_interface],
        'ptp_config': [ptp_port]
    })
    
def test_negative_time_transmitter_wrong_sync_interval_controller(virtual_controller_interface: VirtualControllerInterface):
    ptp_port = {'domain_id': 0,
                'src_port_identity': 'src_port1', 
                'sync_config':{'type': 'time_transmitter','log_tx_period': 125,'two-step': True, 'tlv': None},
                'pdelay_config': {'log_tx_period': 0}} 
    
    with pytest.raises(ValidationError) as e:
        controller_iface = ControllerInterface.model_validate({
        'name': 'iface1',
        'mac_address': "00:11:22:33:44:55",
        'mii_config': None,
        'virtual_interfaces': [virtual_controller_interface],
        'ptp_config': [ptp_port]
    })

def test_negative_time_transmitter_wrong_role_controller(virtual_controller_interface: VirtualControllerInterface):
    ptp_port = {'domain_id': 0,
                'src_port_identity': 'src_port1', 
                'sync_config':{'type': 'time_receiver','log_tx_period': -3,'two-step': True, 'tlv': None},
                'pdelay_config': {'log_tx_period': 0}} 
    
    with pytest.raises(ValidationError) as e:
        controller_iface = ControllerInterface.model_validate({
        'name': 'iface1',
        'mac_address': "00:11:22:33:44:55",
        'mii_config': None,
        'virtual_interfaces': [virtual_controller_interface],
        'ptp_config': [ptp_port]
    })
        
def test_negative_time_receiver_wrong_role_controller(virtual_controller_interface: VirtualControllerInterface):
    ptp_port = {'domain_id': 0,
                'src_port_identity': 'src_port1', 
                'sync_config':{'type': 'time_transmitter', 'sync_timeout': 3, 'followup_timeout': 10},
                'pdelay_config': {'log_tx_period': 0}} 
    
    with pytest.raises(ValidationError) as e:
        controller_iface = ControllerInterface.model_validate({
        'name': 'iface1',
        'mac_address': "00:11:22:33:44:55",
        'mii_config': None,
        'virtual_interfaces': [virtual_controller_interface],
        'ptp_config': [ptp_port]
    })
        
def test_negative_no_sync_config_controller(virtual_controller_interface: VirtualControllerInterface):
    ptp_port = {'domain_id': 0,
                'src_port_identity': 'src_port1',
                'pdelay_config': {'log_tx_period': 0}} 
    
    with pytest.raises(ValidationError) as e:
        controller_iface = ControllerInterface.model_validate({
        'name': 'iface1',
        'mac_address': "00:11:22:33:44:55",
        'mii_config': None,
        'virtual_interfaces': [virtual_controller_interface],
        'ptp_config': [ptp_port]
    })

def test_negative_wrong_pdelay_config_controller(virtual_controller_interface: VirtualControllerInterface):
    ptp_port = {'domain_id': 0,
                'src_port_identity': 'src_port1',
                'sync_config':{'type': 'time_transmitter', 'log_tx_period': -3, 'two-step': True, 'tlv': None},
                'pdelay_config': {'log_tx_period': 0.3}} 
    
    with pytest.raises(ValidationError) as e:
        controller_iface = ControllerInterface.model_validate({
        'name': 'iface1',
        'mac_address': "00:11:22:33:44:55",
        'mii_config': None,
        'virtual_interfaces': [virtual_controller_interface],
        'ptp_config': [ptp_port]
    })
        

#### SWITCH PORTS

def test_positive_ptp_config_switch_time_transmitter():
    ptp_port = {'domain_id': 0, 'src_port_identity': 'src_port1', 
                'sync_config':{'type': 'time_transmitter', 'log_tx_period': -3, 'two_step': True, 'tlv': None},
                'pdelay_config': {'log_tx_period': 0}} 
    
    switch_port = SwitchPort.model_validate({
        'name': 'port1',
        'silicon_port_no': 1,
        'default_vlan_id': 10,
        'mii_config': None,
        'ptp_config': [ptp_port]
    })

    assert isinstance(switch_port.ptp_config[0], PtpPort)

def test_positive_ptp_config_switch_time_receiver():
    ptp_port = {'domain_id': 0, 'src_port_identity': 'src_port1', 
                'sync_config':{'type': 'time_receiver', 'sync_timeout': 3, 'followup_timeout': 10},
                'pdelay_config': {'log_tx_period': 0}} 
    
    switch_port = SwitchPort.model_validate({
        'name': 'port1',
        'silicon_port_no': 1,
        'default_vlan_id': 10,
        'mii_config': None,
        'ptp_config': [ptp_port]
    })

    assert isinstance(switch_port.ptp_config[0], PtpPort)

def test_positive_two_domain_switch_different_roles():
    ptp_port1 = {'domain_id': 0, 'src_port_identity': 'src_port1', 
                'sync_config':{'type': 'time_transmitter', 'log_tx_period': -3, 'two_step': True, 'tlv': None},
                'pdelay_config': {'log_tx_period': 0}}
    ptp_port2 = {'domain_id': 1, 'src_port_identity': 'src_port2', 
                'sync_config':{'type': 'time_receiver', 'sync_timeout': 3, 'followup_timeout': 10},
                'pdelay_config': {'log_tx_period': 0}} 
    
    switch_port = SwitchPort.model_validate({
        'name': 'port1',
        'silicon_port_no': 1,
        'default_vlan_id': 10,
        'mii_config': None,
        'ptp_config': [ptp_port1, ptp_port2]
    })

    all_domains_valid = False
    for port in switch_port.ptp_config:
        if isinstance(port, PtpPort):
            all_domains_valid = True

    assert all_domains_valid

def test_negative_missing_domain_id_switch():
    ptp_port = {'src_port_identity': 'src_port1', 
                'sync_config':{'type': 'time_transmitter', 'log_tx_period': -3, 'two-step': True, 'tlv': None},
                'pdelay_config': {'log_tx_period': 0}} 
    
    with pytest.raises(ValidationError) as e:
        switch_port = SwitchPort.model_validate({
        'name': 'port1',
        'silicon_port_no': 1,
        'default_vlan_id': 10,
        'mii_config': None,
        'ptp_config': [ptp_port]
    })
        
def test_negative_wrong_src_port_identity_switch():
    ptp_port = {'domain_id': 0,
                'src_port_identity': 2, 
                'sync_config':{'type': 'time_transmitter', 'log_tx_period': -3, 'two-step': True, 'tlv': None},
                'pdelay_config': {'log_tx_period': 0}} 
    
    with pytest.raises(ValidationError) as e:
        switch_port = SwitchPort.model_validate({
        'name': 'port1',
        'silicon_port_no': 1,
        'default_vlan_id': 10,
        'mii_config': None,
        'ptp_config': [ptp_port]
    })
        
def test_negative_time_transmitter_no_sync_interval_switch():
    ptp_port = {'domain_id': 0,
                'src_port_identity': 'src_port1', 
                'sync_config':{'type': 'time_transmitter','two-step': True, 'tlv': None},
                'pdelay_config': {'log_tx_period': 0}} 
    
    with pytest.raises(ValidationError) as e:
        switch_port = SwitchPort.model_validate({
        'name': 'port1',
        'silicon_port_no': 1,
        'default_vlan_id': 10,
        'mii_config': None,
        'ptp_config': [ptp_port]
    })
    
def test_negative_time_transmitter_wrong_sync_interval_switch():
    ptp_port = {'domain_id': 0,
                'src_port_identity': 'src_port1', 
                'sync_config':{'type': 'time_transmitter','log_tx_period': 125,'two-step': True, 'tlv': None},
                'pdelay_config': {'log_tx_period': 0}} 
    
    with pytest.raises(ValidationError) as e:
        switch_port = SwitchPort.model_validate({
        'name': 'port1',
        'silicon_port_no': 1,
        'default_vlan_id': 10,
        'mii_config': None,
        'ptp_config': [ptp_port]
    })

def test_negative_time_transmitter_wrong_role_switch():
    ptp_port = {'domain_id': 0,
                'src_port_identity': 'src_port1', 
                'sync_config':{'type': 'time_receiver','log_tx_period': -3,'two-step': True, 'tlv': None},
                'pdelay_config': {'log_tx_period': 0}} 
    
    with pytest.raises(ValidationError) as e:
        switch_port = SwitchPort.model_validate({
        'name': 'port1',
        'silicon_port_no': 1,
        'default_vlan_id': 10,
        'mii_config': None,
        'ptp_config': [ptp_port]
    })
        
def test_negative_time_receiver_wrong_role_switch():
    ptp_port = {'domain_id': 0,
                'src_port_identity': 'src_port1', 
                'sync_config':{'type': 'time_transmitter', 'sync_timeout': 3, 'followup_timeout': 10},
                'pdelay_config': {'log_tx_period': 0}} 
    
    with pytest.raises(ValidationError) as e:
        switch_port = SwitchPort.model_validate({
        'name': 'port1',
        'silicon_port_no': 1,
        'default_vlan_id': 10,
        'mii_config': None,
        'ptp_config': [ptp_port]
    })
        
def test_negative_no_sync_config_switch():
    ptp_port = {'domain_id': 0,
                'src_port_identity': 'src_port1',
                'pdelay_config': {'log_tx_period': 0}} 
    
    with pytest.raises(ValidationError) as e:
        switch_port = SwitchPort.model_validate({
        'name': 'port1',
        'silicon_port_no': 1,
        'default_vlan_id': 10,
        'mii_config': None,
        'ptp_config': [ptp_port]
    })

def test_negative_wrong_pdelay_config_switch():
    ptp_port = {'domain_id': 0,
                'src_port_identity': 'src_port1',
                'sync_config':{'type': 'time_transmitter', 'log_tx_period': -3, 'two-step': True, 'tlv': None},
                'pdelay_config': {'log_tx_period': 0.3}} 
    
    with pytest.raises(ValidationError) as e:
        switch_port = SwitchPort.model_validate({
        'name': 'port1',
        'silicon_port_no': 1,
        'default_vlan_id': 10,
        'mii_config': None,
        'ptp_config': [ptp_port]
    })