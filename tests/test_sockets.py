import pytest
from pydantic import ValidationError
from flync.flync_4_ecu.sockets import SocketsTCP, SocketsUDP


def test_positive_udp_socket():
    udp_socket_example = {
        "endpoint_address": "10.0.0.1",
        "name": "my_socket",
        "port_no": 123,
        "udp_options": {"udp_cork": True},
        "protocol": "udp",
    }
    udp_example = SocketsUDP.model_validate(udp_socket_example)
    assert isinstance(udp_example, SocketsUDP)


def test_positive_tcp_socket():
    tcp_socket_exapmple = {
        "ip": "10.0.0.1",
        "name": "my_socket",
        "port_no": 123,
        "tcp_profile": 1,
        "protocol": "tcp",
    }

    with pytest.raises(ValidationError) as e:
        tcp_example = SocketsTCP.model_validate(tcp_socket_exapmple)


def test_negative_tcp_socket():
    tcp_socket_exapmple = {
        "ip": "10.0.0.1",
        "name": "my_socket",
        "port_no": 123,
        "tcp_profile": {"udp_cork": False},
        "protocol": "tcp",
    }

    with pytest.raises(ValidationError) as e:
        tcp_example = SocketsTCP.model_validate(tcp_socket_exapmple)


def test_negative_udp_socket():
    udp_socket_example = {
        "ip": "10.0.0.1",
        "name": "my_socket",
        "port_no": 123,
        "tcp_options": {"no_delay": True, "keep_alive": 15},
        "protocol": "udp",
    }

    with pytest.raises(ValidationError) as e:
        udp_example = SocketsUDP.model_validate(udp_socket_example)
