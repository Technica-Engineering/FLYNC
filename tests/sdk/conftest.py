import pathlib

import pytest

import flync.sdk.legacy.flync_parser as flync_parser
from flync.model.flync_4_someip import SOMEIPServiceInterface
from flync.model.flync_4_topology.system_topology import SystemTopology
from flync.model.flync_4_ecu import (
    BASET1,
    ECU,
    MII,
    ECUPort,
    VLANEntry,
)
from flync.model.flync_model import (
    FLYNCGeneralConfig,
    FLYNCModel,
    FLYNCTopology,
    SystemMetadata,
)
from flync.sdk.workspace.document import Document
from flync.sdk.workspace.flync_workspace import FLYNCWorkspace


@pytest.fixture
def static_flync_object():

    # region model building

    SOMEIPServiceInterface(name="s", service_id=1)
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
                        mii_config=MII(mode="mac"),
                    ),
                    dict(name="c", silicon_port_no=1, default_vlan_id=1),
                ],
                vlans=[
                    VLANEntry(
                        name="vlan10", id=1, default_priority=1, ports=["a"]
                    )
                ],
            )
        ],
        controllers=[],
        ports=[
            ECUPort(
                name="test_ecu_port",
                mdi_config=BASET1(speed=100, role="slave"),
                mii_config=MII(mode="phy"),
            )
        ],
        info={"name": "ecu1", "date": "01.04.2025", "ecu_version": "1.0"},
    )
    ecu: ECU = ECU.model_validate(kwargs)

    info_flync = SystemMetadata(
        name="FLYNC_1",
        model_version="1.2",
        date="4th September.2025",
        required_flync_version="0.2.0",
    )
    sys_topo = FLYNCTopology(system_topology=SystemTopology(connections=[]))
    general_config = FLYNCGeneralConfig()
    flync_test_dummy = FLYNCModel.model_validate(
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
    Returns a FLYNCWorkspace pre-loaded with a simple static YAML document.
    This can be used in tests that need a workspace containing known objects.
    """
    ws = FLYNCWorkspace(name="static_workspace")
    yaml_content = """
    root:
      child: static_value
    """
    doc = create_yaml_document(uri="file://static.yaml", content=yaml_content)
    ws.open_document(uri=doc.uri, text=doc.text)
    return ws
