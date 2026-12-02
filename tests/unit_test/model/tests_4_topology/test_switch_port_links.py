"""Unit tests for the switch-port links of the system topology."""

import pytest
from pydantic_core import PydanticCustomError

from flync.core.utils.exceptions import _validation_warnings
from flync.model.flync_4_ecu.phy import BASET1
from flync.model.flync_4_ecu.port import ECUPort
from flync.model.flync_4_topology import (
    ECUPortToSwitchPortConnection,
    EthernetPointToPointConnection,
    EthernetTopology,
    FLYNCTopology,
    SwitchPortToSwitchPortConnection,
)
from flync.model.flync_model import FLYNCModel
from tests.error_assertions import assert_bind_error, assert_no_findings
from tests.model_builders import make_ethernet_ecu, make_switch, make_system_metadata

# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


def _bind(link, ports, switches):
    link.bind({port.name: port for port in ports}, {switch.name: switch for switch in switches})
    return link


# ---------------------------------------------------------------------------
# ECU port ↔ switch port
# ---------------------------------------------------------------------------


def test_ecu_port_to_switch_port_binds_and_copies_the_phy() -> None:
    """The switch end has no PHY of its own, so it takes the one on the ECU port - both ends of a cable share it."""
    port = ECUPort(name="P1", mdi_config=BASET1(speed=1000))
    switch = make_switch(name="SW1")
    link = ECUPortToSwitchPortConnection(id="cp-1", ecu_port="P1", switch="SW1", switch_port="SP0")

    _bind(link, [port], [switch])

    assert link.ecu_port is port
    assert link.switch is switch
    assert link.switch_port is switch.ports[0]
    assert link.switch_port.mdi_config is port.mdi_config


@pytest.mark.parametrize(
    ("link", "expected_id", "fragment"),
    [
        pytest.param(
            ECUPortToSwitchPortConnection(id="cp-1", ecu_port="GHOST", switch="SW1", switch_port="SP0"),
            "FLYNC-TOP-MAJ-REF-491",
            "ECU port name GHOST",
            id="unknown-ecu-port",
        ),
        pytest.param(
            ECUPortToSwitchPortConnection(id="cp-1", ecu_port="P1", switch="GHOST", switch_port="SP0"),
            "FLYNC-TOP-MAJ-REF-492",
            "Switch name GHOST",
            id="unknown-switch",
        ),
        pytest.param(
            ECUPortToSwitchPortConnection(id="cp-1", ecu_port="P1", switch="SW1", switch_port="GHOST"),
            "FLYNC-TOP-MAJ-REF-493",
            "Switch port name GHOST",
            id="unknown-switch-port",
        ),
    ],
)
def test_ecu_port_to_switch_port_rejects_unknown_references(link, expected_id: str, fragment: str) -> None:
    """A link names its ends; an unresolvable one is an error of its own, not a silently dropped cable."""
    with pytest.raises(PydanticCustomError) as exc_info:
        _bind(link, [ECUPort(name="P1", mdi_config=BASET1())], [make_switch(name="SW1")])
    assert_bind_error(exc_info, expected_id, fragment)


# ---------------------------------------------------------------------------
# Switch port ↔ switch port
# ---------------------------------------------------------------------------


def test_switch_port_to_switch_port_binds_both_switches() -> None:
    """A switch-to-switch cable resolves one port on each of the two named switches."""
    first, second = make_switch(name="SW1"), make_switch(name="SW2")
    link = SwitchPortToSwitchPortConnection(id="cp-1", switch1="SW1", switch1_port="SP0", switch2="SW2", switch2_port="SP0")

    _bind(link, [], [first, second])

    assert link.switch1 is first
    assert link.switch2 is second
    assert link.switch1_port is first.ports[0]
    assert link.switch2_port is second.ports[0]


@pytest.mark.parametrize(
    ("link", "expected_id", "fragment"),
    [
        pytest.param(
            SwitchPortToSwitchPortConnection(id="cp-1", switch1="SW1", switch1_port="SP0", switch2="GHOST", switch2_port="SP0"),
            "FLYNC-TOP-MAJ-REF-492",
            "Switch name GHOST",
            id="unknown-second-switch",
        ),
        pytest.param(
            SwitchPortToSwitchPortConnection(id="cp-1", switch1="SW1", switch1_port="GHOST", switch2="SW1", switch2_port="SP0"),
            "FLYNC-TOP-MAJ-REF-493",
            "Switch port name GHOST",
            id="unknown-first-port",
        ),
        pytest.param(
            SwitchPortToSwitchPortConnection(id="cp-1", switch1="SW1", switch1_port="SP0", switch2="SW1", switch2_port="SP0"),
            "FLYNC-TOP-MAJ-CONS-494",
            "joins switch port SP0 to itself",
            id="port-to-itself",
        ),
    ],
)
def test_switch_port_to_switch_port_rejects_invalid_links(link, expected_id: str, fragment: str) -> None:
    """Both ends resolve, and a cable that joins a port to itself is a modelling mistake."""
    with pytest.raises(PydanticCustomError) as exc_info:
        _bind(link, [], [make_switch(name="SW1")])
    assert_bind_error(exc_info, expected_id, fragment)


# ---------------------------------------------------------------------------
# The topology's discriminated union and the unconnected-port report
# ---------------------------------------------------------------------------


def test_topology_discriminates_every_connection_type() -> None:
    """One list carries every physical link; the ``type`` tag picks the class."""
    topology = EthernetTopology.model_validate(
        {
            "connections": [
                {"type": "ecu_port_to_ecu_port", "id": "c1", "ecu1_port": "P1", "ecu2_port": "P2"},
                {"type": "ecu_port_to_switch_port", "id": "c2", "ecu_port": "P3", "switch": "SW1", "switch_port": "SP0"},
                {"type": "switch_port_to_switch_port", "id": "c3", "switch1": "SW1", "switch1_port": "SP0", "switch2": "SW2", "switch2_port": "SP0"},
            ]
        }
    )

    assert [type(connection) for connection in topology.connections] == [
        EthernetPointToPointConnection,
        ECUPortToSwitchPortConnection,
        SwitchPortToSwitchPortConnection,
    ]
    assert topology.connections[1].model_dump(by_alias=True) == {
        "type": "ecu_port_to_switch_port",
        "id": "c2",
        "ecu_port": "P3",
        "switch": "SW1",
        "switch_port": "SP0",
    }


def test_port_wired_to_a_switch_is_not_reported_unconnected() -> None:
    """A cable to a switch port is a peer for the ECU port, so the unconnected-port pass stays quiet."""
    ecu = make_ethernet_ecu(name="ECU1")
    switch = make_switch(name="SW1")
    topology = FLYNCTopology(
        ethernet_topology=EthernetTopology(
            connections=[ECUPortToSwitchPortConnection(id="cp-1", ecu_port=ecu.ports[0].name, switch="SW1", switch_port="SP0")]
        )
    )

    token = _validation_warnings.set([])
    try:
        model = FLYNCModel(
            ecus=[ecu],
            standalone_switches=[switch],
            topology=topology,
            metadata=make_system_metadata(),
        )
        assert_no_findings((model, list(_validation_warnings.get() or [])))
    finally:
        _validation_warnings.reset(token)
