"""FLYNC template generators"""

# TODO add to_dict serializers to all models and use those for templating

ptp_transmitter_template = {
    "domain_id": "example_domainID_gptp_transmitter (int)",
    "src_port_identity": "example_src_port_id",
    "sync_config": {
        "type": "time_transmitter",
        "log_tx_period": "log_sync_interval (-7 - 1)",
        "two_step": "True | False (bool)",
        "tlv": ["example_tlv_entry"],
    },
}

ptp_receiver_template = {
    "domain_id": "example_domainID_gptp_receiver (int)",
    "src_port_identity": "example_src_port_id",
    "sync_config": {
        "type": "time_receiver",
        "sync_timeout": "example_sync_tiemout (int)",
        "sync_followup_timeout": "example_sync_followup_timeout (int)",
    },
}

macsec_template = {
    "macsec_config": {
        "vlan_bypass": ["name_vlan1", "name_vlan2", "name_vlan3"],
        "mka_enabled": "True | False (bool)",
        "hello_time": "example_hello_time (int)",
        "bounded_hello_time": "example_bounded_hello_time",
        "life_time": "example_life_time (int)",
        "sak_retire_time": "example_sak_retire_time (int)",
        "macsec_mode": "disabled | integrity | integrity_confidentiality",
        "kay_on": "True | False (bool)",
        "key_role": "key_server_always | key_server_never",
        "delay_protect": "True | False (bool)",
        "participant_activation": "disabled | onoperup | always",
        "sci_included": "True | False (bool)",
        "cipher_preference": {
            "type": "integrity_without_confidentiality",
            "offset_preference": 0,
        },
    }
}

mii_config_template = {
    "type": "MII | rmii | sgmii | rgmii",
    "speed": "100 | 1000",
    "mode": "phy | mac",
}

mdi_config_template = {
    "mode": "base_t1 | base_t1s",
    "speed": "100 | 1000",
    "duplex": "full | half",
    "role": "master | slave",
    "autonegotiation": "True | False (bool)",
}

controller_template = {
    "name": "example_controller",
    "interfaces": [
        {
            "name": "example_interface",
            "mac_address": "mac_address (xx:xx:xx:xx:xx:xx)",
            "mii_config": mii_config_template,
            "virtual_interfaces": [
                {
                    "name": "example_viface",
                    "vlanid": "vlanid (0-4095)",
                    "addresses": [
                        {
                            "address": "example_endpoint_ipv4 (X.X.X.X)",
                            "ipv4netmask": "example_ipv4_subnet (X.X.X.X)",
                        },
                        {
                            "address": "example_endpoint_ipv6 (X.X.X.X)",
                            "ipv6prefix": "example_ipv6_subnet (0-128)",
                        },
                    ],
                    "multicast": ["example_endpoint_multicast (X.X.X.X)"],
                }
            ],
            "ptp_config": {
                "cmlds_linkport_enabled": "True | False (bool)",
                "ptp_ports": [ptp_transmitter_template, ptp_receiver_template],
            },
            "macsec_config": macsec_template,
        }
    ],
}

ecu_ports_template = {
    "ports": [
        {
            "name": "example_port_name",
            "mii_config": mii_config_template,
            "mdi_config": mdi_config_template,
        }
    ]
}
switch_template = {
    "name": "example_switch_name",
    "ports": [
        {
            "name": "example_port_name",
            "silicon_port_no": "example_hw_port_no (int)",
            "default_vlan_id": "default_vlan_id (0-4095)",
            "mii_config": mii_config_template,
            "ptp_config": {
                "cmlds_linkport_enabled": False,
                "ptp_ports": ptp_receiver_template,
            },
            "ingress_streams": "",
            "traffic classes": "",
            "macsec_config": macsec_template,
        }
    ],
    "vlans": [
        {
            "name": "example_vlan_name",
            "id": "example_vlanid (0-4095)",
            "default_priority": "default_prio (0-7)",
            "ports": ["name_port1", "name_port2"],
            "multicast": [
                {
                    "address": "multicast_address (X.X.X.X)",
                    "ports": ["name_port1", "name_port2"],
                }
            ],
        }
    ],
}
internal_topology_template = {
    "connections": [
        {
            "type": "ecu_port_to_switch_port",
            "id": "example_conn_id (int)",
            "ecu_port": "name_ecu_port",
            "switch_port": "name_switch_port",
        },
        {
            "type": "ecu_port_to_controller_interface",
            "id": "example_conn_id (int)",
            "ecu_port": "name_ecu_port",
            "controller_interface": "name_controller_interface",
        },
        {
            "type": "switch_port_to_controller_interface",
            "id": "example_conn_id (int)",
            "switch_port": "name_ecu_port",
            "controller_interface": "name_controller_interface",
        },
        {
            "type": "switch_port_to_switch_port",
            "id": "example_conn_id (int)",
            "switch_port": "name_ecu_port",
            "switch2_port": "name_switch_port",
        },
        {
            "type": "controller_interface_to_controller_interface",
            "id": "example_conn_id (int)",
            "controller_interface1": "name_controller_interface",
            "controller_interface2": "name_controller_interface",
        },
    ]
}

system_topology_template = {
    "connections": [
        {
            "type": "ecu_port_to_ecu_port",
            "id": "example_conn_id (int)",
            "ecu1_port": "name_ecu_port",
            "ecu2_port": "name_ecu_port",
        },
        {
            "type": "ecu_port_to_ecu_port",
            "id": "example_conn_id (int)",
            "ecu1_port": "name_ecu_port",
            "ecu2_port": "name_ecu_port",
        },
    ]
}

someip_template = {
    "name": "Service Name(str)",
    "service_id": "Service Identifier in decimal(int)",
    "fields": [
        {
            "name": "field name(str)",
            "parameters": [
                {
                    "name": "parameter name(str)",
                    "type": "parameter datatype",
                }
            ],
            "field_notifier_id": "field notifier identifier in decimal(int)",
            "field_setter_id": "field setter identifier in decimal(int)",
            "field_getter_id": "field setter identifier in decimal(int)",
        }
    ],
    "events": [
        {
            "name": "event name(str)",
            "event_id": "event identifier in decimal(int)",
            "parameters": [
                {
                    "name": "parameter name(str)",
                    "type": "parameter datatype",
                }
            ],
        }
    ],
    "eventgroups": [
        {
            "name": "eventgroup name(str)",
            "eventgroup_id": "eventgroup identifier in decimal(int)",
            "events": ["event_1", "event_n"],
        }
    ],
    "methods": [
        {
            "name": "method name(str)",
            "type": "request_response | fire_and_forget",
            "method_id": "method identifier in decimal(int)",
            "input_parameters": [
                {
                    "name": "parameter name(str)",
                    "type": "parameter datatype",
                }
            ],
            "output_parameters": [
                {
                    "name": "parameter name(str)",
                    "type": "parameter datatype",
                }
            ],
        }
    ],
}

someip_deployment_template = {
    "type": "consumer | provider",
    "service": "consumer or provider service name (str)",
    "instance_id": "instance identifier of the service(int)",
    "ip_address": "unicast ip address(X.X.X.X)",
    "udp_endpoint": [
        {
            "port": "port number(int)",
            "multicast": [
                {
                    "ip_address": "multicast ip address(X.X.X.X)",
                    "port": "port number(int)",
                }
            ],
        }
    ],
    "tcp_endpoint": [
        {
            "port": "port number(int)",
        }
    ],
}
