import pytest
from pydantic import ValidationError
from flync.flync_4_ecu.controller import Controller,ControllerInterface
from flync.flync_4_vsm.vsm import *
from flync.flync_4_ecu.port import EcuPort
from flync.flync_4_ecu.phy import BaseT1
from flync.flync_4_ecu.internal_topology import *
from flync.flync_4_metadata.info import Information
from flync.flync_4_ecu.ecu import Ecu
from flync.flync_4_topology.system_topology import *
from flync.flync_model import *
@pytest.fixture(autouse=True)
def reset_unique_name_cache():
    ControllerInterface.NAMES=set()
    Controller.NAMES=set()
    Ecu.NAMES=set()
    EcuPort.NAMES=set()


def test_positive_ecu_without_pd(virtual_controller_interface):
    vsm_example = {
            'efuse_id': 100, 'control_bit_position': 11, 'global_state_participant': {'parking': True, 'veh_off_user_on': False, 'veh_on_user_on': False, 'veh_on_user_off': False},
                'functional_state_participant':  {'entertainment_system': True, 'critical_ps': False, 'ext_lights': False, 'int_lights': False}, 'functional_state_requester': True, 
                    'class_id': 'B', 'shutdown_time': 100, 'consumption_group':1
        }
    
    controller_iface = ControllerInterface.model_validate({
        'name': 'iface1',
        'mac_address': "00:11:22:33:44:55",
        'mii_config': None,
        'virtual_interfaces': [virtual_controller_interface],
        'vsm_consumer_config': vsm_example
    })

    assert isinstance(controller_iface.vsm_consumer_config, VSMConfig)

def test_positive_ecu_with_pd_and_other_services(virtual_controller_interface):
    vsm_example = {
            'efuse_id': 100, 'control_bit_position': 11, 'global_state_participant': {'parking': True, 'veh_off_user_on': False, 'veh_on_user_on': False, 'veh_on_user_off': False},
                'functional_state_participant':  {'entertainment_system': True, 'critical_ps': False, 'ext_lights': False, 'int_lights': False}, 'functional_state_requester': True, 
                    'class_id': 'B', 'shutdown_time': 100, 'consumption_group':1, 'power_distributor_id': 200
        }
    
    
    controller_iface = ControllerInterface.model_validate({
        'name': 'iface1',
        'mac_address': "00:11:22:33:44:55",
        'mii_config': None,
        'virtual_interfaces': [virtual_controller_interface],
        'vsm_consumer_config': vsm_example
    })

    controller = Controller.model_validate({
        'name': 'controller1',
        'interfaces': [controller_iface],
        'power_distributor_config': {'name': 'PD_B', 'id': 200, 'max_efuses_connected': 5}
    

    })

    assert isinstance(controller.power_distributor_config, PowerDistributor)
    
def test_positive_ecu_as_pd_only(virtual_controller_interface):
    vsm_example = {
            'efuse_id': 100, 'control_bit_position': 11, 'global_state_participant': {'parking': True, 'veh_off_user_on': False, 'veh_on_user_on': False, 'veh_on_user_off': False},
                'functional_state_participant':  {'entertainment_system': True, 'critical_ps': False, 'ext_lights': False, 'int_lights': False}, 'functional_state_requester': True, 
                    'class_id': 'B',  'power_distributor_id': 200
        }
    
    controller_iface = ControllerInterface.model_validate({
        'name': 'iface1',
        'mac_address': "00:11:22:33:44:55",
        'mii_config': None,
        'virtual_interfaces': [virtual_controller_interface],
        'vsm_consumer_config': vsm_example
    })

    controller = Controller.model_validate({
        'name': 'controller1',
        'interfaces': [controller_iface],
        'power_distributor_config': {'name': 'PD_B', 'id': 200, 'max_efuses_connected': 5}
    

    })

    assert isinstance(controller.power_distributor_config, PowerDistributor)
    
def test_negative_vsm_with_wrong_class_id(virtual_controller_interface):
    vsm_example = {
            'efuse_id': 100, 'control_bit_position': 11, 'global_state_participant': {'parking': True, 'veh_off_user_on': False, 'veh_on_user_on': False, 'veh_on_user_off': False},
                'functional_state_participant':  {'entertainment_system': True, 'critical_ps': False, 'ext_lights': False, 'int_lights': False}, 'functional_state_requester': True, 
                    'class_id': 'D',  'power_distributor': {'name': 'PD_1', 'id': 100, 'max_efuses_connected': 27}
        }
    with pytest.raises(ValidationError) as e:
        controller_iface = ControllerInterface.model_validate({
            'name': 'iface1',
            'mac_address': "00:11:22:33:44:55",
            'mii_config': None,
            'virtual_interfaces': [virtual_controller_interface],
            'vsm_consumer_config': vsm_example
        })

def test_negative_two_vsm_masters(virtual_controller_interface):
    
    controller_iface = ControllerInterface.model_validate({
            'name': 'iface1',
            'mac_address': "00:11:22:33:44:55",
            'mii_config': None,
            'virtual_interfaces': [virtual_controller_interface],
            'vsm_master': True
        })
    
    controller = Controller.model_validate({
            'name' : 'controller_example',
            'interfaces' : [controller_iface]
        })
    ecu_port = EcuPort(name='test_ecu_port',mdi_config=BaseT1(speed=100,role="slave"))   
        
    conn = EcuPortToControllerInterface(ecu_port='test_ecu_port',controller_interface='iface1',id='conn1')
    int_topo = InternalTopology(connections = [conn])
    metadata = Information(name='ecu1',version='1.0',date='2nd Sept,2025')
    
    ecu_1 = Ecu(name = "ecu1",controllers= [controller],ports=[ecu_port],topology=int_topo,info=metadata)
    
    controller2_iface = ControllerInterface.model_validate({
            'name': 'iface2',
            'mac_address': "00:11:22:32:44:55",
            'mii_config': None,
            'virtual_interfaces': [virtual_controller_interface],
            'vsm_master': True
        })
    controller_2 = Controller.model_validate({
            'name' : 'controller_example_2',
            'interfaces' : [controller2_iface]
        })
    ecu_port_2 = EcuPort(name='test_ecu_port_2',mdi_config=BaseT1(speed=100,role="master"))   
        
    conn_2 = EcuPortToControllerInterface(ecu_port='test_ecu_port_2',controller_interface='iface2',id='conn1')
    int_topo_2 = InternalTopology(connections = [conn_2])
    metadata = Information(name='ecu2',version='1.0',date='2nd Sept,2025')
    
    ecu_2 = Ecu(name = "ecu2",controllers= [controller_2],ports=[ecu_port_2],topology=int_topo_2,info=metadata)
    conn_3 = ExternalConnection(id='conn4',ecu1_port="test_ecu_port",ecu2_port="test_ecu_port_2")
    info_flync = Information(name = 'FLYNC_1',version = "1.2", date = "4th September.2025")
    sys_topo = SystemTopology(connections=[conn_3])
    with pytest.raises(ValidationError) as e:
        flync = FlyncModel.model_validate({
            'ecus': [ecu_1,ecu_2],
            'system_topology': sys_topo,
            'info': info_flync
        })
        
# def test_negative_two_ecus_with_same_control_bit(virtual_controller_interface):
#     vsm_example = {
#             'efuse_id': 100, 'control_bit_position': 11, 'global_state_participant': {'parking': True, 'veh_off_user_on': False, 'veh_on_user_on': False, 'veh_on_user_off': False},
#                 'functional_state_participant':  {'entertainment_system': True, 'critical_ps': False, 'ext_lights': False, 'int_lights': False}, 'functional_state_requester': True, 
#                     'class_id': 'C'
#         }
#     controller_iface = ControllerInterface.model_validate({
#             'name': 'iface1',
#             'mac_address': "00:11:22:33:44:55",
#             'mii_config': None,
#             'virtual_interfaces': [virtual_controller_interface],
#             'vsm_master': True,
#             'vsm_consumer_config': vsm_example
#         })
    
#     controller = Controller.model_validate({
#             'name' : 'controller_example',
#             'interfaces' : [controller_iface]
#         })
#     ecu_port = EcuPort(name='test_ecu_port',mdi_config=BaseT1(speed=100,role="slave"))   
        
#     conn = EcuPortToControllerInterface(ecu_port='test_ecu_port',controller_interface='iface1',id='conn1')
#     int_topo = InternalTopology(connections = [conn])
#     metadata = Information(name='ecu1',version='1.0',date='2nd Sept,2025')
    
#     ecu_1 = Ecu(name = "ecu1",controllers= [controller],ports=[ecu_port],topology=int_topo,info=metadata)
    
#     vsm_example_2 = {
#             'efuse_id': 101, 'control_bit_position': 11, 'global_state_participant': {'parking': True, 'veh_off_user_on': False, 'veh_on_user_on': False, 'veh_on_user_off': False},
#                 'functional_state_participant':  {'entertainment_system': True, 'critical_ps': False, 'ext_lights': False, 'int_lights': False}, 'functional_state_requester': True, 
#                     'class_id': 'C',  'power_distributor': {'name': 'PD_2', 'id': 102, 'max_efuses_connected': 27}
#         }
    
#     controller2_iface = ControllerInterface.model_validate({
#             'name': 'iface2',
#             'mac_address': "00:11:22:32:44:55",
#             'mii_config': None,
#             'virtual_interfaces': [virtual_controller_interface],
#             'vsm_consumer_config': vsm_example_2
#         })
#     controller_2 = Controller.model_validate({
#             'name' : 'controller_example_2',
#             'interfaces' : [controller2_iface]
#         })
#     ecu_port_2 = EcuPort(name='test_ecu_port_2',mdi_config=BaseT1(speed=100,role="master"))   
        
#     conn_2 = EcuPortToControllerInterface(ecu_port='test_ecu_port_2',controller_interface='iface2',id='conn1')
#     int_topo_2 = InternalTopology(connections = [conn_2])
#     metadata = Information(name='ecu2',version='1.0',date='2nd Sept,2025')
    
#     ecu_2 = Ecu(name = "ecu2",controllers= [controller_2],ports=[ecu_port_2],topology=int_topo_2,info=metadata)
#     conn_3 = ExternalConnection(id='conn4',ecu1_port="test_ecu_port",ecu2_port="test_ecu_port_2")
#     info_flync = Information(name = 'FLYNC_1',version = "1.2", date = "4th September.2025")
#     sys_topo = SystemTopology(connections=[conn_3])
#     with pytest.raises(ValidationError) as e:
#         flync = FlyncModel.model_validate({
#             'ecus': [ecu_1,ecu_2],
#             'system_topology': sys_topo,
#             'info': info_flync
#         })
        
# def test_negative_two_ecus_with_same_efuse_id(virtual_controller_interface):
#     vsm_example = {
#             'efuse_id': 100, 'control_bit_position': 11, 'global_state_participant': {'parking': True, 'veh_off_user_on': False, 'veh_on_user_on': False, 'veh_on_user_off': False},
#                 'functional_state_participant':  {'entertainment_system': True, 'critical_ps': False, 'ext_lights': False, 'int_lights': False}, 'functional_state_requester': True, 
#                     'class_id': 'C'
#         }
#     controller_iface = ControllerInterface.model_validate({
#             'name': 'iface1',
#             'mac_address': "00:11:22:33:44:55",
#             'mii_config': None,
#             'virtual_interfaces': [virtual_controller_interface],
#             'vsm_master': True,
#             'vsm_consumer_config': vsm_example
#         })
    
#     controller = Controller.model_validate({
#             'name' : 'controller_example',
#             'interfaces' : [controller_iface]
#         })
#     ecu_port = EcuPort(name='test_ecu_port',mdi_config=BaseT1(speed=100,role="slave"))   
        
#     conn = EcuPortToControllerInterface(ecu_port='test_ecu_port',controller_interface='iface1',id='conn1')
#     int_topo = InternalTopology(connections = [conn])
#     metadata = Information(name='ecu1',version='1.0',date='2nd Sept,2025')
    
#     ecu_1 = Ecu(name = "ecu1",controllers= [controller],ports=[ecu_port],topology=int_topo,info=metadata)
    
#     vsm_example_2 = {
#             'efuse_id': 100, 'control_bit_position': 12, 'global_state_participant': {'parking': True, 'veh_off_user_on': False, 'veh_on_user_on': False, 'veh_on_user_off': False},
#                 'functional_state_participant':  {'entertainment_system': True, 'critical_ps': False, 'ext_lights': False, 'int_lights': False}, 'functional_state_requester': True, 
#                     'class_id': 'C',  'power_distributor': {'name': 'PD_2', 'id': 102, 'max_efuses_connected': 27}
#         }
    
#     controller2_iface = ControllerInterface.model_validate({
#             'name': 'iface2',
#             'mac_address': "00:11:22:32:44:55",
#             'mii_config': None,
#             'virtual_interfaces': [virtual_controller_interface],
#             'vsm_consumer_config': vsm_example_2
#         })
#     controller_2 = Controller.model_validate({
#             'name' : 'controller_example_2',
#             'interfaces' : [controller2_iface]
#         })
#     ecu_port_2 = EcuPort(name='test_ecu_port_2',mdi_config=BaseT1(speed=100,role="master"))   
        
#     conn_2 = EcuPortToControllerInterface(ecu_port='test_ecu_port_2',controller_interface='iface2',id='conn1')
#     int_topo_2 = InternalTopology(connections = [conn_2])
#     metadata = Information(name='ecu2',version='1.0',date='2nd Sept,2025')
    
#     ecu_2 = Ecu(name = "ecu2",controllers= [controller_2],ports=[ecu_port_2],topology=int_topo_2,info=metadata)
#     conn_3 = ExternalConnection(id='conn4',ecu1_port="test_ecu_port",ecu2_port="test_ecu_port_2")
#     info_flync = Information(name = 'FLYNC_1',version = "1.2", date = "4th September.2025")
#     sys_topo = SystemTopology(connections=[conn_3])
#     with pytest.raises(ValidationError) as e:
#         flync = FlyncModel.model_validate({
#             'ecus': [ecu_1,ecu_2],
#             'system_topology': sys_topo,
#             'info': info_flync
#         })