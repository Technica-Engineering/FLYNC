"""System tests (negative) for the Ethernet Layer 1 feature."""

import pytest
from pydantic import ValidationError

from flync.core.utils.exceptions_handling import validate_with_policy
from flync.model.flync_4_ecu.controller import (
    Controller,
    EthernetInterface,
    EthernetInterfaceConfig,
    VirtualControllerInterface,
)
from flync.model.flync_4_ecu.ecu import ECU
from flync.model.flync_4_ecu.ethernet_port import EthernetPort
from flync.model.flync_4_ecu.internal_topology import ECUPortToControllerInterface, InternalConnectionUnion, InternalTopology
from flync.model.flync_4_ecu.mii import MII
from flync.model.flync_4_ecu.phy import BASET1, BASET1S
from flync.model.flync_4_ecu.sockets import IPv4AddressEndpoint
from flync.model.flync_4_metadata.metadata import BaseVersion, ECUMetadata, EmbeddedMetadata, SystemMetadata
from flync.model.flync_4_topology.ethernet_multidrop import EthernetMultidropConnection
from flync.model.flync_4_topology.ethernet_topology import EthernetPointToPointConnection, EthernetTopology
from flync.model.flync_4_topology.flync_topology import FLYNCTopology
from flync.model.flync_model import FLYNCModel
from tests.error_assertions import assert_single_error, assert_single_warning

_VERSION = BaseVersion(version_schema="semver", version="0.16.0")

_WARNING_VERSION = "0.16.0"

_MACS = ["00:00:5e:00:53:%02x" % i for i in range(1, 30)]
_IPS = ["192.0.2.%d" % i for i in range(1, 30)]


def _ecu(idx, port_name, mdi, mii=None, mii_iface=None):
    """One ECU with a single Ethernet port, unique MAC/IP by *idx*."""
    embedded = EmbeddedMetadata(type="embedded", author="test", compatible_flync_version=_VERSION, target_system="layer1")
    addr = IPv4AddressEndpoint(address=_IPS[idx], ipv4netmask="192.0.0.0")
    vif = VirtualControllerInterface(name=f"e{idx}_vif", vlanid=55, addresses=[addr])
    iface = EthernetInterface(
        name="eth_iface1",
        interface_config=EthernetInterfaceConfig(mac_address=_MACS[idx], virtual_interfaces=[vif], mii_config=mii_iface),
    )
    controller = Controller(name="ctrl1", controller_metadata=embedded, ethernet_interfaces=[iface])
    port = EthernetPort(name=port_name, mdi_config=mdi, mii_config=mii)
    connection = ECUPortToControllerInterface(
        type="ecu_port_to_controller_interface",
        id=f"e{idx}_int",
        ecu_port=port_name,
        controller_interface="eth_iface1",
    )
    internal = InternalTopology(connections=[InternalConnectionUnion(root=connection)])
    return ECU(
        name=f"ecu{idx}",
        ethernet_ports=[port],
        controllers=[controller],
        topology=internal,
        ecu_metadata=ECUMetadata(type="ecu", author="test", compatible_flync_version=_VERSION),
    )


def _system_metadata():
    return SystemMetadata(author="test", compatible_flync_version=_VERSION, release=_VERSION, oem="test", platform="layer1")


def _model(ecus, connections):
    return FLYNCModel(
        ecus=ecus,
        topology=FLYNCTopology(ethernet_topology=EthernetTopology(connections=connections)),
        metadata=_system_metadata(),
    )


# ---------------------------------------------------------------------------
# Point-to-point compatibility (both ends of a link must agree on Layer 1)
# ---------------------------------------------------------------------------


def invalid_multidrop_port_in_point_to_point():
    """A 10BASE-T1S multidrop (mixing segment) port cannot serve as one end of a point-to-point link."""
    ecu1 = _ecu(0, "ecu0p1", BASET1S(speed=10, duplex="half", topology="multidrop"))
    ecu2 = _ecu(1, "ecu1p1", BASET1S(speed=10, duplex="half", topology="multidrop"))
    conn = EthernetPointToPointConnection(id="link", ecu1_port="ecu0p1", ecu2_port="ecu1p1")
    return _model([ecu1, ecu2], [conn])


def invalid_mii_mdi_speed_mismatch():
    """A port's MII must run at a speed that carries its MDI (MDI <= MII, unless the MII is XFI)."""
    mdi = BASET1(mode="base_t1", speed=100, role="master")
    port_mii = MII(type="mii", speed=10, mode="phy")
    iface_mii = MII(type="mii", speed=10, mode="mac")
    return _model([_ecu(0, "p1", mdi, mii=port_mii, mii_iface=iface_mii)], [])


@pytest.mark.parametrize(
    "invalid_model_func,error_id,message_fragment",
    [
        pytest.param(invalid_multidrop_port_in_point_to_point, "FLYNC-TOP-MAJ-CONS-317", "multidrop port", id="multidrop_in_p2p"),
        pytest.param(invalid_mii_mdi_speed_mismatch, "FLYNC-ECU-MAJ-CONS-081", "compatible speed", id="mii_mdi_speed_mismatch"),
    ],
)
def test_invalid_layer1_models_raise(invalid_model_func, error_id, message_fragment):
    """
    ============================================================
    TEST NAME: an invalid Ethernet Layer 1 configuration is rejected
                at the complete-system level
    RULE / CONSTRAINT: RULE-S1-003 (a multidrop port cannot serve a
                      point-to-point link) and the MII/MDI speed-compatibility rule
    ============================================================

    The invalid Layer 1 state (a multidrop port on a point-to-point link,
    or an MDI the MII speed cannot carry) is assembled into a full FLYNCModel and
    must be rejected with the single pinned FLYNC error at model build time.
    """
    with pytest.raises(ValidationError) as exc_info:
        invalid_model_func()
    assert_single_error(exc_info, error_id, message_fragment)


# ---------------------------------------------------------------------------
# Multidrop (10BASE-T1S mixing segment) consistency
# ---------------------------------------------------------------------------


def _multidrop_pair(ecu2_mdi) -> FLYNCModel:
    """One mixing segment of two half-duplex multidrop nodes, ECU 2 using *ecu2_mdi*."""
    ecu1 = _ecu(0, "n1_p1", BASET1S(speed=10, duplex="half", topology="multidrop"))
    ecu2 = _ecu(1, "n2_p1", ecu2_mdi)
    segment = EthernetMultidropConnection(
        id="seg",
        plca={"transmit_opportunity_count": 4, "to_timer": 32},
        nodes=[{"ecu_port": "n1_p1", "node_id": 0}, {"ecu_port": "n2_p1", "node_id": 1}],
    )
    return _model([ecu1, ecu2], [segment])


def invalid_multidrop_two_coordinators():
    """Two nodes on one segment both claiming slot 0; a mixing segment needs exactly one coordinator."""
    ecu1 = _ecu(0, "n1_p1", BASET1S(speed=10, duplex="half", topology="multidrop"))
    ecu2 = _ecu(1, "n2_p1", BASET1S(speed=10, duplex="half", topology="multidrop"))
    segment = EthernetMultidropConnection(
        id="seg",
        plca={"transmit_opportunity_count": 4, "to_timer": 32},
        nodes=[{"ecu_port": "n1_p1", "node_id": 0}, {"ecu_port": "n2_p1", "node_id": 0}],
    )
    return _model([ecu1, ecu2], [segment])


def invalid_multidrop_slot_outside_cycle():
    """A node claims slot 5, but the cycle only holds slots 0-3, so that node can never transmit."""
    ecu1 = _ecu(0, "n1_p1", BASET1S(speed=10, duplex="half", topology="multidrop"))
    ecu2 = _ecu(1, "n2_p1", BASET1S(speed=10, duplex="half", topology="multidrop"))
    segment = EthernetMultidropConnection(
        id="seg",
        plca={"transmit_opportunity_count": 4, "to_timer": 32},
        nodes=[{"ecu_port": "n1_p1", "node_id": 0}, {"ecu_port": "n2_p1", "node_id": 5}],
    )
    return _model([ecu1, ecu2], [segment])


def invalid_full_duplex_on_multidrop_segment():
    """A shared mixing segment is half duplex, so a node port declaring ``duplex: full`` is rejected."""
    return _multidrop_pair(BASET1S(speed=10, duplex="full", topology="multidrop"))


def invalid_autonegotiation_on_multidrop_segment():
    """Autonegotiation needs two peers on a link; a shared-medium node may not enable it."""
    return _multidrop_pair(BASET1S(speed=10, duplex="half", topology="multidrop", autonegotiation=True))


@pytest.mark.parametrize(
    "invalid_model_func,error_id,message_fragment",
    [
        pytest.param(
            invalid_multidrop_two_coordinators,
            "FLYNC-TOP-MAJ-CONS-325",
            "exactly one coordinator is required",
            id="two_coordinators",
        ),
        pytest.param(
            invalid_multidrop_slot_outside_cycle,
            "FLYNC-TOP-MAJ-CONS-320",
            "slot outside the cycle",
            id="slot_outside_cycle",
        ),
        pytest.param(
            invalid_full_duplex_on_multidrop_segment,
            "FLYNC-ECU-MAJ-CONS-324",
            "A shared multidrop segment has to be half duplex",
            id="full_duplex_on_multidrop",
        ),
        pytest.param(
            invalid_autonegotiation_on_multidrop_segment,
            "FLYNC-ECU-MAJ-CONS-319",
            "does not support autonegotiation",
            id="autoneg_on_multidrop",
        ),
    ],
)
def test_invalid_multidrop_models_raise(invalid_model_func, error_id, message_fragment):
    """
    ============================================================
    TEST NAME: an invalid 10BASE-T1S mixing-segment config is
                rejected at the complete-system level
    RULE / CONSTRAINT: exactly one PLCA coordinator, every slot
                      within the cycle, half duplex only, no
                      autonegotiation on a shared medium
    ============================================================

    The invalid mixing-segment state is assembled into a full FLYNCModel and
    must be rejected with the single pinned FLYNC error at model build time.
    """
    with pytest.raises(ValidationError) as exc_info:
        invalid_model_func()
    assert_single_error(exc_info, error_id, message_fragment)


def _warning_version_dict() -> dict:
    return {"version_schema": "semver", "version": _WARNING_VERSION}


def _warning_embedded_dict() -> dict:
    return {
        "type": "embedded",
        "author": "TestTeam",
        "target_system": "Device1",
        "compatible_flync_version": _warning_version_dict(),
    }


def _mdi(mode="base_t1", speed=1000, duplex="full", role="master", autonegotiation=False) -> dict:
    return {
        "mode": mode,
        "speed": speed,
        "duplex": duplex,
        "role": role,
        "autonegotiation": autonegotiation,
    }


def _wired_ecu(name: str, port_name: str, switch_port_name: str, mdi: dict) -> dict:
    """Raw ECU input with its port and switch port wired together in the internal topology, so the
    system-level reference warning under test is the only finding reported."""
    return {
        "name": name,
        "ethernet_ports": [{"name": port_name, "mdi_config": mdi}],
        "controllers": [],
        "switches": [
            {
                "name": "SW1",
                "switch_config": {
                    "meta": _warning_embedded_dict(),
                    "ports": [{"name": switch_port_name, "silicon_port_no": 0, "default_vlan_id": 1}],
                    "vlans": [],
                },
            }
        ],
        "topology": {
            "connections": [
                {
                    "type": "ecu_port_to_switch_port",
                    "id": "int1",
                    "ecu_port_name": port_name,
                    "switch_port_name": switch_port_name,
                }
            ]
        },
        "ecu_metadata": {"type": "ecu", "author": "TestTeam", "compatible_flync_version": _warning_version_dict()},
    }


def _validate_external(ecu1: dict, ecu2: dict, connections: list) -> tuple:
    """Validate two wired ECUs joined by the given external topology connections, returning (model, findings)."""
    return validate_with_policy(
        FLYNCModel,
        {
            "ecus": [ecu1, ecu2],
            "topology": {"ethernet_topology": {"connections": connections}},
            "metadata": {
                "type": "system",
                "release": _warning_version_dict(),
                "author": "TestTeam",
                "compatible_flync_version": _warning_version_dict(),
            },
        },
        path=None,
    )


@pytest.mark.parametrize(
    "mdi1,mdi2,message_fragment",
    [
        pytest.param(
            dict(mode="base_t1", speed=1000, duplex="full", role="master", autonegotiation=False),
            dict(mode="base_t", speed=1000, duplex="full", role="slave", autonegotiation=False),
            "Incompatible MDI Mode",
            id="mode_mismatch",
        ),
        pytest.param(
            dict(mode="base_t1", speed=1000, duplex="full", role="master", autonegotiation=False),
            dict(mode="base_t1", speed=100, duplex="full", role="slave", autonegotiation=False),
            "Incompatible MDI Speed",
            id="speed_mismatch",
        ),
        pytest.param(
            dict(mode="base_t1s", speed=10, duplex="full", autonegotiation=False),
            dict(mode="base_t1s", speed=10, duplex="half", autonegotiation=False),
            "Incompatible MDI Duplex Mode",
            id="duplex_mismatch",
        ),
        pytest.param(
            dict(mode="base_t1", speed=1000, duplex="full", role="master", autonegotiation=False),
            dict(mode="base_t1", speed=1000, duplex="full", role="master", autonegotiation=False),
            "Incompatible MDI Roles",
            id="role_mismatch",
        ),
        pytest.param(
            dict(mode="base_t1", speed=1000, duplex="full", role="master", autonegotiation=True),
            dict(mode="base_t1", speed=1000, duplex="full", role="slave", autonegotiation=False),
            "Incompatible MDI Autonegotiation",
            id="autoneg_mismatch",
        ),
    ],
)
def test_incompatible_link_ends_raise_warning(mdi1, mdi2, message_fragment):
    """
    ============================================================
    TEST NAME: incompatible link ends rejected by warning
    RULE / CONSTRAINT: (both ends of a link must agree on
                      mode, speed, duplex, role and autonegotiation)
    ============================================================

    ECU1-port MDI <>--link--<> ECU2-port MDI  (mismatched capability)

    The two ends disagree on a Layer 1 capability. The implementation reports
    the incompatibility as a system-level warning (FLYNC-GEN-WARN-REF-164) so
    the model still builds while surfacing the mismatch.
    """
    result = _validate_external(
        _wired_ecu("ECU1", "ecu1_p1", "sp1", mdi1),
        _wired_ecu("ECU2", "ecu2_p1", "sp2", mdi2),
        [{"type": "ecu_port_to_ecu_port", "id": "conn1", "ecu1_port": "ecu1_p1", "ecu2_port": "ecu2_p1"}],
    )
    assert_single_warning(result, "FLYNC-GEN-WARN-REF-164", message_fragment)
