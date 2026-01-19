from ipaddress import IPv4Address, IPv6Address
from typing import Any

import utils.base_utils as utils


def validate_mac_unicast(input: str) -> str:
    """Custom Validator for Unicast MAC addresses.

    Args:
        input (str): MAC address to validate

    Raises:
        ValueError:
            Input is not a Unicast address based on the expected format.

    Returns:
       Any: Input is handed over.
    """
    is_unicast, msg = utils.is_mac_unicast(input)
    if not is_unicast:
        raise ValueError(msg)
    return input


def validate_mac_multicast(input: str) -> Any:
    """Custom Validator for Multicast MAC addresses.

    Args:
        input (str): MAC address to validate

    Raises:
        ValueError:
            Input is not a Multicast address based on the expected format.

    Returns:
       Any: Input is handed over.
    """
    is_multicast, msg = utils.is_mac_multicast(input)
    if not is_multicast:
        raise ValueError(msg)
    return input


def validate_ip_multicast(input: IPv4Address | IPv6Address) -> Any:
    """Custom Validator for Multicast IP addresses.

    Args:
        input (IPv4Address | IPv6Address): IP address to validate

    Raises:
        ValueError:
            Input is not a Multicast address based on the expected format.

    Returns:
       Any: Input is handed over.
    """
    is_multicast, msg = utils.is_ip_multicast(input)
    if not is_multicast:
        raise ValueError(msg)
    return input


def validate_any_multicast_address(
        input: IPv4Address | IPv6Address | str) -> Any:
    """Custom Validator for Multicast MAC or IP addresses.
    Raises:
        ValueError: The address is not a multicast address.
    """
    is_ip, _ = utils.is_ip_address(input)
    is_mac, _ = utils.is_mac_address(input)
    if is_ip:
        validate_ip_multicast(input)
    if is_mac:
        validate_mac_multicast(input)
    return input


def validate_multicast_list_only_ip(val_list):
    """Custom Validator for a list of Multicast IP addresses.
    Raises:
        ValueError:
            Any of the addresses in the list is not an IP multicast address.
    """
    for value in val_list:
        validate_ip_multicast(value)
    return val_list


def validate_multicast_list(val_list):
    """Custom Validator for a list of Multicast MAC or IP addresses.
    Raises:
        ValueError:
            Any of the addresses in the list is not a multicast address.
    """
    for value in val_list:
        validate_any_multicast_address(value)
    return val_list
