import pathlib

import pytest

import flync.sdk.legacy.flync_parser as flync_parser
from flync.model.flync_4_ecu.ecu import Ecu
from flync.model.flync_4_someip import ServiceInterface
from flync.model.flync_4_topology.system_topology import SystemTopology
from flync.model.flync_model import (
    BaseT1,
    Ecu,
    EcuPort,
    FlyncGeneralConfig,
    FlyncModel,
    FlyncTopology,
    SystemMetadata,
    Mii,
    VlanEntry,
)
from flync.sdk.workspace.document import Document
from flync.sdk.workspace.flync_workspace import FlyncWorkspace


@pytest.fixture
def static_flync_object():

    # region model building

    ServiceInterface(name="s", service_id=1)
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
                name="a",
                ports=[
                    dict(
                        name="b",
                        silicon_port_no=1,
                        default_vlan_id=1,
                        mii_config=Mii(mode="mac"),
                    ),
                    dict(name="c", silicon_port_no=1, default_vlan_id=1),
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
        info={"name": "ecu1", "date": "01.04.2025", "ecu_version": "1.0"},
    )
    ecu: Ecu = Ecu.model_validate(kwargs)

    info_flync = SystemMetadata(
        name="FLYNC_1",
        model_version="1.2",
        date="4th September.2025",
        required_flync_version="0.2.0",
    )
    sys_topo = FlyncTopology(system_topology=SystemTopology(connections=[]))
    general_config = FlyncGeneralConfig()
    flync_test_dummy = FlyncModel.model_validate(
        {
            "ecus": [ecu],
            "topology": sys_topo,
            "metadata": info_flync,
            "general": general_config,
        }
    )
    # endregion
    return flync_test_dummy


@pytest.fixture
def folder_flync_object():
    basic_example_path = str(
        (
            pathlib.Path(__file__).resolve().parent
            / "input"
            / "flync_basic_example"
        )
    )
    return flync_parser.load_model(basic_example_path)


def create_yaml_document(uri: str, content: str) -> Document:
    doc = Document(uri, content)
    doc.parse()
    return doc


@pytest.fixture
def static_workspace():
    """
    Returns a FlyncWorkspace pre-loaded with a simple static YAML document.
    This can be used in tests that need a workspace containing known objects.
    """
    ws = FlyncWorkspace(name="static_workspace")
    yaml_content = """
    root:
      child: static_value
    """
    doc = create_yaml_document(uri="file://static.yaml", content=yaml_content)
    ws.open_document(uri=doc.uri, text=doc.text)
    return ws
