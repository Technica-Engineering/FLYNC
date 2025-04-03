# import pytest
# from flync.flync_model import Ecu, EcuPortToSwitchConnection, Controller, EcuPortConfig, EcuPort, Switch, VlanEntry, Mii, Rmii, Sgmii, Rgmii

# def test_ecu_parsing_from_dicts(ecu_port: EcuPort):
#     kwargs = dict(
#         name = "test",
#         topology = {
#             "connections": [
#                 {
#                     "type": "ecu_port_to_switch_phy",
#                     "id": "1",
#                     "ecu_port": "valid_ecu_port",
#                     "switch_port": "b"
#                 },
#             ]
#         },
#         switches = [
#             dict(
#                 name="a",
#                 ports=[
#                     dict(name="b", silicon_port_no=-1, default_vlan_id=1, mii_config=Mii(mode="MAC"))
#                 ],
#                 internal_ports=[
#                     dict(name="c", silicon_port_no=-1, default_vlan_id=1)
#                 ],
#                 vlans=[
#                     VlanEntry(name="vlan10", id=1, default_priority=1, ports=["a"])
#                 ]
#             )
#         ],
#         controllers= [],
#         ports=[
#             ecu_port.model_dump()
#         ]
#     )
#     ecu: Ecu = Ecu.model_validate(kwargs)
#     # EcuPort(**ecu_port.model_dump())
#     # test if connections[0].ecu_port belongs to our created Ecu
#     assert id(ecu.topology.connections[0].ecu_port) in [id(e) for e in ecu.ports]
#     # e1 = EcuPort.model_validate_json(ecu_port.model_dump_json())
#     # e1.name = "d"
#     # ecu.topology.connections[0].ecu_port = e1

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