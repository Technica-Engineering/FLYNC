import pytest

from pydantic import ValidationError
from flync.flync_model import MulticastGroup, SwitchPort, VlanEntry

def test_positive_multicast_group():
    mcast_group = {'address': '10.0.0.1', 'ports': ['port1', 'port2']}
    vlan_entry = VlanEntry.model_validate({
        'name': 'vlan_entry1',
        'id': 10,
        'default_priority': 1,
        'ports': ['port1', 'port2'],
        'multicast': [mcast_group]
    })

    assert isinstance(vlan_entry.multicast[0], MulticastGroup)
