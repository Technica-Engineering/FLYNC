import pytest
from flync.flync_4_tsn.qos import TrafficClass,CbsShaper
from flync.flync_4_ecu.switch import SwitchPort
from pydantic import ValidationError

def test_positive_traffic_class_definition(CBSShaper_entry: CbsShaper):
    traffic_class_example={'name':'Low_Priority_Traffic',
                           'priority':1,
                           'internal_priority_values':[0,1],
                           'selection_mechanisms':CBSShaper_entry}
    switch_port=SwitchPort(name="Ingress_port_A",silicon_port_no=1,default_vlan_id=35,traffic_classes=[traffic_class_example])
    assert isinstance(switch_port.traffic_classes[0],TrafficClass)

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