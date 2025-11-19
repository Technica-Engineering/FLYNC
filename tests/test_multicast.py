import pytest

from pydantic import ValidationError
from flync.flync_4_ecu.switch import MulticastGroup


def test_positive_multicast_group_ipv4():
    m_cast1 = {"address": "224.0.0.1", "ports": ["port1", "port2"]}
    m_cast1 = MulticastGroup.model_validate(m_cast1)
    assert isinstance(m_cast1, MulticastGroup)


def test_negative_multicast_group_ipv4():
    m_cast1 = {"address": "10.0.0.1", "ports": ["port1", "port2"]}
    with pytest.raises(ValidationError) as e:
        m_cast1 = MulticastGroup.model_validate(m_cast1)


def test_positive_multicast_group_ipv6():
    m_cast1 = {"address": "ff02::1", "ports": ["port1", "port2"]}
    m_cast1 = MulticastGroup.model_validate(m_cast1)
    assert isinstance(m_cast1, MulticastGroup)


def test_negative_multicast_group_ipv6():
    m_cast1 = {
        "address": "2001:0db8:85a3:0000:0000:8a2e:0370:7334",
        "ports": ["port1", "port2"],
    }
    with pytest.raises(ValidationError) as e:
        m_cast1 = MulticastGroup.model_validate(m_cast1)


def test_positive_multicast_group_mac():
    m_cast1 = {"address": "01:00:5E:00:00:00", "ports": ["port1", "port2"]}
    m_cast1 = MulticastGroup.model_validate(m_cast1)
    assert isinstance(m_cast1, MulticastGroup)


def test_negative_multicast_group_mac():
    m_cast1 = {"address": "00:00:5E:00:00:00", "ports": ["port1", "port2"]}
    with pytest.raises(ValidationError) as e:
        m_cast1 = MulticastGroup.model_validate(m_cast1)
