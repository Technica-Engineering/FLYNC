import pytest
from pydantic import ValidationError
from flync.flync_4_ecu.switch import Switch
from flync.flync_4_ecu.controller import ControllerInterface


def test_switch_host(vlan_entry, metadata_entry, switch_port, ipv4_entry, virtual_controller_interface):

    host_controller_example = {
        "name": "iface1",
        "mac_address": "10:10:10:22:22:22",
        "virtual_interfaces": [virtual_controller_interface],
    }

    switch_example = Switch.model_validate(
        {
            "meta": metadata_entry,
            "name": "switch_example",
            "vlans": [vlan_entry],
            "ports": [switch_port],
            "host_controller": host_controller_example,
        }
    )

    assert isinstance(switch_example.host_controller, ControllerInterface)
