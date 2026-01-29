import pytest
from flync.model.flync_4_someip import (
    ServiceInterface,
    SomeIpServiceDeployment,
)
from pathlib import Path
from flync.model.flync_4_ecu import (
    BaseT1,
    Controller,
    Ecu,
    EcuPort,
    Mii,
    Rgmii,
    Rmii,
    Sgmii,
    Switch,
    VlanEntry,
)


def test_ecu_parsing_from_dicts(metadata_entry,embedded_metadata_entry, ecu_port: EcuPort, MII_entry):
    ServiceInterface(meta=metadata_entry, name="s", service_id=1)
    kwargs = dict(
        name="test",
        topology={
            "connections": [
                {
                    "type": "ecu_port_to_switch_port",
                    "id": "1",
                    "ecu_port": "test_ecu_port",
                    "switch_port": "b",
                },
            ]
        },
        switches=[
            dict(
                meta=embedded_metadata_entry,
                name="a",
                ports=[
                    dict(
                        name="b",
                        silicon_port_no=1,
                        default_vlan_id=1,
                        mii_config=Mii(mode="mac"),
                    ),
                    dict(name="c", silicon_port_no=2, default_vlan_id=1),
                ],
                vlans=[
                    VlanEntry(
                        name="vlan10", id=1, default_priority=1, ports=["a"]
                    )
                ],
            )
        ],
        controllers=[],
        ports=[
            EcuPort(
                name="test_ecu_port",
                mdi_config=BaseT1(speed=100, role="slave"),
                mii_config=Mii(mode="phy"),
            )
        ],
        ecu_metadata=metadata_entry,
    )
    # print(ecu_port_example)
    # assert isinstance(ecu_port_example,EcuPort)
    print("JOb", kwargs)
    ecu: Ecu = Ecu.model_validate(kwargs)

    # test if connections[0].ecu_port belongs to our created Ecu
    # assert id(ecu.topology.connections[0].root.ecu_port) in [id(e) for e in ecu.ports]
    # switches = Switch.model_validate(
    #         dict(
    #             name="a",
    #             ports=[
    #                 dict(name="b", silicon_port_no=1, default_vlan_id=1, mii_config=Mii(mode="MAC")),
    #                 dict(name="c", silicon_port_no=1, default_vlan_id=1)
    #             ],
    #             vlans=[
    #                 VlanEntry(name="vlan10", id=1, default_priority=1, ports=["a"])
    #             ]
    #         )
    #     )
def test_ecu_loding_without_general():
    file_path = Path("examples/flync_basic_example")
    with pytest.raises(ValueError):
        ecu = Ecu.load_from_folder(ecu_name="ecu1", base_dir=file_path)
