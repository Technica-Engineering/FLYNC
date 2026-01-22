import pytest

from flync.model.flync_4_ecu.internal_topology import (
    EcuPortToSwitchPort,
    InternalTopology,
    SwitchPortToControllerInterface,
    SwitchPortToSwitchPort,
)


def test_internal_topology_chooses_ecu_port_to_switch_port_if_type_expected():
    kwargs = {
        "connections": [
            {
                "type": "ecu_port_to_switch_port",
                "id": "1",
                "ecu_port": "a",
                "switch_port": "b",
            }
        ]
    }
    st = InternalTopology.model_validate(kwargs)
    assert isinstance(st.connections[0].root, EcuPortToSwitchPort)


def test_internal_topology_chooses_switch_port_to_controller_interface_if_type_expected():
    kwargs = {
        "connections": [
            {
                "type": "switch_port_to_controller_interface",
                "id": "1",
                "switch_port": "a",
                "controller_interface": "b",
            }
        ]
    }
    st = InternalTopology.model_validate(kwargs)
    assert isinstance(st.connections[0].root, SwitchPortToControllerInterface)


def test_internal_topology_chooses_switch_to_switch_same_ecu_if_type_expected():
    kwargs = {
        "connections": [
            {
                "type": "switch_to_switch_same_ecu",
                "id": "1",
                "switch_port": "a",
                "switch2_port": "b",
            }
        ]
    }
    st = InternalTopology.model_validate(kwargs)
    assert isinstance(st.connections[0].root, SwitchPortToSwitchPort)


# def test_internal_topology_ecu_port_to_switch_connection_ecu_port_resolved_correctly():
#     kwargs = {
#         "connections": [
#             {
#                 "type": "ecu_port_to_switch_port",
#                 "id": "1",
#                 "ecu_port": 'valid_ecu_port',
#                 "switch_port": 'valid_switch_port'
#             }
#         ]
#     }
#     st = InternalTopology.model_validate(kwargs)
#     assert isinstance(st.connections[0].root, EcuPortToSwitchPort)
#     assert isinstance(st.connections[0].root.ecu_port, EcuPort)
#     assert isinstance(st.connections[0].root.switch_port, SwitchPort)
