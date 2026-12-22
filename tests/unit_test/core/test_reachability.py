"""Unit tests for L2/L3 endpoint reachability validation (PDU and SOME/IP)."""

from __future__ import annotations

from ipaddress import IPv4Address, IPv4Network, IPv6Address, IPv6Network
from types import SimpleNamespace
from typing import Any

import pytest

from flync.core.datatypes.ipaddress import IPv6AddressEntry
from flync.core.utils.exceptions_handling import validate_with_policy
from flync.core.validators.reachability import (
    EndpointInfo,
    ReachabilityResolver,
    _ip_in_network,
    _route_network,
    validate_pdu_reachability,
)
from flync.model.flync_model import FLYNCModel
from tests.error_assertions import assert_single_warning


def _ver() -> dict[str, Any]:
    return {"version_schema": "semver", "version": "0.16.0"}


def _ecu_metadata() -> dict[str, Any]:
    return {"type": "ecu", "author": "test", "compatible_flync_version": _ver()}


def _controller_metadata() -> dict[str, Any]:
    return {"type": "embedded", "author": "test", "target_system": "test_target", "compatible_flync_version": _ver()}


def _system_metadata() -> dict[str, Any]:
    return {"type": "system", "release": _ver(), "author": "test", "compatible_flync_version": _ver()}


def _mdi(role: str = "master") -> dict[str, Any]:
    return {"mode": "base_t1", "speed": 100, "role": role}


def _mii(mode: str = "mac") -> dict[str, Any]:
    return {"type": "rmii", "speed": 100, "mode": mode}


def _simple_ecu(
    name: str,
    port_name: str,
    mac: str,
    ip: str,
    vlan_id: int,
    sockets: list[dict[str, Any]],
    *,
    role: str = "master",
    routing_table: list[dict[str, Any]] | None = None,
) -> dict[str, Any]:
    iface_name = f"{name}_eth0"
    ctrl_name = f"{name}_ctrl"
    vci_name = f"{name}_v{vlan_id}"
    return {
        "name": name,
        "ecu_metadata": _ecu_metadata(),
        "ethernet_ports": [
            {
                "name": port_name,
                "mdi_config": _mdi(role),
                "mii_config": _mii("phy"),
            }
        ],
        "controllers": [
            {
                "name": ctrl_name,
                "controller_metadata": _controller_metadata(),
                "ethernet_interfaces": [
                    {
                        "name": iface_name,
                        "interface_config": {
                            "mac_address": mac,
                            "mii_config": _mii("mac"),
                            "virtual_interfaces": [
                                {
                                    "name": vci_name,
                                    "vlanid": vlan_id,
                                    "addresses": [{"address": ip, "ipv4netmask": "255.255.255.0"}],
                                }
                            ],
                            "routing_table": routing_table or [],
                        },
                        "sockets": [{"name": f"{name}_socks", "vlan_id": vlan_id, "sockets": sockets}] if sockets else [],
                    }
                ],
            }
        ],
        "topology": {
            "connections": [
                {
                    "type": "ecu_port_to_controller_interface",
                    "id": f"{name}_ic1",
                    "ecu_port": port_name,
                    "controller_interface": iface_name,
                }
            ]
        },
    }


def _switch_ecu(
    name: str,
    port_a: str,
    port_b: str,
    vlan_id: int,
    *,
    include_port_b_in_vlan: bool = True,
) -> dict[str, Any]:
    sw_port_a = f"{name}_sp0"
    sw_port_b = f"{name}_sp1"
    vlan_ports = [sw_port_a, sw_port_b] if include_port_b_in_vlan else [sw_port_a]
    return {
        "name": name,
        "ecu_metadata": _ecu_metadata(),
        "ethernet_ports": [
            {"name": port_a, "mdi_config": _mdi("slave"), "mii_config": _mii("phy")},
            {"name": port_b, "mdi_config": _mdi("slave"), "mii_config": _mii("phy")},
        ],
        "controllers": [],
        "switches": [
            {
                "name": f"{name}_sw",
                "switch_config": {
                    "meta": _controller_metadata(),
                    "ports": [
                        {"name": sw_port_a, "silicon_port_no": 0, "mii_config": _mii("mac"), "default_vlan_id": vlan_id},
                        {"name": sw_port_b, "silicon_port_no": 1, "mii_config": _mii("mac"), "default_vlan_id": vlan_id},
                    ],
                    "vlans": [{"name": f"VLAN{vlan_id}", "id": vlan_id, "default_priority": 0, "ports": vlan_ports}],
                },
            }
        ],
        "topology": {
            "connections": [
                {"type": "ecu_port_to_switch_port", "id": f"{name}_ic0", "ecu_port": port_a, "switch_port": sw_port_a},
                {"type": "ecu_port_to_switch_port", "id": f"{name}_ic1", "ecu_port": port_b, "switch_port": sw_port_b},
            ]
        },
    }


def _router_ecu(
    name: str,
    port_a: str,
    port_b: str,
    ip_a: str,
    vlan_a: int,
    ip_b: str,
    vlan_b: int,
    *,
    sockets_a: list[dict[str, Any]] | None = None,
    sockets_b: list[dict[str, Any]] | None = None,
) -> dict[str, Any]:
    iface_a = f"{name}_eth0"
    iface_b = f"{name}_eth1"
    ctrl_name = f"{name}_ctrl"
    return {
        "name": name,
        "ecu_metadata": _ecu_metadata(),
        "ethernet_ports": [
            {"name": port_a, "mdi_config": _mdi("slave"), "mii_config": _mii("phy")},
            {"name": port_b, "mdi_config": _mdi("slave"), "mii_config": _mii("phy")},
        ],
        "controllers": [
            {
                "name": ctrl_name,
                "controller_metadata": _controller_metadata(),
                "ethernet_interfaces": [
                    {
                        "name": iface_a,
                        "interface_config": {
                            "mac_address": "02:00:00:00:01:01",
                            "mii_config": _mii("mac"),
                            "virtual_interfaces": [
                                {
                                    "name": f"{name}_va",
                                    "vlanid": vlan_a,
                                    "addresses": [{"address": ip_a, "ipv4netmask": "255.255.255.0"}],
                                }
                            ],
                        },
                        "sockets": [{"name": f"{name}_sa", "vlan_id": vlan_a, "sockets": sockets_a}] if sockets_a else [],
                    },
                    {
                        "name": iface_b,
                        "interface_config": {
                            "mac_address": "02:00:00:00:01:02",
                            "mii_config": _mii("mac"),
                            "virtual_interfaces": [
                                {
                                    "name": f"{name}_vb",
                                    "vlanid": vlan_b,
                                    "addresses": [{"address": ip_b, "ipv4netmask": "255.255.255.0"}],
                                }
                            ],
                        },
                        "sockets": [{"name": f"{name}_sb", "vlan_id": vlan_b, "sockets": sockets_b}] if sockets_b else [],
                    },
                ],
            }
        ],
        "topology": {
            "connections": [
                {"type": "ecu_port_to_controller_interface", "id": f"{name}_ic0", "ecu_port": port_a, "controller_interface": iface_a},
                {"type": "ecu_port_to_controller_interface", "id": f"{name}_ic1", "ecu_port": port_b, "controller_interface": iface_b},
            ]
        },
    }


def _model_data(
    ecus: list[dict[str, Any]],
    connections: list[dict[str, Any]],
    communication: dict[str, Any] | None = None,
) -> dict[str, Any]:
    data: dict[str, Any] = {
        "metadata": _system_metadata(),
        "ecus": ecus,
        "topology": {"ethernet_topology": {"connections": connections}},
    }
    if communication is not None:
        data["communication"] = communication
    return data


def _pdu_comm(pdu_name: str = "PDU_Status") -> dict[str, Any]:
    return {
        "channels": {
            "pdus": [
                {
                    "type": "standard",
                    "name": pdu_name,
                    "length": 4,
                    "signals": [],
                }
            ]
        }
    }


def test_pdu_l2_reachable_no_warning() -> None:
    ecu_tx = _simple_ecu(
        "ecu_tx",
        "tx_p0",
        "02:00:00:00:00:01",
        "10.0.40.1",
        40,
        [
            {
                "name": "sock_tx",
                "protocol": "udp",
                "endpoint_address": "10.0.40.1",
                "port_no": 41001,
                "deployments": [{"deployment_type": "pdu_sender", "pdu_ref": "PDU_Status"}],
            }
        ],
    )
    ecu_rx = _simple_ecu(
        "ecu_rx",
        "rx_p0",
        "02:00:00:00:00:02",
        "10.0.40.2",
        40,
        [
            {
                "name": "sock_rx",
                "protocol": "udp",
                "endpoint_address": "10.0.40.2",
                "port_no": 41001,
                "deployments": [{"deployment_type": "pdu_receiver", "pdu_ref": "PDU_Status"}],
            }
        ],
    )
    sw = _switch_ecu("sw_ecu", "sw_p0", "sw_p1", 40, include_port_b_in_vlan=True)

    model, findings = validate_with_policy(
        FLYNCModel,
        _model_data(
            [ecu_tx, sw, ecu_rx],
            [
                {"id": "c1", "type": "ecu_port_to_ecu_port", "ecu1_port": "tx_p0", "ecu2_port": "sw_p0"},
                {"id": "c2", "type": "ecu_port_to_ecu_port", "ecu1_port": "rx_p0", "ecu2_port": "sw_p1"},
            ],
            _pdu_comm(),
        ),
        path=None,
    )
    assert model is not None, f"unexpected errors: {findings}"
    assert findings == []


def test_pdu_l2_blocked_by_missing_switch_port_vlan_warns() -> None:
    ecu_tx = _simple_ecu(
        "ecu_tx",
        "tx_p0",
        "02:00:00:00:00:01",
        "10.0.40.1",
        40,
        [
            {
                "name": "sock_tx",
                "protocol": "udp",
                "endpoint_address": "10.0.40.1",
                "port_no": 41001,
                "deployments": [{"deployment_type": "pdu_sender", "pdu_ref": "PDU_Status"}],
            }
        ],
    )
    ecu_rx = _simple_ecu(
        "ecu_rx",
        "rx_p0",
        "02:00:00:00:00:02",
        "10.0.40.2",
        40,
        [
            {
                "name": "sock_rx",
                "protocol": "udp",
                "endpoint_address": "10.0.40.2",
                "port_no": 41001,
                "deployments": [{"deployment_type": "pdu_receiver", "pdu_ref": "PDU_Status"}],
            }
        ],
    )
    sw = _switch_ecu("sw_ecu", "sw_p0", "sw_p1", 40, include_port_b_in_vlan=False)

    result = validate_with_policy(
        FLYNCModel,
        _model_data(
            [ecu_tx, sw, ecu_rx],
            [
                {"id": "c1", "type": "ecu_port_to_ecu_port", "ecu1_port": "tx_p0", "ecu2_port": "sw_p0"},
                {"id": "c2", "type": "ecu_port_to_ecu_port", "ecu1_port": "rx_p0", "ecu2_port": "sw_p1"},
            ],
            _pdu_comm(),
        ),
        path=None,
    )
    assert_single_warning(result, "FLYNC-CMN-WARN-CONS-567", "switch port 'sw_ecu_sp1' not in VLAN 40")


def test_pdu_cross_vlan_reachable_via_l3_route_no_warning() -> None:
    ecu_tx = _simple_ecu(
        "ecu_tx",
        "tx_p0",
        "02:00:00:00:00:01",
        "10.0.10.2",
        10,
        [
            {
                "name": "sock_tx",
                "protocol": "udp",
                "endpoint_address": "10.0.10.2",
                "port_no": 41001,
                "deployments": [{"deployment_type": "pdu_sender", "pdu_ref": "PDU_Status"}],
            }
        ],
        routing_table=[
            {
                "destination": {"address": "10.0.20.0", "ipv4netmask": "255.255.255.0"},
                "default_gateway": "10.0.10.1",
                "egress_interface": "ecu_tx_v10",
            }
        ],
    )
    ecu_rx = _simple_ecu(
        "ecu_rx",
        "rx_p0",
        "02:00:00:00:00:02",
        "10.0.20.2",
        20,
        [
            {
                "name": "sock_rx",
                "protocol": "udp",
                "endpoint_address": "10.0.20.2",
                "port_no": 41001,
                "deployments": [{"deployment_type": "pdu_receiver", "pdu_ref": "PDU_Status"}],
            }
        ],
    )
    gw = _router_ecu("gw", "gw_p0", "gw_p1", "10.0.10.1", 10, "10.0.20.1", 20)

    model, findings = validate_with_policy(
        FLYNCModel,
        _model_data(
            [ecu_tx, gw, ecu_rx],
            [
                {"id": "c1", "type": "ecu_port_to_ecu_port", "ecu1_port": "tx_p0", "ecu2_port": "gw_p0"},
                {"id": "c2", "type": "ecu_port_to_ecu_port", "ecu1_port": "rx_p0", "ecu2_port": "gw_p1"},
            ],
            _pdu_comm(),
        ),
        path=None,
    )
    assert model is not None, f"unexpected errors: {findings}"
    assert findings == []


def test_pdu_cross_vlan_without_route_warns() -> None:
    ecu_tx = _simple_ecu(
        "ecu_tx",
        "tx_p0",
        "02:00:00:00:00:01",
        "10.0.10.2",
        10,
        [
            {
                "name": "sock_tx",
                "protocol": "udp",
                "endpoint_address": "10.0.10.2",
                "port_no": 41001,
                "deployments": [{"deployment_type": "pdu_sender", "pdu_ref": "PDU_Status"}],
            }
        ],
    )
    ecu_rx = _simple_ecu(
        "ecu_rx",
        "rx_p0",
        "02:00:00:00:00:02",
        "10.0.20.2",
        20,
        [
            {
                "name": "sock_rx",
                "protocol": "udp",
                "endpoint_address": "10.0.20.2",
                "port_no": 41001,
                "deployments": [{"deployment_type": "pdu_receiver", "pdu_ref": "PDU_Status"}],
            }
        ],
    )
    gw = _router_ecu("gw", "gw_p0", "gw_p1", "10.0.10.1", 10, "10.0.20.1", 20)

    result = validate_with_policy(
        FLYNCModel,
        _model_data(
            [ecu_tx, gw, ecu_rx],
            [
                {"id": "c1", "type": "ecu_port_to_ecu_port", "ecu1_port": "tx_p0", "ecu2_port": "gw_p0"},
                {"id": "c2", "type": "ecu_port_to_ecu_port", "ecu1_port": "rx_p0", "ecu2_port": "gw_p1"},
            ],
            _pdu_comm(),
        ),
        path=None,
    )
    assert_single_warning(result, "FLYNC-CMN-WARN-CONS-567", "different VLANs (VLAN 10 vs VLAN 20)")


def test_pdu_cross_vlan_bridged_by_forwarder_no_warning() -> None:
    ecu_tx = _simple_ecu(
        "ecu_tx",
        "tx_p0",
        "02:00:00:00:00:01",
        "10.0.10.2",
        10,
        [
            {
                "name": "sock_tx",
                "protocol": "udp",
                "endpoint_address": "10.0.10.2",
                "port_no": 41001,
                "deployments": [{"deployment_type": "pdu_sender", "pdu_ref": "PDU_Status"}],
            }
        ],
    )
    ecu_rx = _simple_ecu(
        "ecu_rx",
        "rx_p0",
        "02:00:00:00:00:02",
        "10.0.20.2",
        20,
        [
            {
                "name": "sock_rx",
                "protocol": "udp",
                "endpoint_address": "10.0.20.2",
                "port_no": 41001,
                "deployments": [{"deployment_type": "pdu_receiver", "pdu_ref": "PDU_Status"}],
            }
        ],
    )
    gw = _router_ecu(
        "gw",
        "gw_p0",
        "gw_p1",
        "10.0.10.1",
        10,
        "10.0.20.1",
        20,
        sockets_a=[
            {
                "name": "gw_in",
                "protocol": "udp",
                "endpoint_address": "10.0.10.1",
                "port_no": 41001,
                "deployments": [
                    {
                        "deployment_type": "pdu_forwarder",
                        "pdu_ref": "PDU_Status",
                        "egresses": [{"egress_type": "eth_socket", "socket_ref": "gw_out"}],
                    }
                ],
            }
        ],
        sockets_b=[
            {
                "name": "gw_out",
                "protocol": "udp",
                "endpoint_address": "10.0.20.1",
                "port_no": 41001,
                "deployments": [{"deployment_type": "pdu_sender", "pdu_ref": "PDU_Status"}],
            }
        ],
    )

    model, findings = validate_with_policy(
        FLYNCModel,
        _model_data(
            [ecu_tx, gw, ecu_rx],
            [
                {"id": "c1", "type": "ecu_port_to_ecu_port", "ecu1_port": "tx_p0", "ecu2_port": "gw_p0"},
                {"id": "c2", "type": "ecu_port_to_ecu_port", "ecu1_port": "rx_p0", "ecu2_port": "gw_p1"},
            ],
            _pdu_comm(),
        ),
        path=None,
    )
    assert model is not None, f"unexpected errors: {findings}"
    assert findings == []


def test_someip_consumer_unreachable_warns() -> None:
    ecu_prov = _simple_ecu(
        "ecu_prov",
        "prov_p0",
        "02:00:00:00:00:01",
        "10.0.10.1",
        10,
        [
            {
                "name": "sock_prov",
                "protocol": "udp",
                "endpoint_address": "10.0.10.1",
                "port_no": 30501,
                "deployments": [{"deployment_type": "someip_provider", "service": 0x1234, "major_version": 1, "instance_id": 1}],
            }
        ],
    )
    ecu_cons = _simple_ecu(
        "ecu_cons",
        "cons_p0",
        "02:00:00:00:00:02",
        "10.0.10.2",
        10,
        [
            {
                "name": "sock_cons",
                "protocol": "udp",
                "endpoint_address": "10.0.10.2",
                "port_no": 30502,
                "deployments": [{"deployment_type": "someip_consumer", "service": 0x1234, "major_version": 1, "instance_id": 1}],
            }
        ],
    )
    sw = _switch_ecu("sw_ecu", "sw_p0", "sw_p1", 10, include_port_b_in_vlan=False)

    result = validate_with_policy(
        FLYNCModel,
        _model_data(
            [ecu_prov, sw, ecu_cons],
            [
                {"id": "c1", "type": "ecu_port_to_ecu_port", "ecu1_port": "prov_p0", "ecu2_port": "sw_p0"},
                {"id": "c2", "type": "ecu_port_to_ecu_port", "ecu1_port": "cons_p0", "ecu2_port": "sw_p1"},
            ],
        ),
        path=None,
    )
    assert_single_warning(result, "FLYNC-CMN-WARN-CONS-568", "switch port 'sw_ecu_sp1' not in VLAN 10")


def test_pdu_forwarder_relay_does_not_false_warn_origin_vlan_receiver() -> None:
    """
    A PDUForwarder egress socket carries its own ``pdu_sender`` deployment (required by FLYNC),
    but it is a relay hop for VLAN 20 — not an origin sender expected to reach VLAN 10 receivers.
    """
    ecu_tx = _simple_ecu(
        "ecu_tx",
        "tx_p0",
        "02:00:00:00:00:01",
        "10.0.10.2",
        10,
        [
            {
                "name": "sock_tx",
                "protocol": "udp",
                "endpoint_address": "10.0.10.2",
                "port_no": 41001,
                "deployments": [{"deployment_type": "pdu_sender", "pdu_ref": "PDU_Status"}],
            }
        ],
    )
    ecu_rx_origin = _simple_ecu(
        "ecu_rx_origin",
        "rx1_p0",
        "02:00:00:00:00:03",
        "10.0.10.3",
        10,
        [
            {
                "name": "sock_rx_origin",
                "protocol": "udp",
                "endpoint_address": "10.0.10.3",
                "port_no": 41001,
                "deployments": [{"deployment_type": "pdu_receiver", "pdu_ref": "PDU_Status"}],
            }
        ],
    )
    ecu_rx_fwd = _simple_ecu(
        "ecu_rx_fwd",
        "rx2_p0",
        "02:00:00:00:00:02",
        "10.0.20.2",
        20,
        [
            {
                "name": "sock_rx_fwd",
                "protocol": "udp",
                "endpoint_address": "10.0.20.2",
                "port_no": 41001,
                "deployments": [{"deployment_type": "pdu_receiver", "pdu_ref": "PDU_Status"}],
            }
        ],
    )
    sw10 = _switch_ecu("sw10", "sw10_p0", "sw10_p1", 10, include_port_b_in_vlan=True)
    # Add a third switch port on VLAN 10 so tx, rx_origin, and gw_p0 all share VLAN 10.
    sw10["ethernet_ports"].append({"name": "sw10_p2", "mdi_config": _mdi("master"), "mii_config": _mii("phy")})
    sw10["switches"][0]["switch_config"]["ports"].append(
        {"name": "sw10_sp2", "silicon_port_no": 2, "mii_config": _mii("mac"), "default_vlan_id": 10}
    )
    sw10["switches"][0]["switch_config"]["vlans"][0]["ports"].append("sw10_sp2")
    sw10["topology"]["connections"].append({"type": "ecu_port_to_switch_port", "id": "sw10_ic2", "ecu_port": "sw10_p2", "switch_port": "sw10_sp2"})
    gw = _router_ecu(
        "gw",
        "gw_p0",
        "gw_p1",
        "10.0.10.1",
        10,
        "10.0.20.1",
        20,
        sockets_a=[
            {
                "name": "gw_in",
                "protocol": "udp",
                "endpoint_address": "10.0.10.1",
                "port_no": 41001,
                "deployments": [
                    {
                        "deployment_type": "pdu_forwarder",
                        "pdu_ref": "PDU_Status",
                        "egresses": [{"egress_type": "eth_socket", "socket_ref": "gw_out"}],
                    }
                ],
            }
        ],
        sockets_b=[
            {
                "name": "gw_out",
                "protocol": "udp",
                "endpoint_address": "10.0.20.1",
                "port_no": 41001,
                "deployments": [{"deployment_type": "pdu_sender", "pdu_ref": "PDU_Status"}],
            }
        ],
    )

    model, findings = validate_with_policy(
        FLYNCModel,
        _model_data(
            [ecu_tx, ecu_rx_origin, sw10, gw, ecu_rx_fwd],
            [
                {"id": "c1", "type": "ecu_port_to_ecu_port", "ecu1_port": "tx_p0", "ecu2_port": "sw10_p0"},
                {"id": "c2", "type": "ecu_port_to_ecu_port", "ecu1_port": "rx1_p0", "ecu2_port": "sw10_p1"},
                {"id": "c3", "type": "ecu_port_to_ecu_port", "ecu1_port": "gw_p0", "ecu2_port": "sw10_p2"},
                {"id": "c4", "type": "ecu_port_to_ecu_port", "ecu1_port": "rx2_p0", "ecu2_port": "gw_p1"},
            ],
            _pdu_comm(),
        ),
        path=None,
    )
    assert model is not None, f"unexpected errors: {findings}"
    assert findings == []


def test_pdu_same_interface_local_reachable_no_warning() -> None:
    ecu = _simple_ecu(
        "ecu_local",
        "loc_p0",
        "02:00:00:00:00:01",
        "10.0.10.1",
        10,
        [
            {
                "name": "sock_tx",
                "protocol": "udp",
                "endpoint_address": "10.0.10.1",
                "port_no": 41001,
                "deployments": [{"deployment_type": "pdu_sender", "pdu_ref": "PDU_Status"}],
            },
            {
                "name": "sock_rx",
                "protocol": "udp",
                "endpoint_address": "10.0.10.1",
                "port_no": 41002,
                "deployments": [{"deployment_type": "pdu_receiver", "pdu_ref": "PDU_Status"}],
            },
        ],
    )
    peer = _simple_ecu("peer", "peer_p0", "02:00:00:00:00:02", "10.0.10.2", 10, [], role="slave")

    model, findings = validate_with_policy(
        FLYNCModel,
        _model_data(
            [ecu, peer],
            [{"id": "c1", "type": "ecu_port_to_ecu_port", "ecu1_port": "loc_p0", "ecu2_port": "peer_p0"}],
            _pdu_comm(),
        ),
        path=None,
    )
    assert model is not None, f"unexpected errors: {findings}"
    assert findings == []


def test_pdu_receiver_without_sender_no_warning() -> None:
    ecu_rx = _simple_ecu(
        "ecu_rx",
        "rx_p0",
        "02:00:00:00:00:02",
        "10.0.10.2",
        10,
        [
            {
                "name": "sock_rx",
                "protocol": "udp",
                "endpoint_address": "10.0.10.2",
                "port_no": 41001,
                "deployments": [{"deployment_type": "pdu_receiver", "pdu_ref": "PDU_Status"}],
            }
        ],
    )
    peer = _simple_ecu("peer", "peer_p0", "02:00:00:00:00:01", "10.0.10.1", 10, [], role="slave")

    model, findings = validate_with_policy(
        FLYNCModel,
        _model_data(
            [ecu_rx, peer],
            [{"id": "c1", "type": "ecu_port_to_ecu_port", "ecu1_port": "rx_p0", "ecu2_port": "peer_p0"}],
            _pdu_comm(),
        ),
        path=None,
    )
    assert model is not None, f"unexpected errors: {findings}"
    assert findings == []


def test_pdu_l2_disconnected_physical_path_warns() -> None:
    ecu_tx = _simple_ecu(
        "ecu_tx",
        "tx_p0",
        "02:00:00:00:00:01",
        "10.0.10.1",
        10,
        [
            {
                "name": "sock_tx",
                "protocol": "udp",
                "endpoint_address": "10.0.10.1",
                "port_no": 41001,
                "deployments": [{"deployment_type": "pdu_sender", "pdu_ref": "PDU_Status"}],
            }
        ],
    )
    ecu_tx_peer = _simple_ecu("tx_peer", "tx_peer_p0", "02:00:00:00:00:11", "10.0.10.11", 10, [], role="slave")
    ecu_rx = _simple_ecu(
        "ecu_rx",
        "rx_p0",
        "02:00:00:00:00:02",
        "10.0.10.2",
        10,
        [
            {
                "name": "sock_rx",
                "protocol": "udp",
                "endpoint_address": "10.0.10.2",
                "port_no": 41001,
                "deployments": [{"deployment_type": "pdu_receiver", "pdu_ref": "PDU_Status"}],
            }
        ],
    )
    ecu_rx_peer = _simple_ecu("rx_peer", "rx_peer_p0", "02:00:00:00:00:12", "10.0.10.12", 10, [], role="slave")

    result = validate_with_policy(
        FLYNCModel,
        _model_data(
            [ecu_tx, ecu_tx_peer, ecu_rx, ecu_rx_peer],
            [
                {"id": "c1", "type": "ecu_port_to_ecu_port", "ecu1_port": "tx_p0", "ecu2_port": "tx_peer_p0"},
                {"id": "c2", "type": "ecu_port_to_ecu_port", "ecu1_port": "rx_p0", "ecu2_port": "rx_peer_p0"},
            ],
            _pdu_comm(),
        ),
        path=None,
    )
    assert_single_warning(result, "FLYNC-CMN-WARN-CONS-567", "no physical network path connects")


def test_pdu_multicast_cross_vlan_warns() -> None:
    ecu_tx = _simple_ecu(
        "ecu_tx",
        "tx_p0",
        "02:00:00:00:00:01",
        "10.0.10.1",
        10,
        [
            {
                "name": "sock_tx",
                "protocol": "udp",
                "endpoint_address": "239.0.10.1",
                "endpoint_type": "multicast",
                "port_no": 41001,
                "deployments": [{"deployment_type": "pdu_sender", "pdu_ref": "PDU_Status"}],
            }
        ],
    )
    ecu_rx = _simple_ecu(
        "ecu_rx",
        "rx_p0",
        "02:00:00:00:00:02",
        "10.0.20.2",
        20,
        [
            {
                "name": "sock_rx",
                "protocol": "udp",
                "endpoint_address": "239.0.10.1",
                "endpoint_type": "multicast",
                "port_no": 41001,
                "deployments": [{"deployment_type": "pdu_receiver", "pdu_ref": "PDU_Status"}],
            }
        ],
    )
    gw = _router_ecu("gw", "gw_p0", "gw_p1", "10.0.10.254", 10, "10.0.20.254", 20)

    result = validate_with_policy(
        FLYNCModel,
        _model_data(
            [ecu_tx, gw, ecu_rx],
            [
                {"id": "c1", "type": "ecu_port_to_ecu_port", "ecu1_port": "tx_p0", "ecu2_port": "gw_p0"},
                {"id": "c2", "type": "ecu_port_to_ecu_port", "ecu1_port": "rx_p0", "ecu2_port": "gw_p1"},
            ],
            _pdu_comm(),
        ),
        path=None,
    )
    assert_single_warning(result, "FLYNC-CMN-WARN-CONS-567", "multicast endpoints are on different VLANs")


def test_someip_reachable_and_consumer_without_provider_no_warning() -> None:
    ecu_prov = _simple_ecu(
        "ecu_prov",
        "prov_p0",
        "02:00:00:00:00:01",
        "10.0.10.1",
        10,
        [
            {
                "name": "sock_prov",
                "protocol": "udp",
                "endpoint_address": "10.0.10.1",
                "port_no": 30501,
                "deployments": [{"deployment_type": "someip_provider", "service": 0x1234, "major_version": 1, "instance_id": 1}],
            }
        ],
    )
    ecu_cons = _simple_ecu(
        "ecu_cons",
        "cons_p0",
        "02:00:00:00:00:02",
        "10.0.10.2",
        10,
        [
            {
                "name": "sock_cons_ok",
                "protocol": "udp",
                "endpoint_address": "10.0.10.2",
                "port_no": 30502,
                "deployments": [{"deployment_type": "someip_consumer", "service": 0x1234, "major_version": 1, "instance_id": 1}],
            },
            {
                "name": "sock_cons_orphan",
                "protocol": "udp",
                "endpoint_address": "10.0.10.2",
                "port_no": 30503,
                "deployments": [{"deployment_type": "someip_consumer", "service": 0x5678, "major_version": 1, "instance_id": 1}],
            },
        ],
        role="slave",
    )

    model, findings = validate_with_policy(
        FLYNCModel,
        _model_data(
            [ecu_prov, ecu_cons],
            [{"id": "c1", "type": "ecu_port_to_ecu_port", "ecu1_port": "prov_p0", "ecu2_port": "cons_p0"}],
        ),
        path=None,
    )
    assert model is not None, f"unexpected errors: {findings}"
    assert findings == []


def test_pdu_l3_multi_hop_via_two_gateways_no_warning() -> None:
    ecu_tx = _simple_ecu(
        "ecu_tx",
        "tx_p0",
        "02:00:00:00:00:01",
        "10.0.10.2",
        10,
        [
            {
                "name": "sock_tx",
                "protocol": "udp",
                "endpoint_address": "10.0.10.2",
                "port_no": 41001,
                "deployments": [{"deployment_type": "pdu_sender", "pdu_ref": "PDU_Status"}],
            }
        ],
        routing_table=[
            {
                "destination": {"address": "10.0.30.0", "ipv4netmask": "255.255.255.0"},
                "default_gateway": "10.0.10.1",
                "egress_interface": "ecu_tx_v10",
            }
        ],
    )
    gw1 = _router_ecu("gw1", "gw1_p0", "gw1_p1", "10.0.10.1", 10, "10.0.20.1", 20)
    gw1["controllers"][0]["ethernet_interfaces"][1]["interface_config"]["routing_table"] = [
        {
            "destination": {"address": "10.0.30.0", "ipv4netmask": "255.255.255.0"},
            "default_gateway": "10.0.20.2",
            "egress_interface": "gw1_vb",
        }
    ]
    gw2 = _router_ecu("gw2", "gw2_p0", "gw2_p1", "10.0.20.2", 20, "10.0.30.1", 30)
    gw2["ethernet_ports"][0]["mdi_config"]["role"] = "master"
    gw2["controllers"][0]["ethernet_interfaces"][0]["interface_config"]["mac_address"] = "02:00:00:00:02:01"
    gw2["controllers"][0]["ethernet_interfaces"][1]["interface_config"]["mac_address"] = "02:00:00:00:02:02"
    ecu_rx = _simple_ecu(
        "ecu_rx",
        "rx_p0",
        "02:00:00:00:00:03",
        "10.0.30.2",
        30,
        [
            {
                "name": "sock_rx",
                "protocol": "udp",
                "endpoint_address": "10.0.30.2",
                "port_no": 41001,
                "deployments": [{"deployment_type": "pdu_receiver", "pdu_ref": "PDU_Status"}],
            }
        ],
    )

    model, findings = validate_with_policy(
        FLYNCModel,
        _model_data(
            [ecu_tx, gw1, gw2, ecu_rx],
            [
                {"id": "c1", "type": "ecu_port_to_ecu_port", "ecu1_port": "tx_p0", "ecu2_port": "gw1_p0"},
                {"id": "c2", "type": "ecu_port_to_ecu_port", "ecu1_port": "gw1_p1", "ecu2_port": "gw2_p0"},
                {"id": "c3", "type": "ecu_port_to_ecu_port", "ecu1_port": "gw2_p1", "ecu2_port": "rx_p0"},
            ],
            _pdu_comm(),
        ),
        path=None,
    )
    assert model is not None, f"unexpected errors: {findings}"
    assert findings == []


def test_resolver_ipv6_and_edge_helpers() -> None:
    fake_ipv6_route = SimpleNamespace(destination=IPv6AddressEntry(address="fd00::", ipv6prefix=64))
    net6 = _route_network(fake_ipv6_route)  # type: ignore[arg-type]
    assert net6 == IPv6Network("fd00::/64")
    assert _ip_in_network(IPv6Address("fd00::1"), net6) is True
    assert _ip_in_network(IPv4Address("10.0.0.1"), net6) is False
    assert _ip_in_network(IPv6Address("fd00::1"), IPv4Network("10.0.0.0/24")) is False

    with pytest.raises(TypeError, match="Unsupported route destination type"):
        _route_network(SimpleNamespace(destination=object()))  # type: ignore[arg-type]

    ecu_a = _simple_ecu("ecu_a", "a_p0", "02:00:00:00:00:01", "10.0.10.1", 10, [])
    ecu_b = _simple_ecu("ecu_b", "b_p0", "02:00:00:00:00:02", "10.0.10.2", 10, [], role="slave")
    model, findings = validate_with_policy(
        FLYNCModel,
        _model_data([ecu_a, ecu_b], [{"id": "c1", "type": "ecu_port_to_ecu_port", "ecu1_port": "a_p0", "ecu2_port": "b_p0"}]),
        path=None,
    )
    assert model is not None and findings == []

    resolver = ReachabilityResolver(model)
    iface_a = model.ecus[0].get_all_interfaces()[0]
    iface_b = model.ecus[1].get_all_interfaces()[0]

    assert resolver.is_l2_reachable(iface_a, iface_a, 10) is True
    assert resolver.is_l3_reachable(iface_a, iface_b, 10, IPv4Address("239.0.0.1")) is False
    assert resolver.is_l3_reachable(iface_a, iface_b, 10, IPv4Address("10.0.10.2"), max_hops=0) is False
    assert "source interface" in resolver.diagnose_l2_failure(iface_a, iface_b, 99)

    orig_ctrl = iface_a._controller
    try:
        iface_a._controller = None
        assert resolver.is_l3_reachable(iface_a, iface_b, 10, IPv4Address("10.0.10.2")) is False
    finally:
        iface_a._controller = orig_ctrl

    # Same-controller multi-interface L2 check.
    gw = _router_ecu("gw", "gw_p0", "gw_p1", "10.0.10.1", 10, "10.0.20.1", 20)
    gw_model, gw_findings = validate_with_policy(
        FLYNCModel,
        _model_data([gw], []),
        path=None,
    )
    assert gw_model is not None and gw_findings
    gw_resolver = ReachabilityResolver(gw_model)
    gw_if0, gw_if1 = gw_model.ecus[0].get_all_interfaces()
    assert gw_resolver.is_l2_reachable(gw_if0, gw_if1, 10) is False
    assert "target interface" in gw_resolver.diagnose_l2_failure(gw_if0, gw_if1, 10)


def test_resolver_remaining_branches_full_coverage() -> None:
    """Exercise defensive guards, direct L3 delivery, and fallback lookups for 100% coverage."""
    from unittest.mock import patch

    from flync.model.flync_4_signal.forwarder import EthSocketEgress, ForwarderEgress, PDUForwarder
    from flync.model.flync_4_signal.pdu_deployment import PDUReceiver, PDUSender

    ecu_tx = _simple_ecu(
        "ecu_tx",
        "tx_p0",
        "02:00:00:00:00:01",
        "10.0.10.2",
        10,
        [],
        routing_table=[
            {
                "destination": {"address": "10.0.10.0", "ipv4netmask": "255.255.255.0"},
                "default_gateway": "10.0.10.1",
                "egress_interface": "ecu_tx_v10",
            },
            {
                "destination": {"address": "10.0.20.0", "ipv4netmask": "255.255.255.0"},
                "default_gateway": "10.0.10.1",
                "egress_interface": "ecu_tx_v10",
            },
        ],
    )
    gw = _router_ecu("gw", "gw_p0", "gw_p1", "10.0.10.1", 10, "10.0.20.1", 20)
    ecu_rx = _simple_ecu("ecu_rx", "rx_p0", "02:00:00:00:00:02", "10.0.10.3", 10, [])

    model, findings = validate_with_policy(
        FLYNCModel,
        _model_data(
            [ecu_tx, gw, ecu_rx],
            [
                {"id": "c1", "type": "ecu_port_to_ecu_port", "ecu1_port": "tx_p0", "ecu2_port": "gw_p0"},
                {"id": "c2", "type": "ecu_port_to_ecu_port", "ecu1_port": "rx_p0", "ecu2_port": "gw_p1"},
            ],
        ),
        path=None,
    )
    assert model is not None

    resolver = ReachabilityResolver(model)
    if_tx = model.ecus[0].get_all_interfaces()[0]
    if_gw0, if_gw1 = model.ecus[1].get_all_interfaces()
    if_rx = model.ecus[2].get_all_interfaces()[0]

    # Line 174: egress_vci missing in _vci_lookup -> continue
    saved_vci = resolver._vci_lookup.pop((id(if_tx), "ecu_tx_v10"))
    assert resolver.is_l3_reachable(if_tx, if_rx, 10, IPv4Address("10.0.10.3")) is False
    resolver._vci_lookup[(id(if_tx), "ecu_tx_v10")] = saved_vci

    # Line 179: direct delivery on egress_vlan == dst_vlan
    with patch.object(resolver, "is_l2_reachable", return_value=True):
        assert resolver.is_l3_reachable(if_tx, if_rx, 10, IPv4Address("10.0.10.3")) is True

    # Line 184: gw_vlan != egress_vlan -> continue
    resolver._ip_to_endpoints[IPv4Address("10.0.10.1")].insert(0, (if_gw1, 99))
    # Line 186: gateway not L2-reachable -> continue
    # Line 190: gw_ctrl is None -> continue
    # Line 192: gw_ctrl is dst_ctrl -> return True
    with patch.object(resolver, "is_l2_reachable", return_value=False):
        assert resolver.is_l3_reachable(if_tx, if_gw1, 20, IPv4Address("10.0.20.1")) is False

    orig_gw0_ctrl = if_gw0._controller
    try:
        if_gw0._controller = None
        with patch.object(resolver, "is_l2_reachable", return_value=True):
            assert resolver.is_l3_reachable(if_tx, if_gw1, 20, IPv4Address("10.0.20.1")) is False
    finally:
        if_gw0._controller = orig_gw0_ctrl

    assert resolver.is_l3_reachable(if_tx, if_gw1, 20, IPv4Address("10.0.20.1")) is True

    # Line 280: same VLAN, L2 fails, L3 succeeds
    ep_tx = EndpointInfo(
        "ecu_tx", "c", if_tx, 10, SimpleNamespace(name="s1", deployments=[]), IPv4Address("10.0.10.2"), False  # type: ignore[arg-type]
    )
    ep_rx = EndpointInfo(
        "ecu_rx", "c", if_rx, 10, SimpleNamespace(name="s2", deployments=[]), IPv4Address("10.0.10.3"), False  # type: ignore[arg-type]
    )
    with patch.object(resolver, "is_l2_reachable", return_value=False), patch.object(resolver, "is_l3_reachable", return_value=True):
        assert resolver.check_reachable(ep_tx, ep_rx).via == "l3"

    # Lines 264 & 269: diagnose_l2_failure with intermediate interface not in VLAN, and blocked with empty list
    orig_is_part = type(if_gw0).is_part_of_vlan

    def _only_gw0_missing(self: Any, vlan: int | None) -> bool:
        if self is if_gw0:
            return False
        return orig_is_part(self, vlan)

    with patch.object(type(if_gw0), "is_part_of_vlan", _only_gw0_missing):
        assert "interface 'gw_eth0'" in resolver.diagnose_l2_failure(if_tx, if_rx, 10)
    with patch.object(type(if_gw0), "is_part_of_vlan", return_value=True):
        assert "forwarding is blocked" in resolver.diagnose_l2_failure(if_tx, if_rx, 10)

    # Lines 356-357 & 385-387: cross-ECU forwarder egress lookup fallback by socket_by_name
    fwd_dep = PDUForwarder(pdu_ref="PDU_Cross", egresses=[ForwarderEgress(EthSocketEgress(socket_ref="remote_out"))])
    tx_sock = SimpleNamespace(name="tx_s", deployments=[SimpleNamespace(root=PDUSender(pdu_ref="PDU_Cross"))])
    fwd_sock = SimpleNamespace(name="fwd_s", deployments=[SimpleNamespace(root=fwd_dep)])
    out_sock = SimpleNamespace(name="remote_out", deployments=[SimpleNamespace(root=PDUSender(pdu_ref="PDU_Cross"))])
    rx_sock = SimpleNamespace(name="rx_s", deployments=[SimpleNamespace(root=PDUReceiver(pdu_ref="PDU_Cross"))])
    all_eps = [
        EndpointInfo("ecu_tx", "c", if_tx, 10, tx_sock, IPv4Address("10.0.10.2"), False),  # type: ignore[arg-type]
        EndpointInfo("gw", "c", if_gw0, 10, fwd_sock, IPv4Address("10.0.10.1"), False),  # type: ignore[arg-type]
        EndpointInfo("ecu_rx", "c", if_rx, 10, out_sock, IPv4Address("10.0.10.3"), False),  # type: ignore[arg-type]
        EndpointInfo("ecu_rx", "c", if_rx, 10, rx_sock, IPv4Address("10.0.10.3"), False),  # type: ignore[arg-type]
    ]
    validate_pdu_reachability(all_eps, resolver)


def test_avtp_multicast_forwarding_warning() -> None:
    from unittest.mock import patch

    from flync.core.validators.reachability import validate_avtp_multicast_forwarding

    def _ep(name: str, vlan_id: int | None, tx_macs: list[str]) -> SimpleNamespace:
        return SimpleNamespace(root=SimpleNamespace(name=name, vlan_id=vlan_id, multicast_tx=tx_macs))

    # 1. No switches in model -> early return, no warning
    no_sw_model = SimpleNamespace(
        ecus=[
            SimpleNamespace(
                name="ecu_a",
                controllers=[],
                mac_multicast_endpoints=SimpleNamespace(endpoints=[_ep("avb_p2p", 10, ["91:e0:f0:00:00:aa"])]),
            )
        ]
    )
    with patch("flync.core.validators.reachability.warn") as mock_warn:
        validate_avtp_multicast_forwarding(no_sw_model)  # type: ignore[arg-type]
        mock_warn.assert_not_called()

    # 2. Switch on ecu.switches AND ctrl.switches: VLAN 10 forwards 91:e0:f0:00:00:01 (ctrl) and 91:e0:f0:00:00:02 (ecu)
    sw_ecu = SimpleNamespace(
        name="sw_ecu",
        switches=[
            SimpleNamespace(
                switch_config=SimpleNamespace(
                    vlans=[
                        SimpleNamespace(
                            id=10,
                            multicast=[SimpleNamespace(address="91:E0:F0:00:00:02")],
                        )
                    ]
                )
            )
        ],
        controllers=[
            SimpleNamespace(
                switches=[
                    SimpleNamespace(
                        switch_config=SimpleNamespace(
                            vlans=[
                                SimpleNamespace(
                                    id=10,
                                    multicast=[SimpleNamespace(address="91:E0:F0:00:00:01")],
                                )
                            ]
                        )
                    )
                ]
            )
        ],
        mac_multicast_endpoints=None,
    )
    talker_ecu = SimpleNamespace(
        name="zonal_platform1",
        controllers=[],
        mac_multicast_endpoints=SimpleNamespace(
            endpoints=[
                _ep("avb_ok", 10, ["91:e0:f0:00:00:01"]),
                _ep("avb_ecu_sw_ok", 10, ["91:e0:f0:00:00:02"]),
                _ep("avb_missing_vlan", 10, ["91:e0:f0:00:00:aa"]),
                _ep("avb_untagged_ok", None, ["91:e0:f0:00:00:01"]),
                _ep("avb_untagged_missing", None, ["91:e0:f0:00:00:bb"]),
            ]
        ),
    )
    with patch("flync.core.validators.reachability.warn") as mock_warn:
        validate_avtp_multicast_forwarding(SimpleNamespace(ecus=[sw_ecu, talker_ecu]))  # type: ignore[arg-type]
        assert mock_warn.call_count == 2
        msgs = [c.args[0] for c in mock_warn.call_args_list]
        assert "avb_missing_vlan" in msgs[0] and "VLAN 10" in msgs[0]
        assert "avb_untagged_missing" in msgs[1] and "untagged/any VLAN" in msgs[1]
        assert all(c.kwargs["error_number"] == "570" for c in mock_warn.call_args_list)
