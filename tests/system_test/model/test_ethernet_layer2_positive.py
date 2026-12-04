"""System-level positive tests for the FLYNC Ethernet Layer 2 feature."""

import json

from flync.model.flync_4_ecu.controller import (
    Controller,
    EthernetInterface,
    EthernetInterfaceConfig,
    VirtualControllerInterface,
)
from flync.model.flync_4_ecu.ecu import ECU
from flync.model.flync_4_ecu.ethernet_port import EthernetPort
from flync.model.flync_4_ecu.internal_topology import ECUPortToSwitchPort, InternalTopology
from flync.model.flync_4_ecu.mii import RGMII, RMII
from flync.model.flync_4_ecu.phy import BASET1
from flync.model.flync_4_ecu.switch import Switch, SwitchConfig, SwitchPort
from flync.model.flync_4_ecu.vlan_entry import VLANEntry
from flync.model.flync_4_metadata.metadata import BaseVersion, ECUMetadata, EmbeddedMetadata, SystemMetadata
from flync.model.flync_4_topology.ethernet_topology import EthernetTopology
from flync.model.flync_4_topology.flync_topology import FLYNCTopology
from flync.model.flync_model import FLYNCModel

FLYNC_VERSION = "0.16.0"


def _version() -> BaseVersion:
    return BaseVersion(version=FLYNC_VERSION)


def _embedded() -> EmbeddedMetadata:
    return EmbeddedMetadata(type="embedded", author="TestTeam", target_system="Device1", compatible_flync_version=_version())


def _ecu_metadata() -> ECUMetadata:
    return ECUMetadata(type="ecu", author="TestTeam", compatible_flync_version=_version())


def _system_metadata() -> SystemMetadata:
    return SystemMetadata(type="system", release=_version(), author="TestTeam", compatible_flync_version=_version())


def _topology() -> FLYNCTopology:
    return FLYNCTopology(ethernet_topology=EthernetTopology(connections=[]))


def _default_ecu_port() -> EthernetPort:
    return EthernetPort(name="p0", mdi_config=BASET1(speed=100, role="master", duplex="full", autonegotiation=False))


def _full_model(*, ports=None, controllers=None, switches=None) -> FLYNCModel:
    """Assemble a complete FLYNCModel around the given Layer-2 components."""
    if controllers or switches:
        ports = ports or [_default_ecu_port()]

    ecu = ECU(
        name="ECU1",
        ethernet_ports=ports or [],
        controllers=controllers or [],
        switches=switches or [],
        topology=InternalTopology(),
        ecu_metadata=_ecu_metadata(),
    )
    return FLYNCModel(ecus=[ecu], topology=_topology(), metadata=_system_metadata())


def _ecu_with_controller(iface: EthernetInterface) -> FLYNCModel:
    ctrl = Controller(name="CTRL1", controller_metadata=_embedded(), ethernet_interfaces=[iface])
    return _full_model(controllers=[ctrl])


"""
============================================================
TEST NAME: switch VLAN membership over existing ports
RULE / CONSTRAINT: A Layer-2 VLAN must map to
    existing member ports so that frames reach the intended
    ports (OA L2 §5.3 VLAN testing).
          VLAN ID within 0-4094.
============================================================

       FLYNCModel
         |
        ECU1
         |  switches=[SW1]
      Switch SW1
         |  ports=[SP1, SP2]
         |  vlans=[VLAN(10, ports=[SP1,SP2])]
   SwitchPort SP1, SP2 (silicon 0,1)  <-- referenced by VLAN

Relationships:
- VLANEntry v1 references existing switch ports SP1 and SP2
- Important configuration:
  - vlan id 10 (valid 802.1Q ID), default_priority 0
"""


def test_switch_vlan_membership_valid():
    sw = Switch(
        name="SW1",
        switch_config=SwitchConfig(
            meta=_embedded(),
            ports=[SwitchPort(name="SP1", silicon_port_no=0, default_vlan_id=1), SwitchPort(name="SP2", silicon_port_no=1, default_vlan_id=2)],
            vlans=[VLANEntry(name="v1", id=10, default_priority=0, ports=["SP1", "SP2"])],
        ),
    )
    model = _full_model(switches=[sw])

    switch = model.ecus[0].switches[0]
    assert switch.name == "SW1"
    assert switch.vlans[0].id == 10
    assert set(switch.vlans[0].ports) == {"SP1", "SP2"}
    assert switch.find_switch_port("SP1").silicon_port_no == 0
    assert isinstance(switch, Switch)
    assert isinstance(switch.vlans[0], VLANEntry)


"""
============================================================
TEST NAME: switch port identity uniqueness
RULE / CONSTRAINT: Layer-2 switch ports must be
    uniquely identified by name and by silicon port number.
============================================================

       FLYNCModel
         |
        ECU1
         |  switches=[SW1]
      Switch SW1
         |  ports=[SP1(0), SP2(1), SP3(2)]
   three distinct named, numbered ports

Relationships:
- ports are independent Layer-2 switch ports
- Important configuration:
  - distinct names and distinct silicon_port_no values
"""


def test_switch_unique_port_names_and_silicon():
    sw = Switch(
        name="SW1",
        switch_config=SwitchConfig(
            meta=_embedded(),
            ports=[
                SwitchPort(name="SP1", silicon_port_no=0, default_vlan_id=1),
                SwitchPort(name="SP2", silicon_port_no=1, default_vlan_id=2),
                SwitchPort(name="SP3", silicon_port_no=2, default_vlan_id=3),
            ],
            vlans=[],
        ),
    )
    model = _full_model(switches=[sw])

    switch = model.ecus[0].switches[0]
    assert len(switch.ports) == 3
    assert {p.name for p in switch.ports} == {"SP1", "SP2", "SP3"}
    assert {p.silicon_port_no for p in switch.ports} == {0, 1, 2}
    assert isinstance(switch.ports[0], SwitchPort)


"""
============================================================
TEST NAME: multiple unique VLANs on an Ethernet interface
RULE / CONSTRAINT: VLAN IDs on one Ethernet
    interface must be unique.
          VLAN IDs within 0-4094.
============================================================

       FLYNCModel
         |
        ECU1
         |
     Controller CTRL1
         |
   EthernetInterface eth0
      interface_config.virtual_interfaces:
         - safety_vlan    (vlanid 10)
         - infotainment   (vlanid 20)
         - management     (vlanid 30)

Relationships:
- virtual interfaces (VLANs) are stacked on the physical iface
- Important configuration:
  - unique VLAN IDs 10, 20, 30
"""


def test_ethernet_interface_multiple_unique_vlans():
    iface = EthernetInterface(
        name="eth0",
        interface_config=EthernetInterfaceConfig(
            mac_address="3a:7f:1c:9b:4e:02",
            virtual_interfaces=[
                VirtualControllerInterface(name="safety_vlan", vlanid=10, addresses=[]),
                VirtualControllerInterface(name="infotainment", vlanid=20, addresses=[]),
                VirtualControllerInterface(name="management", vlanid=30, addresses=[]),
            ],
        ),
    )
    model = _ecu_with_controller(iface)

    vifs = model.ecus[0].controllers[0].ethernet_interfaces[0].interface_config.virtual_interfaces
    assert {vif.vlanid for vif in vifs} == {10, 20, 30}
    assert isinstance(vifs[0], VirtualControllerInterface)
    assert isinstance(model.ecus[0].controllers[0].ethernet_interfaces[0], EthernetInterface)


"""
============================================================
TEST NAME: VLAN ID boundary values 0 and 4094 are valid
RULE / CONSTRAINT: usable VLAN IDs are 0-4094
    (IEEE 802.1Q 12-bit VID); 4095 is reserved.
============================================================

       FLYNCModel
         |
        ECU1
         |  switches=[SW1]
      Switch SW1
         |  ports=[SP1]
         |  vlans=[VLAN_MIN(id=0), VLAN_MAX(id=4094)]

Relationships:
- both VLAN entries reference existing switch port SP1
- Important configuration:
  - boundary VLAN IDs 0 and 4094 are accepted
"""


def test_vlan_id_boundary_values_valid():
    sw = Switch(
        name="SW1",
        switch_config=SwitchConfig(
            meta=_embedded(),
            ports=[SwitchPort(name="SP1", silicon_port_no=0, default_vlan_id=1)],
            vlans=[
                VLANEntry(name="v_min", id=0, default_priority=0, ports=["SP1"]),
                VLANEntry(name="v_max", id=4094, default_priority=0, ports=["SP1"]),
            ],
        ),
    )
    model = _full_model(switches=[sw])

    ids = {v.id for v in model.ecus[0].switches[0].vlans}
    assert ids == {0, 4094}
    assert isinstance(sw, Switch)
    assert isinstance(sw.vlans[0], VLANEntry)


"""
============================================================
TEST NAME: Layer-2 port configuration serialization roundtrip
RULE / CONSTRAINT: A valid Layer-2 port
    must survive model serialization and re-validation without
    loss (model roundtrip preserved).
============================================================

       FLYNCModel (before)
         |
        ECU1  ports=[p0] (BASE-T1 1000 + RGMII 1000)
         |
       model_dump / model_validate
         |
       FLYNCModel (after) == dump identical

Relationships:
- complete model is serialized and re-parsed
- Important configuration:
  - PHY speed consistency preserved across roundtrip
"""


def test_ethernet_layer2_model_serialization_roundtrip():
    port = EthernetPort(name="p0", mdi_config=BASET1(speed=1000, role="slave"), mii_config=RGMII(speed=1000, mode="mac"))
    model = _full_model(ports=[port])

    dumped = json.loads(model.model_dump_json(by_alias=True))
    rebuilt = FLYNCModel.model_validate(dumped)

    assert json.dumps(rebuilt.model_dump(by_alias=True), sort_keys=True) == json.dumps(model.model_dump(by_alias=True), sort_keys=True)
    assert isinstance(rebuilt, FLYNCModel)


"""
============================================================
TEST NAME: Layer-2 ECU port with an MII RMII config
RULE / CONSTRAINT: An Ethernet port may declare
    a MAC-side media-independent (MII-family) interface, e.g.
    RMII, alongside a matching PHY.
============================================================

       FLYNCModel
         |
        ECU1
         |  ports=[p0]
      EthernetPort p0
         +-- mdi_config = BASE-T1 speed 100
         +-- mii_config = RMII     speed 100 (match)

Relationships:
- mdi and mii belong to the same EthernetPort
- Important configuration:
  - mii_config typed "rmii" at 100 Mbit/s
"""


def test_ecu_port_mii_rmii_config():
    port = EthernetPort(name="p0", mdi_config=BASET1(speed=100, role="master"), mii_config=RMII(speed=100, mode="phy"))
    model = _full_model(ports=[port])

    p = model.ecus[0].ethernet_ports[0]
    assert p.mii_config is not None
    assert p.mii_config.type == "rmii"
    assert p.mii_config.speed == 100
    assert p.mdi_config.speed == 100
    assert isinstance(p.mii_config, RMII)


"""
============================================================
TEST NAME: switch ports with default (PVID) VLANs
RULE / CONSTRAINT: every switch port may be
    assigned a default VLAN (PVID) used for untagged ingress
    frames.
============================================================

       FLYNCModel
         |
        ECU1
         |  switches=[SW1]
      Switch SW1
         |  ports=[SP1(PVID 1), SP2(PVID 1)]

Relationships:
- each switch port carries its default VLAN for untagged frames
- Important configuration:
  - default_vlan_id 1 on both SP1 and SP2
"""


def test_switch_ports_default_vlan_ids():
    sw = Switch(
        name="SW1",
        switch_config=SwitchConfig(
            meta=_embedded(),
            ports=[
                SwitchPort(name="SP1", silicon_port_no=0, default_vlan_id=1),
                SwitchPort(name="SP2", silicon_port_no=1, default_vlan_id=1),
            ],
            vlans=[],
        ),
    )
    model = _full_model(switches=[sw])

    switch = model.ecus[0].switches[0]
    assert [p.default_vlan_id for p in switch.ports] == [1, 1]
    assert isinstance(switch, Switch)


"""
============================================================
TEST NAME: switch port with an MII RMII config
RULE / CONSTRAINT: a Layer-2 switch port may declare
    an MII-family media-independent interface.
============================================================

       FLYNCModel
         |
        ECU1
         |  switches=[SW1]
      Switch SW1
         |  ports=[SP1(mii RMII 100), SP2]

Relationships:
- SP1 exposes a media-independent RMII interface
- Important configuration:
  - mii_config typed "rmii" at 100 Mbit/s
"""


def test_switch_port_mii_config():
    sw = Switch(
        name="SW1",
        switch_config=SwitchConfig(
            meta=_embedded(),
            ports=[
                SwitchPort(name="SP1", silicon_port_no=0, default_vlan_id=1, mii_config=RMII(speed=100, mode="mac")),
                SwitchPort(name="SP2", silicon_port_no=1, default_vlan_id=1),
            ],
            vlans=[],
        ),
    )
    model = _full_model(switches=[sw])

    switch = model.ecus[0].switches[0]
    assert switch.ports[0].mii_config is not None
    assert switch.ports[0].mii_config.type == "rmii"
    assert switch.ports[0].mii_config.speed == 100
    assert isinstance(switch.ports[0].mii_config, RMII)


"""
============================================================
TEST NAME: internal topology ECU-port <-> switch-port binding
RULE / CONSTRAINT: an ECU port is wired to a switch
    port through the internal topology so a Layer-2 path exists
    between the two, and the switch port is bound back to the
    ECU port.
============================================================

       FLYNCModel
         |
        ECU1 (ports=[p0], switches=[SW1])
         |  topology.connections=[conn1 ecu_port_to_switch_port]
         |                          p0 <-> sp0

Relationships:
- connections[0] is an ECUPortToSwitchPort resolving sp0 to p0
- Important configuration:
  - p0 wired to sp0 through internal topology
"""


def test_internal_topology_ecu_to_switch_port():
    port = EthernetPort(name="p0", mdi_config=BASET1(speed=100, role="master"))
    switch = Switch(
        name="SW1",
        switch_config=SwitchConfig(
            meta=_embedded(),
            ports=[SwitchPort(name="sp0", silicon_port_no=0, default_vlan_id=1)],
            vlans=[],
        ),
    )
    conn = ECUPortToSwitchPort(type="ecu_port_to_switch_port", id="conn1", ecu_port_name="p0", switch_port_name="sp0")
    ecu = ECU(
        name="ECU1",
        ethernet_ports=[port],
        controllers=[],
        switches=[switch],
        topology=InternalTopology(connections=[conn]),
        ecu_metadata=_ecu_metadata(),
    )
    model = FLYNCModel(ecus=[ecu], topology=_topology(), metadata=_system_metadata())

    switch = model.ecus[0].switches[0]
    bound = switch.ports[0].connected_component
    assert bound is not None
    assert bound.name == "p0"
    conns = model.ecus[0].topology.connections
    assert len(conns) == 1
    assert conns[0].root.type == "ecu_port_to_switch_port"
