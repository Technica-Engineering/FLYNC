import pytest
from flync.flync_conf_factory import InternalTopology, EcuToSwitchConnection, ValidInternalConnectionTypes, EcuPort, MdiConfig, ValidMdiMode, ValidMdiRole, ValidSpeed, ValidDuplexMode, SwitchPort

def test_internal_topology_chooses_ecu_to_switch_connection_if_type_expected():
    kwargs = {
        "connections": [
            {
                "type": ValidInternalConnectionTypes.ecu_port_to_switch_phy,
                "id": "1",
                "component1_name": "a",
                "component2_name": "b"
            }
        ]
    }
    st = InternalTopology.model_validate(kwargs)
    assert isinstance(st.connections[0], EcuToSwitchConnection)

def test_internal_topology_chooses_ecu_to_switch_connection_if_type_is_string():
    kwargs = {
        "connections": [
            {
                "type": "ecu_port_to_switch_phy",
                "id": "1",
                "component1_name": "a",
                "component2_name": "b"
            }
        ]
    }
    st = InternalTopology.model_validate(kwargs)
    assert isinstance(st.connections[0], EcuToSwitchConnection)

def test_internal_topology_ecu_to_switch_connection_ecu_port_resolved_correctly():
    kwargs = {
        "connections": [
            {
                "type": "ecu_port_to_switch_phy",
                "id": "1",
                "component1_name": "a",
                "component2_name": "b"
            }
        ]
    }
    st = InternalTopology.model_validate(kwargs)
    assert isinstance(st.connections[0], EcuToSwitchConnection)
    assert isinstance(st.connections[0].ecu_port, EcuPort)
    assert isinstance(st.connections[0].switch_port, SwitchPort)