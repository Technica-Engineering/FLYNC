import pytest
from pydantic import ValidationError

from flync.core.utils.exceptions_handling import validate_with_policy
from flync.model.flync_4_ecu import (
    BASET1,
    ECU,
    MII,
    Controller,
    EthernetInterface,
    EthernetInterfaceConfig,
    EthernetPort,
    Switch,
    SwitchPort,
)
from flync.model.flync_4_ecu.internal_topology import (
    ECUPortToSwitchPort,
    InternalTopology,
    SwitchPortToControllerInterface,
    SwitchPortToHostControllerInterface,
    SwitchPortToSwitchPort,
)
from flync.model.flync_4_metadata import BaseVersion, EmbeddedMetadata
from tests.error_assertions import assert_single_error, assert_warnings


def _embedded_metadata():
    return EmbeddedMetadata(
        type="embedded",
        author="t",
        compatible_flync_version=BaseVersion(version_schema="semver", version="0.16.0"),
        target_system="t",
    )


def _ecu_metadata():
    return {"author": "t", "compatible_flync_version": {"version_schema": "semver", "version": "0.16.0"}}


def _switch(name: str, ports, host_controller=None):
    from flync.model.flync_4_ecu.switch import SwitchConfig

    return Switch(
        name=name,
        switch_config=SwitchConfig(ports=ports, vlans=[], meta=_embedded_metadata()),
        host_controller=host_controller,
    )


def _host_controller(iface_name: str, virtual_interfaces, mac_address: str = "10:10:10:22:22:22"):
    return Controller(
        name="switch_host_controller",
        controller_metadata=_embedded_metadata(),
        ethernet_interfaces=[
            EthernetInterface(
                name=iface_name,
                interface_config=EthernetInterfaceConfig(
                    mac_address=mac_address,
                    virtual_interfaces=virtual_interfaces,
                ),
            )
        ],
    )


def _controller(name: str, iface_name: str, iface: EthernetInterfaceConfig):
    return Controller(
        name=name,
        controller_metadata=_embedded_metadata(),
        ethernet_interfaces=[EthernetInterface(name=iface_name, interface_config=iface)],
    )


def _dummy_port():
    return EthernetPort(name="_dummy", mdi_config=BASET1(speed=100, role="slave"))


def _ecu(switches=None, controllers=None, ports=None, connections=None):
    """Construct a minimal ECU for resolution tests."""
    return ECU.model_validate(
        {
            "name": "test_ecu",
            "ethernet_ports": ports or [_dummy_port()],
            "switches": switches or [],
            "controllers": controllers or [],
            "topology": {"connections": connections or []},
            "ecu_metadata": _ecu_metadata(),
        }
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
    assert isinstance(st.connections[0].root, ECUPortToSwitchPort)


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


# Unresolved references and illegal wiring in an ECU's internal topology.
#
# Each case names the components the ECU declares and one connection that fails to resolve against them.


def _with_switch_port_a(virtual_controller_interface):
    """An ECU whose only switch declares port 'a'."""
    return {"switches": [_switch("sw", [SwitchPort(name="a", silicon_port_no=1, default_vlan_id=0, mii_config=MII(mode="mac"))])]}


def _with_switch_port_b(virtual_controller_interface):
    """An ECU whose only switch declares port 'b'."""
    return {"switches": [_switch("sw", [SwitchPort(name="b", silicon_port_no=1, default_vlan_id=0)])]}


def _with_ecu_port_a(virtual_controller_interface):
    """An ECU declaring the single ECU port 'a'."""
    return {"ports": [EthernetPort(name="a", mdi_config=BASET1(speed=100, role="slave"))]}


def _with_controller_interface_b(virtual_controller_interface):
    """An ECU whose only controller declares the Ethernet interface 'b'."""
    controller = _controller(
        "ctrl",
        "b",
        EthernetInterfaceConfig(
            mac_address="10:10:10:22:22:22",
            virtual_interfaces=[virtual_controller_interface],
            mii_config=MII(mode="phy"),
        ),
    )
    return {"controllers": [controller]}


@pytest.mark.parametrize(
    "components, connection, error_id, message",
    [
        pytest.param(
            _with_switch_port_b,
            {"type": "ecu_port_to_switch_port", "id": "1", "ecu_port": "c", "switch_port": "b"},
            "FLYNC-ECU-MAJ-REF-072",
            "ECU port 'c' referenced in connection '1' was not found",
            id="ecu_port_not_defined",
        ),
        pytest.param(
            _with_ecu_port_a,
            {"type": "ecu_port_to_switch_port", "id": "1", "ecu_port": "a", "switch_port": "d"},
            "FLYNC-ECU-MAJ-REF-075",
            "Switch port 'd' referenced in connection '1' was not found",
            id="switch_port_not_defined",
        ),
        pytest.param(
            _with_controller_interface_b,
            {"type": "switch_port_to_controller_interface", "id": "1", "switch_port": "a", "controller_interface": "b"},
            "FLYNC-ECU-MAJ-REF-075",
            "Switch port 'a' referenced in connection '1' was not found",
            id="switch_port_to_controller_interface_missing_switch_port",
        ),
        pytest.param(
            _with_switch_port_a,
            {"type": "switch_port_to_controller_interface", "id": "1", "switch_port": "a", "controller_interface": "e"},
            "FLYNC-ECU-MAJ-REF-078",
            "Controller interface 'e' referenced in connection '1' was not found",
            id="switch_port_to_controller_interface_missing_controller_interface",
        ),
        pytest.param(
            _with_switch_port_a,
            {"type": "switch_to_switch_same_ecu", "id": "1", "switch_port": "a", "switch2_port": "f"},
            "FLYNC-ECU-MAJ-REF-075",
            "Switch port 'f' referenced in connection '1' was not found",
            id="switch_to_switch_missing_port_2",
        ),
        pytest.param(
            _with_switch_port_a,
            {"type": "switch_to_switch_same_ecu", "id": "1", "switch_port": "a", "switch2_port": "a"},
            "FLYNC-ECU-MAJ-COMP-209",
            "is connected to itself",
            id="switch_port_connected_to_itself",
        ),
    ],
)
def test_negative_internal_topology_connection(components, connection, error_id, message, virtual_controller_interface):
    ecu_kwargs = components(virtual_controller_interface)

    with pytest.raises(ValidationError) as exc_info:
        _ecu(connections=[connection], **ecu_kwargs)

    assert_single_error(exc_info, error_id, message)


def test_switch_port_reused_across_two_connections(virtual_controller_interface):
    switch_port = SwitchPort(name="a", silicon_port_no=1, default_vlan_id=0, mii_config=MII(mode="mac"))
    switch = _switch("sw", [switch_port])
    ecu_port = EthernetPort(name="e", mii_config=MII(mode="phy"))
    ctrl = _controller(
        "ctrl",
        "b",
        EthernetInterfaceConfig(
            mac_address="10:10:10:22:22:22",
            virtual_interfaces=[virtual_controller_interface],
            mii_config=MII(mode="phy"),
        ),
    )
    with pytest.raises(ValidationError) as exc_info:
        _ecu(
            switches=[switch],
            controllers=[ctrl],
            ports=[ecu_port],
            connections=[
                {"type": "ecu_port_to_switch_port", "id": "1", "ecu_port": "e", "switch_port": "a"},
                {"type": "switch_port_to_controller_interface", "id": "2", "switch_port": "a", "controller_interface": "b"},
            ],
        )

    assert_single_error(exc_info, "FLYNC-ECU-MAJ-COMP-210", "is connected to more than one component")


def test_switch_ports_each_used_once_is_valid(virtual_controller_interface):
    switch_port_a = SwitchPort(name="a", silicon_port_no=1, default_vlan_id=0, mii_config=MII(mode="mac"))
    switch_port_c = SwitchPort(name="c", silicon_port_no=2, default_vlan_id=0, mii_config=MII(mode="mac"))
    switch = _switch("sw", [switch_port_a, switch_port_c])
    ecu_port = EthernetPort(name="e", mii_config=MII(mode="phy"))
    ctrl = _controller(
        "ctrl",
        "b",
        EthernetInterfaceConfig(
            mac_address="10:10:10:22:22:22",
            virtual_interfaces=[virtual_controller_interface],
            mii_config=MII(mode="phy"),
        ),
    )
    ecu = _ecu(
        switches=[switch],
        controllers=[ctrl],
        ports=[ecu_port],
        connections=[
            {"type": "ecu_port_to_switch_port", "id": "1", "ecu_port": "e", "switch_port": "a"},
            {"type": "switch_port_to_controller_interface", "id": "2", "switch_port": "c", "controller_interface": "b"},
        ],
    )
    assert len(ecu.topology.connections) == 2
    assert isinstance(ecu, ECU)


def test_same_switch_port_name_in_different_switches_is_valid():
    """Two switches in one ECU may each define a port with the same name; using each in its own
    connection is valid because the dedup compares port objects by identity, not by name."""
    switch_a = _switch("switch_a", [SwitchPort(name="a", silicon_port_no=1, default_vlan_id=0, mii_config=MII(mode="mac"))])
    switch_b = _switch("switch_b", [SwitchPort(name="a", silicon_port_no=1, default_vlan_id=0, mii_config=MII(mode="mac"))])
    ecu_port_1 = EthernetPort(name="e1", mii_config=MII(mode="phy"))
    ecu_port_2 = EthernetPort(name="e2", mii_config=MII(mode="phy"))
    ecu = _ecu(
        switches=[switch_a, switch_b],
        ports=[ecu_port_1, ecu_port_2],
        connections=[
            {"type": "ecu_port_to_switch_port", "id": "1", "ecu_port": "e1", "switch_port": "a", "switch": "switch_a"},
            {"type": "ecu_port_to_switch_port", "id": "2", "ecu_port": "e2", "switch_port": "a", "switch": "switch_b"},
        ],
    )

    assert len(ecu.topology.connections) == 2
    assert isinstance(ecu, ECU)


# ---------------------------------------------------------------------------
# switch_port_to_host_controller_interface tests
# ---------------------------------------------------------------------------


def test_internal_topology_chooses_switch_port_to_host_controller_interface_if_type_expected():
    kwargs = {
        "connections": [
            {
                "type": "switch_port_to_host_controller_interface",
                "id": "1",
                "switch_port": "a",
                "host_controller_interface": "b",
            }
        ]
    }
    st = InternalTopology.model_validate(kwargs)
    assert isinstance(st.connections[0].root, SwitchPortToHostControllerInterface)


def test_switch_port_to_host_controller_interface_binds_both_sides(virtual_controller_interface):
    cpu_port = SwitchPort(name="cpu", silicon_port_no=9, default_vlan_id=0)
    host_controller = _host_controller("host_iface1", [virtual_controller_interface])
    switch = _switch("sw", [cpu_port], host_controller=host_controller)

    ecu = _ecu(
        switches=[switch],
        connections=[
            {
                "type": "switch_port_to_host_controller_interface",
                "id": "1",
                "switch_port": "cpu",
                "host_controller_interface": "host_iface1",
            }
        ],
    )

    conn = ecu.topology.connections[0].root
    assert conn.switch_port is cpu_port
    assert conn.iface is host_controller.ethernet_interfaces[0]
    assert cpu_port._connected_component is conn.iface
    assert cpu_port in conn.iface._connected_component


def test_switch_port_to_host_controller_interface_switch_has_no_host_controller():
    cpu_port = SwitchPort(name="cpu", silicon_port_no=9, default_vlan_id=0)
    switch = _switch("sw", [cpu_port])

    with pytest.raises(ValidationError) as exc_info:
        _ecu(
            switches=[switch],
            connections=[
                {
                    "type": "switch_port_to_host_controller_interface",
                    "id": "1",
                    "switch_port": "cpu",
                    "host_controller_interface": "host_iface1",
                }
            ],
        )

    assert_single_error(exc_info, "FLYNC-ECU-MAJ-REF-239", "switch 'sw' has no host controller")


def test_switch_port_to_host_controller_interface_interface_not_found(virtual_controller_interface):
    cpu_port = SwitchPort(name="cpu", silicon_port_no=9, default_vlan_id=0)
    host_controller = _host_controller("host_iface1", [virtual_controller_interface])
    switch = _switch("sw", [cpu_port], host_controller=host_controller)

    with pytest.raises(ValidationError) as exc_info:
        _ecu(
            switches=[switch],
            connections=[
                {
                    "type": "switch_port_to_host_controller_interface",
                    "id": "1",
                    "switch_port": "cpu",
                    "host_controller_interface": "no_such_iface",
                }
            ],
        )

    assert_single_error(exc_info, "FLYNC-ECU-MAJ-REF-240", "was not found on the host controller of switch 'sw'")


def test_switch_port_to_host_controller_interface_cannot_reference_another_switchs_host_controller(virtual_controller_interface):
    """A CPU port can only be wired to its own switch's host controller. Both switches have a host controller here,
    so resolution is proven to be scoped to the port's own switch — not merely rejecting a missing host controller."""
    cpu_port_a = SwitchPort(name="cpu", silicon_port_no=9, default_vlan_id=0)
    host_controller_a = _host_controller("host_iface_a", [virtual_controller_interface])
    switch_a = _switch("switch_a", [cpu_port_a], host_controller=host_controller_a)

    cpu_port_b = SwitchPort(name="cpu2", silicon_port_no=9, default_vlan_id=0)
    host_controller_b = _host_controller("host_iface_b", [virtual_controller_interface])
    switch_b = _switch("switch_b", [cpu_port_b], host_controller=host_controller_b)

    with pytest.raises(ValidationError) as exc_info:
        _ecu(
            switches=[switch_a, switch_b],
            connections=[
                {
                    "type": "switch_port_to_host_controller_interface",
                    "id": "1",
                    "switch_port": "cpu",
                    "switch": "switch_a",
                    "host_controller_interface": "host_iface_b",
                }
            ],
        )

    assert_single_error(exc_info, "FLYNC-ECU-MAJ-REF-240", "was not found on the host controller of switch 'switch_a'")


def test_switch_port_to_host_controller_interface_no_mii_compatibility_check(virtual_controller_interface):
    """The link is on-die: mismatched (or absent) mii_config on either side must not raise, unlike
    switch_port_to_controller_interface which enforces MII compatibility."""
    cpu_port = SwitchPort(name="cpu", silicon_port_no=9, default_vlan_id=0, mii_config=MII(mode="mac"))
    host_controller = _host_controller("host_iface1", [virtual_controller_interface])
    switch = _switch("sw", [cpu_port], host_controller=host_controller)

    ecu = _ecu(
        switches=[switch],
        connections=[
            {
                "type": "switch_port_to_host_controller_interface",
                "id": "1",
                "switch_port": "cpu",
                "host_controller_interface": "host_iface1",
            }
        ],
    )

    assert len(ecu.topology.connections) == 1
    assert isinstance(ecu, ECU)


def test_unconnected_host_controller_interface_warns(virtual_controller_interface):
    """A switch with a host controller but no switch_port_to_host_controller_interface connection in the
    topology should warn, mirroring the existing unconnected switch-port/controller-interface warnings."""
    cpu_port = SwitchPort(name="cpu", silicon_port_no=9, default_vlan_id=0)
    host_controller = _host_controller("host_iface1", [virtual_controller_interface])
    switch = _switch("sw", [cpu_port], host_controller=host_controller)

    result = validate_with_policy(
        ECU,
        {
            "name": "test_ecu",
            "ethernet_ports": [_dummy_port()],
            "switches": [switch],
            "controllers": [],
            "topology": {"connections": []},
            "ecu_metadata": _ecu_metadata(),
        },
        path=None,
    )

    assert_warnings(
        result,
        "FLYNC-ECU-WARN-STRUCT-211",
        "FLYNC-ECU-WARN-STRUCT-212",
        "FLYNC-ECU-WARN-STRUCT-238",
    )


def test_internal_connections_know_their_ecu():
    """The ECU hands itself to every internal connection, not just to the RootModel wrapper around it."""
    from tests.model_builders import make_ethernet_ecu

    ecu = make_ethernet_ecu()

    assert ecu.topology is not None
    assert [conn.root.ecu for conn in ecu.topology.connections] == [ecu]
