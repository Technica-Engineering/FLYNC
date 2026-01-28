"""
Common Validators are validation methods that are used throughout \
the whole FLYNC model.
The Validators either raise ValueErrors or AnnotationErrors as \
pydantic usage proposes.
"""

from ipaddress import IPv4Address, IPv6Address
from typing import Any, Iterable

import flync.core.utils.base_utils as utils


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
    input: IPv4Address | IPv6Address | str,
) -> Any:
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


def validate_multicast_list_only_ip(input_list: list):
    """Custom Validator for a list of Multicast IP addresses.
    Raises:
        ValueError:
            Any of the addresses in the list is not an IP multicast address.
    """
    for value in input_list:
        validate_ip_multicast(value)
    return input_list


def validate_multicast_list(input_list: list):
    """Custom Validator for a list of Multicast MAC or IP addresses.
    Raises:
        ValueError:
            Any of the addresses in the list is not a multicast address.
    """
    for value in input_list:
        validate_any_multicast_address(value)
    return input_list


def validate_list_items_unique(
    input_list: list, list_label: str = None
) -> list:
    """Custom Validator for a list of items where every item should be unique.

    Args:
        input_list (list): List of items
        list_label(str): Add an optional label to the error message.

    Raises:
        ValueError: List contains duplicates.

    Returns:
        list: Input is handed over.
    """
    dupes = []
    if list_label:
        msg = f"Duplicates found in {list_label}:"
    else:
        msg = "Duplicates found:"

    if len(set(input_list)) != len(input_list):
        dupes = utils.get_duplicates_in_list(input_list)
        raise ValueError(msg + str(dupes))
    return input_list


def validate_cbs_idleslopes_fit_portspeed(
    traffic_classes: list, port_speed: int
):
    """Custom Validator for a list of Traffic Classes to check conformity \
        to MII/MDI speed.

    Args:
        traffic_classes (list): List of element type TrafficClass
        port_speed (int): MII or MDI speed of the port.

    Raises:
        ValueError: Traffic Classes must be validated against MII/MDI speed.
                    Therefore the variable port_speed must be > 0.
        ValueError: The sum of idleslopes of all shapers on one port
                    must be equal or lower than the port speed.

    Returns:
        list: Return list of traffic classes as received.
    """
    if not traffic_classes:
        return
    if not port_speed:
        raise ValueError(
            "Cannot validate Traffic Classes! "
            "No port speed defined. Make sure to configure MII or MDI."
        )

    sum_idleslopes = 0

    for tr_class in traffic_classes:
        if (
            tr_class.selection_mechanisms
            and tr_class.selection_mechanisms.type == "cbs"
        ):
            sum_idleslopes += tr_class.selection_mechanisms.idleslope

    if sum_idleslopes > port_speed * 1000:
        raise ValueError(
            (
                "The sum of idleslopes of all shapers on one port"
                + " cannot be higher than the link speed!"
            )
        )


def validate_elements_in(
    subset: Iterable[Any], superset: Iterable[Any], msg: str = None
) -> Iterable[Any]:
    """Custom Validator that checks if every element in `subset` \
    appears at least once in `superset`.
    E.g. Validate if port_name is in switch_port_names.

    Args:
        subset (Iterable[Any]): Subset where elements are expected \
            to be in superset.
        superset (Iterable[Any]): Reference set.

    Returns:
        Iterable[Any]: Return subset as received.
    """
    if msg:
        msg += " "
    if not all(elem in set(superset) for elem in subset):
        disallowed = set(subset) - set(superset)
        raise ValueError(f"{msg}Invalid values: {sorted(disallowed)}.")
