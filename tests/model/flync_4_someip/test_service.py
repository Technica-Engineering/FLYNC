"""test service class"""

import pytest
import ipaddress
from flync.model.flync_4_someip import (
    ServiceInterface,
    Eventgroup,
    Event,
    Field,
    UInt8,
    Parameters
)
from flync.core.utils.base_utils import is_ip_multicast

def test_service_check_for_fields_without_eg(metadata_entry):
    f = Field(name="a", parameters=[UInt8()])
    e = Event(
        name="t",
        id=0x0001,
        parameters=[Parameters(name="p1", type="uint8")],
    )
    
    s = ServiceInterface(
        meta = metadata_entry,
        name="a",
        id=0x1,
        fields=[f],
        eventgroups=[Eventgroup(name="eg", id=1, events=[e], multicast_threshold=10)],
    )
    s.check_for_fields_without_eventgroup()


def test_is_multicast():
    unicast_ipv4 = ipaddress.ip_address("127.0.0.1")
    assert is_ip_multicast(unicast_ipv4)[0] == False
    multicast_address = ipaddress.ip_address("224.245.1.1")
    assert is_ip_multicast(multicast_address)[0] == True
