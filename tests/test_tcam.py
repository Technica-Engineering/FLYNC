from pydantic import ValidationError
from flync.flync_4_ecu.switch import Switch, TCAMRule, SwitchPort
import pytest

@pytest.fixture(autouse=True)
def reset_unique_name_cache():
    SwitchPort.NAMES = set()
    Switch.NAMES = set()

def test_positive_switch_tcam(metadata_entry, vlan_entry, switch_port):

    tcam_rule_example = [
        {
            "name": "tcam_rule_1",
            "match_filter": {
                "vlanid": 10,
                "src_ipv4": "10.10.5.5",
                "src_port": 40,
                "dst_port": {"from_value": 4, "to_value": 10},
            },
            "match_ports": [switch_port.name],
            "action": [{"type": "drop", "ports": [switch_port.name]}],
        }
    ]

    switch_example = Switch.model_validate(
        {
            "meta": metadata_entry,
            "name": "switch_example",
            "vlans": [vlan_entry],
            "ports": [switch_port],
            "tcam_rules": tcam_rule_example,
        }
    )

    assert isinstance(switch_example.tcam_rules[0], TCAMRule)


def test_negative_no_filter_switch_tcam(vlan_entry, switch_port):

    tcam_rule_example = [
        {
            "name": "tcam_rule_1",
            "match_ports": [switch_port.name],
            "action": [{"type": "drop", "ports": [switch_port.name]}],
        }
    ]
    with pytest.raises(ValidationError) as e:
        switch_example = Switch.model_validate(
            {
                "name": "switch_example",
                "vlans": [vlan_entry],
                "ports": [switch_port],
                "tcam_rules": tcam_rule_example,
            }
        )


def test_negative_no_name_switch_tcam(vlan_entry, switch_port):

    tcam_rule_example = [
        {
            "match_filter": {
                "vlanid": 10,
                "src_ipv4": "10.10.5.5",
                "src_port": 40,
                "dst_port": {"from_value": 4, "to_value": 10},
            },
            "match_ports": [switch_port.name],
            "action": [{"type": "drop", "ports": [switch_port.name]}],
        }
    ]
    with pytest.raises(ValidationError) as e:
        switch_example = Switch.model_validate(
            {
                "name": "switch_example",
                "vlans": [vlan_entry],
                "ports": [switch_port],
                "tcam_rules": tcam_rule_example,
            }
        )


def test_negative_no_action_switch_tcam(vlan_entry, switch_port):

    tcam_rule_example = [
        {
            "name": "tcam_rule_1",
            "match_ports": [switch_port.name],
            "match_filter": {
                "vlanid": 10,
                "src_ipv4": "10.10.5.5",
                "src_port": 40,
                "dst_port": {"from_value": 4, "to_value": 10},
            },
        }
    ]
    with pytest.raises(ValidationError) as e:
        switch_example = Switch.model_validate(
            {
                "name": "switch_example",
                "vlans": [vlan_entry],
                "ports": [switch_port],
                "tcam_rules": tcam_rule_example,
            }
        )


def test_negative_incorrect_filter_tcam(switch_port):

    match_filter_example = {
        "vlanid": "ten",
        "src_ipv4": "10.10.5.5",
        "src_port": 40,
        "dst_port": {"from_value": 4, "to_value": 10},
    }

    with pytest.raises(ValidationError) as e:
        tcam_rule = TCAMRule.model_validate(
            {
                "name": "tcam_rule_1",
                "match_ports": [switch_port.name],
                "match_filter": match_filter_example,
                "action": [{"type": "drop", "ports": [switch_port.name]}],
            }
        )

def test_negative_match_port_not_a_switch_port_tcam(vlan_entry, switch_port):

    tcam_rule_example = [
        {
            "name": "tcam_rule_1",
            "match_ports": ["port2"],
            "match_filter": {
                    "vlanid": 10,
                    "src_ipv4": "10.10.5.5",
                    "src_port": 40,
                    "dst_port": {"from_value": 4, "to_value": 10},
                },
            "action": [{"type": "drop", "ports": [switch_port.name]}],
        }
    ]
    with pytest.raises(ValidationError) as e:
        switch_example = Switch.model_validate(
            {
                "name": "switch_example",
                "vlans": [vlan_entry],
                "ports": [switch_port],
                "tcam_rules": tcam_rule_example,
            }
        )

def test_negative_action_port_not_a_switch_port_tcam(vlan_entry, switch_port):

    tcam_rule_example = [
        {
            "name": "tcam_rule_1",
            "match_ports": [switch_port.name],
            "match_filter": {
                    "vlanid": 10,
                    "src_ipv4": "10.10.5.5",
                    "src_port": 40,
                    "dst_port": {"from_value": 4, "to_value": 10},
                },
            "action": [{"type": "drop", "ports": ["port1"]}],
        }
    ]
    with pytest.raises(ValidationError) as e:
        switch_example = Switch.model_validate(
            {
                "name": "switch_example",
                "vlans": [vlan_entry],
                "ports": [switch_port],
                "tcam_rules": tcam_rule_example,
            }
        )

def test_negative_two_rules_having_same_name(vlan_entry, switch_port):

    tcam_rule_example = [
        {
            "name": "tcam_rule_1",
            "match_ports": [switch_port.name],
            "match_filter": {
                    "vlanid": 10,
                    "src_ipv4": "10.10.5.5",
                    "src_port": 40,
                    "dst_port": {"from_value": 4, "to_value": 10},
                },
            "action": [{"type": "drop", "ports": [switch_port.name]}],
        },
        {
            "name": "tcam_rule_1",
            "match_ports": [switch_port.name],
            "match_filter": {
                    "vlanid": 12,
                    "src_ipv4": "10.10.5.5",
                    "src_port": 40,
                    "dst_port": {"from_value": 4, "to_value": 10},
                },
            "action": [{"type": "drop", "ports": [switch_port.name]}],
        }
    ]
    with pytest.raises(ValidationError) as e:
        switch_example = Switch.model_validate(
            {
                "name": "switch_example",
                "vlans": [vlan_entry],
                "ports": [switch_port],
                "tcam_rules": tcam_rule_example,
            }
        )