import pydantic
from pydantic import model_validator
from flync.base_model import FlyncBaseModel
from ipaddress import IPv4Address, IPv6Address
from typing import List, Optional, Union, Dict
import typing


class Ipv4AddressEntry(FlyncBaseModel):
    """
    Represents an IPv4 address entry for a network interface.

    Parameters:
        - address (:class:`IPv4Address`): The IPv4 address.
        - ipv4netmask (:class:`IPv4Address`): The subnet mask in IPv4 format.
    """

    model_config = {"extra": "forbid"}
    address: IPv4Address = pydantic.Field()
    ipv4netmask: IPv4Address = pydantic.Field()
    


class Ipv6AddressEntry(FlyncBaseModel):
    """
    Represents an IPv6 address entry for a network interface.

    Parameters:
        - address (:class:`IPv6Address`): The IPv6 address.
        - ipv6prefix (int): The prefix length (0-128).
    """

    model_config = {"extra": "forbid"}
    address: IPv6Address = pydantic.Field()
    ipv6prefix: int = pydantic.Field(..., ge=0, le=128)
    
