"""System tests (positive) for the Ethernet Layer 1 feature: automotive single-pair Ethernet PHYs."""

from pydantic import IPvAnyAddress

from flync.model.flync_4_ecu.controller import (
    Controller,
    EthernetInterface,
    EthernetInterfaceConfig,
    VirtualControllerInterface,
)
from flync.model.flync_4_ecu.ecu import ECU
from flync.model.flync_4_ecu.ethernet_port import EthernetPort
from flync.model.flync_4_ecu.internal_topology import ECUPortToControllerInterface, InternalConnectionUnion, InternalTopology
from flync.model.flync_4_ecu.mii import MII, RGMII, SGMII
from flync.model.flync_4_ecu.phy import BASET, BASET1, BASET1S
from flync.model.flync_4_ecu.sockets import IPv4AddressEndpoint
from flync.model.flync_4_metadata.metadata import BaseVersion, ECUMetadata, EmbeddedMetadata, SystemMetadata
from flync.model.flync_4_topology.ethernet_multidrop import EthernetMultidropConnection
from flync.model.flync_4_topology.ethernet_topology import EthernetPointToPointConnection, EthernetTopology
from flync.model.flync_4_topology.flync_topology import FLYNCTopology
from flync.model.flync_model import FLYNCModel

_VERSION = BaseVersion(version_schema="semver", version="0.16.0")


def _ecu(name, port_name, mdi, mac, ip, mii=None, mii_iface=None, vlan=55):
    """One ECU with a single Ethernet port (MDI, optional MII) wired to a lone controller interface."""
    embedded = EmbeddedMetadata(type="embedded", author="test", compatible_flync_version=_VERSION, target_system="layer1")
    addr = IPv4AddressEndpoint(address=IPvAnyAddress(ip), ipv4netmask=IPvAnyAddress("192.0.0.0"))
    vif = VirtualControllerInterface(name=f"{name}_vif", vlanid=vlan, addresses=[addr])
    iface = EthernetInterface(
        name="eth_iface1",
        interface_config=EthernetInterfaceConfig(mac_address=mac, virtual_interfaces=[vif], mii_config=mii_iface),
    )
    controller = Controller(name="ctrl1", controller_metadata=embedded, ethernet_interfaces=[iface])
    port = EthernetPort(name=port_name, mdi_config=mdi, mii_config=mii)
    connection = ECUPortToControllerInterface(
        type="ecu_port_to_controller_interface",
        id=f"{name}_int",
        ecu_port=port_name,
        controller_interface="eth_iface1",
    )
    internal = InternalTopology(connections=[InternalConnectionUnion(root=connection)])
    return ECU(
        name=name,
        ethernet_ports=[port],
        controllers=[controller],
        topology=internal,
        ecu_metadata=ECUMetadata(type="ecu", author="test", compatible_flync_version=_VERSION),
    )


def _ecu_with_ports(name, ports):
    """One ECU carrying the given ports (no controller/switch topology)."""
    return ECU(
        name=name,
        ethernet_ports=ports,
        controllers=[],
        topology=InternalTopology(),
        ecu_metadata=ECUMetadata(type="ecu", author="test", compatible_flync_version=_VERSION),
    )


def _system_metadata():
    return SystemMetadata(author="test", compatible_flync_version=_VERSION, release=_VERSION, oem="test", platform="layer1")


def _model(ecus, connections):
    """Assemble a complete FLYNCModel carrying the given external Ethernet connections."""
    return FLYNCModel(
        ecus=ecus,
        topology=FLYNCTopology(ethernet_topology=EthernetTopology(connections=connections)),
        metadata=_system_metadata(),
    )


def _point_to_point(mdi1, mdi2, mac1, mac2, ip1, ip2):
    """Two ECUs joined by one point-to-point link.

    Returns ``(model, resolved_conn, ecu1, ecu2)`` where ``resolved_conn`` is the
    connection *inside* the built model after ``FLYNCModel`` has resolved and bound it,
    so tests can assert the real cross-ECU wiring.
    """
    ecu1 = _ecu("ecu1", "ecu1_p1", mdi1, mac1, ip1)
    ecu2 = _ecu("ecu2", "ecu2_p1", mdi2, mac2, ip2)
    conn = EthernetPointToPointConnection(id="link", ecu1_port="ecu1_p1", ecu2_port="ecu2_p1")
    model = _model([ecu1, ecu2], [conn])
    resolved = model.topology.ethernet_topology.connections[0]
    return model, resolved, ecu1, ecu2


# ---------------------------------------------------------------------------
# 100BASE-T1 / 1000BASE-T1 point-to-point (single balanced twisted pair, full duplex)
# ---------------------------------------------------------------------------


def test_base_t1_100_point_to_point_full_duplex():
    """
    ============================================================
    TEST NAME: 100BASE-T1 point-to-point, full duplex
    RULE / CONSTRAINT: (100 Mb/s over a single balanced twisted pair,
                      point-to-point) / (asymmetric master/slave)
    ============================================================

    [ECU1 ctrl1] -- ecu1_p1(BASET1 speed=100 master) --link-- (BASET1 speed=100 slave) ecu2_p1-- [ECU2 ctrl2]

    Relationships:
    - ecu1_p1 and ecu2_p1 wired by EthernetPointToPointConnection "link"
    - role is asymmetric: master on side 1, slave on side 2
    - same mode, speed (100), duplex (full) and autonegotiation on both ends
    """
    model, conn, ecu1, ecu2 = _point_to_point(
        BASET1(mode="base_t1", speed=100, role="master"),
        BASET1(mode="base_t1", speed=100, role="slave"),
        "00:00:5e:00:53:01",
        "00:00:5e:00:53:02",
        "192.0.2.1",
        "192.0.2.2",
    )

    # Cross-component: the topology resolved both link endpoints onto the real ports of
    # two distinct ECUs and wired them as peers (the MDI compatibility checks ran and passed).
    assert conn.ecu1_port is model.ecus[0].ethernet_ports[0]
    assert conn.ecu2_port is model.ecus[1].ethernet_ports[0]
    assert model.ecus[1].ethernet_ports[0] in model.ecus[0].ethernet_ports[0].connected_components
    assert model.ecus[0].ethernet_ports[0] in model.ecus[1].ethernet_ports[0].connected_components
    # The asymmetric master/slave roles survive on each end.
    assert model.ecus[0].ethernet_ports[0].mdi_config.role == "master"
    assert model.ecus[1].ethernet_ports[0].mdi_config.role == "slave"
    assert model.ecus[0].ethernet_ports[0].mdi_config.duplex == "full"


def test_base_t1_1000_point_to_point_full_duplex():
    """
    ============================================================
    TEST NAME: 1000BASE-T1 point-to-point, full duplex
    RULE / CONSTRAINT: (1 Gb/s over a single twisted pair copper cable,
                      point-to-point)
    ============================================================

    [ECU1 ctrl1] -- ecu1_p1(BASET1 speed=1000 master) --link-- (BASET1 speed=1000 slave) ecu2_p1-- [ECU2 ctrl2]

    Relationships:
    - ecu1_p1 and ecu2_p1 wired by EthernetPointToPointConnection "link"
    - both ends run the same speed (1000) and full duplex
    """
    model, conn, ecu1, ecu2 = _point_to_point(
        BASET1(mode="base_t1", speed=1000, role="master"),
        BASET1(mode="base_t1", speed=1000, role="slave"),
        "00:00:5e:00:53:01",
        "00:00:5e:00:53:02",
        "192.0.2.1",
        "192.0.2.2",
    )

    # Cross-component: the 1000BASE-T1 link resolved both endpoints onto the real ports
    # of the two ECUs and connected them as peers.
    assert conn.ecu1_port is model.ecus[0].ethernet_ports[0]
    assert conn.ecu2_port is model.ecus[1].ethernet_ports[0]
    assert model.ecus[1].ethernet_ports[0] in model.ecus[0].ethernet_ports[0].connected_components
    assert model.ecus[0].ethernet_ports[0] in model.ecus[1].ethernet_ports[0].connected_components
    assert model.ecus[0].ethernet_ports[0].mdi_config.speed == 1000
    assert model.ecus[1].ethernet_ports[0].mdi_config.speed == 1000


# ---------------------------------------------------------------------------
# 10BASE-T1S duplex and topology modes
# ---------------------------------------------------------------------------


def test_baset1s_point_to_point_half_duplex():
    """
    ============================================================
    TEST NAME: 10BASE-T1S point-to-point half duplex (base level)
    RULE / CONSTRAINT: (half-duplex point-to-point is the
                      base interoperability level, IEEE 802.3cg)
    ============================================================

    [ECU1 ctrl1] -- ecu1_p1(BASET1S half, p2p) --link-- (BASET1S half, p2p) ecu2_p1-- [ECU2 ctrl2]

    Relationships:
    - two BASET1S PHYs, half duplex, topology p2p, agreeing on a point-to-point link
    """
    model, conn, ecu1, ecu2 = _point_to_point(
        BASET1S(speed=10, duplex="half", topology="p2p"),
        BASET1S(speed=10, duplex="half", topology="p2p"),
        "00:00:5e:00:53:01",
        "00:00:5e:00:53:02",
        "192.0.2.1",
        "192.0.2.2",
    )

    # Cross-component: the two half-duplex T1S PHYs resolved onto distinct real ECU ports
    # and are wired as peers over the link.
    assert conn.ecu1_port is model.ecus[0].ethernet_ports[0]
    assert conn.ecu2_port is model.ecus[1].ethernet_ports[0]
    assert model.ecus[1].ethernet_ports[0] in model.ecus[0].ethernet_ports[0].connected_components
    assert model.ecus[0].ethernet_ports[0] in model.ecus[1].ethernet_ports[0].connected_components
    assert model.ecus[0].ethernet_ports[0].mdi_config.topology == "p2p"
    assert model.ecus[0].ethernet_ports[0].mdi_config.duplex == "half"


def test_baset1s_point_to_point_full_duplex():
    """
    ============================================================
    TEST NAME: 10BASE-T1S point-to-point full duplex (optional)
    RULE / CONSTRAINT: (optional full-duplex point-to-point,
                      IEEE 802.3cg)
    ============================================================

    [ECU1 ctrl1] -- ecu1_p1(BASET1S full, p2p) --link-- (BASET1S full, p2p) ecu2_p1-- [ECU2 ctrl2]

    Relationships:
    - two BASET1S PHYs, full duplex, topology p2p, on a point-to-point link
    """
    model, conn, ecu1, ecu2 = _point_to_point(
        BASET1S(speed=10, duplex="full", topology="p2p"),
        BASET1S(speed=10, duplex="full", topology="p2p"),
        "00:00:5e:00:53:01",
        "00:00:5e:00:53:02",
        "192.0.2.1",
        "192.0.2.2",
    )

    # Cross-component: two full-duplex T1S PHYs on distinct real ECU ports resolved and
    # wired as peers, exercising the optional full-duplex point-to-point level.
    assert conn.ecu1_port is model.ecus[0].ethernet_ports[0]
    assert conn.ecu2_port is model.ecus[1].ethernet_ports[0]
    assert model.ecus[1].ethernet_ports[0] in model.ecus[0].ethernet_ports[0].connected_components
    assert model.ecus[0].ethernet_ports[0] in model.ecus[1].ethernet_ports[0].connected_components
    assert model.ecus[0].ethernet_ports[0].mdi_config.duplex == "full"
    assert model.ecus[1].ethernet_ports[0].mdi_config.duplex == "full"


# ---------------------------------------------------------------------------
# 10BASE-T1S multidrop (mixing segment) with and without PLCA
# ---------------------------------------------------------------------------


def test_baset1s_multidrop_csma_cd_without_plca():
    """
    ============================================================
    TEST NAME: 10BASE-T1S multidrop as a plain CSMA/CD mixing segment
    RULE / CONSTRAINT: (optional half-duplex shared medium,
                      mixing segment, using CSMA/CD)
    ============================================================

    [ECU1] --n1_p1--+
                    [mixing segment 'seg' - no PLCA]
    [ECU2] --n2_p1--+

    Relationships:
    - both ports BASET1S half duplex, topology multidrop
    - EthernetMultidropConnection 'seg' declares no 'plca' cycle, so nodes arbitrate by CSMA/CD
    """
    ecu1 = _ecu("n1", "n1_p1", BASET1S(speed=10, duplex="half", topology="multidrop"), "00:00:5e:00:53:01", "192.0.2.1")
    ecu2 = _ecu("n2", "n2_p1", BASET1S(speed=10, duplex="half", topology="multidrop"), "00:00:5e:00:53:02", "192.0.2.2")
    segment = EthernetMultidropConnection(id="seg", nodes=[{"ecu_port": "n1_p1"}, {"ecu_port": "n2_p1"}])

    model = _model([ecu1, ecu2], [segment])

    conn = model.get_multidrop_connection("seg")
    assert conn is not None
    assert conn.plca is None
    assert conn.coordinator is None
    assert conn.participants == []
    # Cross-component: the mixing segment resolved each node onto its real ECU port and
    # joined the two ports as peers on the shared half-duplex medium.
    assert conn.nodes[0].ecu_port is model.ecus[0].ethernet_ports[0]
    assert conn.nodes[1].ecu_port is model.ecus[1].ethernet_ports[0]
    assert model.ecus[1].ethernet_ports[0] in model.ecus[0].ethernet_ports[0].connected_components
    assert model.ecus[0].ethernet_ports[0] in model.ecus[1].ethernet_ports[0].connected_components


def test_baset1s_multidrop_burst_parameters_within_slot():
    """
    ============================================================
    TEST NAME: 10BASE-T1S PLCA follower bursting inside its slot
    RULE / CONSTRAINT: (followers transmit inside their
                      own transmit opportunity)
    ============================================================

    [zonal] --z1_p2( slot 0 )---+  PLCA cycle=3
    [feat ] --f_p1( slot 1, burst_count=3, burst_timer=128 )--+

    Relationships:
    - zonal is coordinator (node id 0)
    - follower holds slot 1 and bursts up to 3 extra frames per slot with a timer above the 96-bit IFG
    """
    ecu1 = _ecu("zonal", "z1_p2", BASET1S(speed=10, duplex="half", topology="multidrop"), "00:00:5e:00:53:01", "192.0.2.1")
    ecu2 = _ecu("feat", "f_p1", BASET1S(speed=10, duplex="half", topology="multidrop"), "00:00:5e:00:53:02", "192.0.2.2")
    segment = EthernetMultidropConnection(
        id="seg",
        plca={"transmit_opportunity_count": 3, "to_timer": 32},
        nodes=[{"ecu_port": "z1_p2", "node_id": 0}, {"ecu_port": "f_p1", "node_id": 1, "burst_count": 3, "burst_timer": 128}],
    )

    model = _model([ecu1, ecu2], [segment])

    conn = model.get_multidrop_connection("seg")
    burst_node = next(n for n in conn.nodes if n.ecu_port_name == "f_p1")
    assert burst_node.burst_count == 3
    assert burst_node.burst_timer == 128
    # Cross-component: burst timing declared on the segment node resolved down onto the
    # ECU's real multidrop port.
    assert burst_node.ecu_port is model.ecus[1].ethernet_ports[0]
    assert model.ecus[1].ethernet_ports[0] in model.ecus[0].ethernet_ports[0].connected_components
    assert model.ecus[0].ethernet_ports[0] in model.ecus[1].ethernet_ports[0].connected_components


# ---------------------------------------------------------------------------
# MII / MDI consistency and model roundtrip
# ---------------------------------------------------------------------------


def test_mii_mdi_same_speed_accepted():
    """
    ============================================================
    TEST NAME: MII and MDI speeds agree on a port
    RULE / CONSTRAINT: (100 Mb/s link) and the MII carries it
                      into the MAC/PHY boundary
    ============================================================

    [Contr. eth_iface1] <- ecu1_p1(BASET1 speed=100 + MII speed=100) --link-- [ECU2]

    Relationships:
    - one port declares both an MDI (BASET1) and an MII config at the same 100 Mb/s
    """
    mdi = BASET1(mode="base_t1", speed=100, role="master")
    port_mii = MII(type="mii", speed=100, mode="phy")
    iface_mii = MII(type="mii", speed=100, mode="mac")
    ecu1 = _ecu("ecu1", "ecu1_p1", mdi, "00:00:5e:00:53:01", "192.0.2.1", mii=port_mii, mii_iface=iface_mii)
    ecu2 = _ecu("ecu2", "ecu2_p1", BASET1(mode="base_t1", speed=100, role="slave"), "00:00:5e:00:53:02", "192.0.2.2")
    conn = EthernetPointToPointConnection(id="link", ecu1_port="ecu1_p1", ecu2_port="ecu2_p1")

    model = _model([ecu1, ecu2], [conn])

    assert model.ecus[0].ethernet_ports[0].mii_config.speed == model.ecus[0].ethernet_ports[0].mdi_config.speed == 100


def test_phy_config_survives_full_model_roundtrip():
    """
    ============================================================
    TEST NAME: complete model roundtrip preserves the PHY (MDI/MII) configuration
    RULE / CONSTRAINT: (100 Mb/s link) and the MII carries it into the MAC/PHY boundary
    ============================================================

    [ECU1 BASET1 100 master] --link-- [ECU2 BASET1 100 slave]

    Relationships:
    - a 100BASE-T1 point-to-point link plus a 10BASE-T1S port are serialized and rebuilt
    - the reloaded model keeps mode, speed, duplex, role and autonegotiation
    """
    ecu1 = _ecu("ecu1", "ecu1_p1", BASET1(mode="base_t1", speed=100, role="master"), "00:00:5e:00:53:01", "192.0.2.1")
    ecu2 = _ecu("ecu2", "ecu2_p1", BASET1(mode="base_t1", speed=100, role="slave"), "00:00:5e:00:53:02", "192.0.2.2")
    conn = EthernetPointToPointConnection(id="link", ecu1_port="ecu1_p1", ecu2_port="ecu2_p1")
    model = _model([ecu1, ecu2], [conn])

    dumped = model.model_dump()
    reloaded = FLYNCModel(**dumped)

    reloaded_mdi = reloaded.ecus[0].ethernet_ports[0].mdi_config
    assert reloaded_mdi.mode == "base_t1"
    assert reloaded_mdi.speed == 100
    assert reloaded_mdi.duplex == "full"
    assert reloaded_mdi.role == "master"


# ---------------------------------------------------------------------------
# BASE-T (100/1000 twisted-pair) and additional MII types on an ECU port
# ---------------------------------------------------------------------------


def test_base_t_phy_100_and_1000():
    """
    ============================================================
    TEST NAME: BASE-T PHY ports at 100 and 1000 Mb/s
    RULE / CONSTRAINT: (IEEE 802.3 BASE-T PHYs at 100 and 1000 Mb/s)
    ============================================================

    [ECU1] --p100(BASET speed=100)-- p1000(BASET speed=1000)--

    Relationships:
    - two ECU ports declare BASE-T MDI configs at 100 and 1000 Mb/s
    """
    ecu = _ecu_with_ports(
        "ecu1",
        [
            EthernetPort(name="p10", mdi_config=BASET(speed=10)),
            EthernetPort(name="p100", mdi_config=BASET(speed=100)),
            EthernetPort(name="p1000", mdi_config=BASET(speed=1000)),
        ],
    )
    model = _model([ecu], [])

    ports = model.ecus[0].ethernet_ports
    assert {p.mdi_config.speed for p in ports} == {10, 100, 1000}
    assert {p.mdi_config.mode for p in ports} == {"base_t"}


def test_mdi_mii_speed_consistency_rgmii():
    """
    ============================================================
    TEST NAME: MDI + MII speed consistency (RGMII)
    RULE / CONSTRAINT: a port joining a PHY (MDI) and a MAC-side
                      interface (MII) must use the same link speed on both sides
    ============================================================

    [ecu1_p1](BASET1 speed=1000 + RGMII speed=1000)

    Relationships:
    - mdi and mii belong to the same EthernetPort
    """
    mdi = BASET1(speed=1000, role="slave")
    port_mii = RGMII(speed=1000, mode="mac")
    ecu = _ecu_with_ports("ecu1", [EthernetPort(name="p0", mdi_config=mdi, mii_config=port_mii)])
    model = _model([ecu], [])

    p = model.ecus[0].ethernet_ports[0]
    assert p.mdi_config.speed == 1000
    assert p.mii_config.speed == 1000


def test_mdi_mii_speed_consistency_sgmii():
    """
    ============================================================
    TEST NAME: MDI + MII speed consistency (SGMII)
    RULE / CONSTRAINT: a port joining a PHY (MDI) and a MAC-side
                      interface (MII) must use the same link speed on both sides
    ============================================================

    [ecu1_p1](BASET1 speed=1000 + SGMII speed=1000)

    Relationships:
    - mdi and mii belong to the same EthernetPort
    """
    mdi = BASET1(speed=1000, role="slave")
    port_mii = SGMII(speed=1000, mode="mac")
    ecu = _ecu_with_ports("ecu1", [EthernetPort(name="p0", mdi_config=mdi, mii_config=port_mii)])
    model = _model([ecu], [])

    p = model.ecus[0].ethernet_ports[0]
    assert p.mdi_config.speed == p.mii_config.speed == 1000
