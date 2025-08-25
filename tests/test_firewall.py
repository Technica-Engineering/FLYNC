import pytest
from pydantic import ValidationError
from flync.flync_4_ecu.controller import Controller,ControllerInterface
from flync.flync_4_security.firewall import *
@pytest.fixture(autouse=True)
def reset_unique_name_cache():
    ControllerInterface.NAMES=set()
    Controller.NAMES=set()
    
def test_firewall_config_positive(virtual_controller_interface):
    
    firewall_example = {
      'default_action': 'drop',
      'rules': [{'name': 'allow_someip_vlan_multicast', 'action': 'accept','pattern': {'src_ipv4' : '10.0.0.1'}}]
      }
    
    controller_iface = ControllerInterface.model_validate({
        'name': 'iface1',
        'mac_address': "00:11:22:33:44:55",
        'mii_config': None,
        'virtual_interfaces': [virtual_controller_interface],
        'firewall': firewall_example
    })

    assert isinstance(controller_iface.firewall, Firewall)

def test_firewall_config_positive_multiple_rules(virtual_controller_interface):
    
    firewall_example = {
      'default_action': 'drop',
      'rules': [{'name': 'allow_someip_vlan_multicast', 'action': 'accept','pattern': {'src_ipv4' : '10.0.0.1'}},
                {'name': 'allow_someip_vlan_multicast', 'action': 'drop','pattern': {'src_ipv4' : '10.0.0.2'}}]
      }
    
    controller_iface = ControllerInterface.model_validate({
        'name': 'iface1',
        'mac_address': "00:11:22:33:44:55",
        'mii_config': None,
        'virtual_interfaces': [virtual_controller_interface],
        'firewall': firewall_example
    })

    controller = Controller.model_validate({
        'name' : 'controller_example',
        'interfaces' : [controller_iface]
    })
    assert isinstance(controller.interfaces[0].firewall, Firewall)

def test_negative_firewall_config_multiple_rules_same_filter(virtual_controller_interface):

    
    firewall_example = {
      'default_action': 'drop',
      'rules': [{'name': 'allow_someip_vlan_multicast', 'action': 'accept','pattern': {'src_ipv4' : '10.0.0.1'}},
                {'name': 'allow_someip_vlan_multicast', 'action': 'drop','pattern': {'src_ipv4' : '10.0.0.1'}}]
      }
    
    controller_iface = ControllerInterface.model_validate({
        'name': 'iface1',
        'mac_address': "00:11:22:33:44:55",
        'mii_config': None,
        'virtual_interfaces': [virtual_controller_interface],
        'firewall': firewall_example
    })
    
    with pytest.raises(ValidationError) as e:
        controller = Controller.model_validate({
            'name' : 'controller_example',
            'interfaces' : [controller_iface]
        })

def test_positive_only_dst_ipv4_in_frame_filter(virtual_controller_interface):
    
    firewall_example = {
      'default_action': 'drop',
      'rules': [{'name': 'allow_someip_vlan_multicast', 'action': 'accept','pattern': {'dst_ipv4' : '10.0.0.1'}},
                {'name': 'allow_someip_vlan_multicast', 'action': 'drop','pattern': {'src_ipv4' : '10.0.0.2'}}]
      }
    
    controller_iface = ControllerInterface.model_validate({
        'name': 'iface1',
        'mac_address': "00:11:22:33:44:55",
        'mii_config': None,
        'virtual_interfaces': [virtual_controller_interface],
        'firewall': firewall_example
    })

    controller = Controller.model_validate({
        'name' : 'controller_example',
        'interfaces' : [controller_iface]
    })
    assert isinstance(controller.interfaces[0].firewall, Firewall)
    
def test_positive_only_dst_ipv6_in_frame_filter(virtual_controller_interface):
    
    
    firewall_example = {
      'default_action': 'drop',
      'rules': [{'name': 'allow_someip_vlan_multicast', 'action': 'accept','pattern': {'dst_ipv6' : '2001:0db8:85a3:0000:0000:8a2e:0370:7334'}},
                {'name': 'allow_someip_vlan_multicast', 'action': 'drop','pattern': {'src_ipv4' : '10.0.0.2'}}]
      }
    
    controller_iface = ControllerInterface.model_validate({
        'name': 'iface1',
        'mac_address': "00:11:22:33:44:55",
        'mii_config': None,
        'virtual_interfaces': [virtual_controller_interface],
        'firewall': firewall_example
    })

    controller = Controller.model_validate({
        'name' : 'controller_example',
        'interfaces' : [controller_iface]
    })
    assert isinstance(controller.interfaces[0].firewall, Firewall)

def test_negative_both_dst_ipv4_and_dst_ipv6_in_frame_filter(virtual_controller_interface):
    
    
    firewall_example = {
      'default_action': 'drop',
      'rules': [{'name': 'allow_someip_vlan_multicast', 'action': 'accept','pattern': {'dst_ipv6' : '2001:0db8:85a3:0000:0000:8a2e:0370:7334','dst_ipv4':'10.0.0.1'}}]
      }
    
    controller_iface = ControllerInterface.model_validate({
        'name': 'iface1',
        'mac_address': "00:11:22:33:44:55",
        'mii_config': None,
        'virtual_interfaces': [virtual_controller_interface],
        'firewall': firewall_example
    })

    with pytest.raises(ValidationError) as e:
        controller = Controller.model_validate({
            'name' : 'controller_example',
            'interfaces' : [controller_iface]
        })
def test_positive_dst_mac_addr_filter_exist_in_controller(virtual_controller_interface):
    
    firewall_example = {
      'default_action': 'drop',
      'rules': [{'name': 'allow_someip_vlan_multicast', 'action': 'accept','pattern': {'dst_mac': '00:11:22:33:44:55'}}]
      }
    
    controller_iface = ControllerInterface.model_validate({
        'name': 'iface1',
        'mac_address': "00:11:22:33:44:55",
        'mii_config': None,
        'virtual_interfaces': [virtual_controller_interface],
        'firewall': firewall_example
    })
    controller = Controller.model_validate({
        'name' : 'controller_example',
        'interfaces' : [controller_iface]
    })
    assert isinstance(controller.interfaces[0].firewall, Firewall)
    
def test_negative_dst_mac_addr_filter_exist_in_controller(virtual_controller_interface):
    
    firewall_example = {
      'default_action': 'drop',
      'rules': [{'name': 'allow_someip_vlan_multicast', 'action': 'accept','pattern': {'dst_mac': '10:10:10:22:22:22'}}]
      }
    
    controller_iface = ControllerInterface.model_validate({
        'name': 'iface1',
        'mac_address': "00:11:22:33:44:55",
        'mii_config': None,
        'virtual_interfaces': [virtual_controller_interface],
        'firewall': firewall_example
    })

    with pytest.raises(ValidationError) as e:
        controller = Controller.model_validate({
            'name' : 'controller_example',
            'interfaces' : [controller_iface]
        })
        
def test_positive_dst_ip_addr_filter_exist_in_controller(virtual_controller_interface):
    
    firewall_example = {
      'default_action': 'drop',
      'rules': [{'name': 'allow_someip_vlan_multicast', 'action': 'accept','pattern': {'dst_ipv4': '10.0.0.1'}}]
      }
    
    controller_iface = ControllerInterface.model_validate({
        'name': 'iface1',
        'mac_address': "00:11:22:33:44:55",
        'mii_config': None,
        'virtual_interfaces': [virtual_controller_interface],
        'firewall': firewall_example
    })
    controller = Controller.model_validate({
        'name' : 'controller_example',
        'interfaces' : [controller_iface]
    })
    assert isinstance(controller.interfaces[0].firewall, Firewall)
    
def test_negative_dst_ip_addr_filter_exist_in_controller(virtual_controller_interface):
    
    firewall_example = {
      'default_action': 'drop',
      'rules': [{'name': 'allow_someip_vlan_multicast', 'action': 'accept','pattern': {'dst_ipv6' : '2001:0db8:85a3:0000:0000:8a2e:0370:7324'}}]
      }
    
    controller_iface = ControllerInterface.model_validate({
        'name': 'iface1',
        'mac_address': "00:11:22:33:44:55",
        'mii_config': None,
        'virtual_interfaces': [virtual_controller_interface],
        'firewall': firewall_example
    })

    with pytest.raises(ValidationError) as e:
        controller = Controller.model_validate({
            'name' : 'controller_example',
            'interfaces' : [controller_iface]
        })
        
