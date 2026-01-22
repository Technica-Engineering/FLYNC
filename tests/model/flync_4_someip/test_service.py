"""test service class"""

import ipaddress

import pytest

from flync.model.flync_4_someip import (
    Event,
    Eventgroup,
    Field,
    ServiceInterface,
    UInt8,
    is_multicast,
)


def test_service_check_for_fields_without_eg(metadata_entry):
    f = Field(name="a", parameters=[UInt8()])
    e = Event(name="e", parameters=[UInt8()], event_id=1)
    s = ServiceInterface(
        meta = metadata_entry,
        name="a",
        service_id=0x1,
        fields=[f],
        eventgroups=[Eventgroup(name="eg", eventgroup_id=1, events=[e])],
    )
    s.check_for_fields_without_eventgroup()


def test_is_multicast():
    unicast_ipv4 = ipaddress.ip_address("127.0.0.1")
    with pytest.raises(ValueError):
        is_multicast(ipaddress.ip_address(unicast_ipv4))
    multicast_address = ipaddress.ip_address("224.245.1.1")
    assert is_multicast(multicast_address) == multicast_address
