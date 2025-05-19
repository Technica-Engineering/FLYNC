import pytest
from flync.flync_4_tsn.qos import TrafficClass,CbsShaper,AtsShaper,SingleRateTwoColorMarker,AtsInstance,SingleRateThreeColorMarker,DoubleRateThreeColorMarker,Stream
from flync.flync_4_ecu.switch import SwitchPort
from pydantic import ValidationError

def test_positive_traffic_class_definition_cbs_shaper(CBSShaper_entry: CbsShaper):
    traffic_class_example={'name':'Low_Priority_Traffic',
                           'priority':1,
                           'internal_priority_values':[0,1],
                           'selection_mechanisms':CBSShaper_entry}
    switch_port=SwitchPort(name="Ingress_port_A",silicon_port_no=1,default_vlan_id=35,traffic_classes=[traffic_class_example])
    assert isinstance(switch_port.traffic_classes[0],TrafficClass)

def test_positive_traffic_class_definition_AtsShaper(AtsShaper_entry: AtsShaper):
    traffic_class_example={'name':'Low_Priority_Traffic',
                           'priority':1,
                           'internal_priority_values':[0,1],
                           'selection_mechanisms':AtsShaper_entry}
    switch_port=SwitchPort(name="Ingress_port_A",silicon_port_no=1,default_vlan_id=35,traffic_classes=[traffic_class_example])
    assert isinstance(switch_port.traffic_classes[0],TrafficClass)
    
def test_negative_traffic_class_priority(CBSShaper_entry: CbsShaper):
    traffic_class_example={'name':'Low_Priority_Traffic',
                           'priority':10,
                           'internal_priority_values':[0,1],
                           'selection_mechanisms':CBSShaper_entry}
    with pytest.raises(ValidationError) as e:
        switch_port=SwitchPort.model_validate({
            'name':'Ingress_port_A',
            'silicon_port_no':1,
            'default_vlan_id':35,
            'traffic_classes':[traffic_class_example]})
    
def test_negative_cbs_shaper_idle_slope():
    cbs_shaper_example={'type':'cbs',
                        'idleslope':2000000000,
                        'hilimit':400000,
                        'lolimit': -100000}
    with pytest.raises(ValidationError) as e:
       traffic_class_example=TrafficClass.model_validate({
        'name': 'Low_Priority_Traffic',
        'priority':1,
        'internal_priority_values':[0,1],
        'selection_mechanisms':cbs_shaper_example})

def test_negative_cbs_shaper_hi_limit():
    cbs_shaper_example={'type':'cbs',
                        'idleslope':200000,
                        'hilimit':4000000000,
                        'lolimit': -100000}
    with pytest.raises(ValidationError) as e:
       traffic_class_example=TrafficClass.model_validate({
        'name': 'Low_Priority_Traffic',
        'priority':1,
        'internal_priority_values':[0,1],
        'selection_mechanisms':cbs_shaper_example})
       
def test_negative_cbs_shaper_lo_limit():
    cbs_shaper_example={'type':'cbs',
                        'idleslope':200000,
                        'hilimit':400000,
                        'lolimit': 100000}
    with pytest.raises(ValidationError) as e:
       traffic_class_example=TrafficClass.model_validate({
        'name': 'Low_Priority_Traffic',
        'priority':1,
        'internal_priority_values':[0,1],
        'selection_mechanisms':cbs_shaper_example})
       
def test_negative_max_sdu_size():
    cbs_shaper_example={'type':'cbs',
                        'idleslope':200000,
                        'hilimit':400000,
                        'lolimit': 100000}
    with pytest.raises(ValidationError) as e:
       traffic_class_example=TrafficClass.model_validate({
        'name': 'Low_Priority_Traffic',
        'priority':1,
        'internal_priority_values':[0,1],
        'selection_mechanisms':cbs_shaper_example})
       
def test_negative_cbs_shaper_lo_limit():
    cbs_shaper_example={'type':'cbs',
                        'idleslope':200000,
                        'hilimit':400000,
                        'lolimit': 100000}
    with pytest.raises(ValidationError) as e:
       traffic_class_example=TrafficClass.model_validate({
        'name': 'Low_Priority_Traffic',
        'priority':1,
        'internal_priority_values':[0,1],
        'selection_mechanisms':cbs_shaper_example})

def test_positive_SingleRateTwoColorMarker(SingleRateTwoColorMarker_entry:SingleRateTwoColorMarker,AtsInstance_entry:AtsInstance):
    stream_example={'name':'Stream1',
                           'stream_identification':[],
                           'drop_at_ingress':False,
                           'max_sdu_size':1400,
                           'policer':SingleRateTwoColorMarker_entry,
                           'ipv':5,
                           'ats':AtsInstance_entry
                           }
    switch_port=SwitchPort(name="Ingress_port_A",silicon_port_no=1,default_vlan_id=35,ingress_streams=[stream_example])
    assert isinstance(switch_port.ingress_streams[0],Stream)
def test_positive_SingleRateThreeColorMarker(SingleRateThreeColorMarker_entry:SingleRateThreeColorMarker,AtsInstance_entry:AtsInstance):
    stream_example={'name':'Stream1',
                           'stream_identification':[],
                           'drop_at_ingress':False,
                           'max_sdu_size':1400,
                           'policer':SingleRateThreeColorMarker_entry,
                           'ipv':5,
                           'ats':AtsInstance_entry
                           }
    switch_port=SwitchPort(name="Ingress_port_A",silicon_port_no=1,default_vlan_id=35,ingress_streams=[stream_example])
    assert isinstance(switch_port.ingress_streams[0],Stream)
    
def test_positive_DoubleRateThreeColorMarker(DoubleRateThreeColorMarker_entry:DoubleRateThreeColorMarker,AtsInstance_entry:AtsInstance):
    stream_example={'name':'Stream1',
                           'stream_identification':[],
                           'drop_at_ingress':False,
                           'max_sdu_size':1400,
                           'policer':DoubleRateThreeColorMarker_entry,
                           'ipv':5,
                           'ats':AtsInstance_entry
                           }
    switch_port=SwitchPort(name="Ingress_port_A",silicon_port_no=1,default_vlan_id=35,ingress_streams=[stream_example])
    assert isinstance(switch_port.ingress_streams[0],Stream)