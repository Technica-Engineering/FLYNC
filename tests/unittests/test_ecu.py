import pytest
from flync.flync_model import Ecu, Controller, EcuPort, Switch, VlanEntry, Mii, Rmii, Sgmii, Rgmii
from flync.flync_4_someip import ServiceInterface, SomeIpServiceDeployment

def test_ecu_parsing_from_dicts(ecu_port: EcuPort):
    ServiceInterface(name="s", service_id=1)
    kwargs = dict(
        name = "test",
        topology = {
            "connections": [
                {
                    "type": "ecu_port_to_switch_port",
                    "id": "1",
                    "ecu_port": "valid_ecu_port",
                    "switch_port": "b"
                },
            ]
        },
        switches = [
            dict(
                name="a",
                ports=[
                    dict(name="b", silicon_port_no=-1, default_vlan_id=1, mii_config=Mii(mode="MAC"))
                ],
                internal_ports=[
                    dict(name="c", silicon_port_no=-1, default_vlan_id=1)
                ],
                vlans=[
                    VlanEntry(name="vlan10", id=1, default_priority=1, ports=["a"])
                ]
            )
        ],
        controllers= [],
        ports=[
            ecu_port.model_dump()
        ],
        someip_deployments=[
            {
                'type': 'provider',
                'service': '__anchor__!!!service_0x1_0',
                'instance_id': 1,
                'ip_address': '127.0.0.1',
                'udp_endpoint': {
                    'port': 123
                }
            }
        ]
    )
    ecu: Ecu = Ecu.model_validate(kwargs)
    # EcuPort(**ecu_port.model_dump())
    # test if connections[0].ecu_port belongs to our created Ecu
    assert id(ecu.topology.connections[0].root.ecu_port) in [id(e) for e in ecu.ports]
    # e1 = EcuPort.model_validate_json(ecu_port.model_dump_json())
    # e1.name = "d"
    # ecu.topology.connections[0].ecu_port = e1

# def test_ecu_parsing_ecu_port_to_controller(ecu_port: EcuPort, controller: Controller):
#     ctrl = Controller.model_validate(controller.model_dump())
#     ctrl.interfaces[0].mii_config.miimode = "PHY"
#     kwargs = dict(
#         name = "test",
#         topology = {
#             "connections": [
#                 {
#                     "id": "1",
#                     "ecu_port": "valid_ecu_port",
#                     "iface": "ci"
#                 },
#             ]
#         },
#         switches = [
#             dict(
#                 name="a",
#                 ports=[
#                     dict(name="b", silicon_port_no=-1, default_vlan_id=1, mii_config=MiiConfig(type=ValidMiiType.rmii, speed=ValidSpeed.mbit_1000, miimode=ValidMiiMode.phy_mode))
#                 ],
#                 internal_ports=[
#                     dict(name="c", silicon_port_no=-1, default_vlan_id=1)
#                 ],
#                 vlans=[
#                     VlanEntry(name="vlan10", id=1, default_priority=1, ports=["a"])
#                 ]
#             )
#         ],
#         controllers= [
#             ctrl.model_dump()
#         ],
#         ports=[
#             ecu_port.model_dump()
#         ]
#     )
#     ecu: Ecu = Ecu.model_validate(kwargs)
#     # EcuPort(**ecu_port.model_dump())
#     # test if connections[0].ecu_port belongs to our created Ecu
#     assert id(ecu.topology.connections[0].ecu_port) in [id(e) for e in ecu.ports]