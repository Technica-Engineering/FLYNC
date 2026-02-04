"""
Common Validators are validation methods that are used throughout \
the whole FLYNC model.
The Validators either raise ValueErrors or AnnotationErrors as \
pydantic usage proposes.
"""

from ipaddress import IPv4Address, IPv6Address
from typing import Any, Iterable, Optional

import flync.core.utils.base_utils as utils


def validate_mac_unicast(input: str) -> str:
    """Custom Validator for Unicast MAC addresses.

    Args:
        input (str): MAC address to validate.

    Raises:
        ValueError: Input is not a Unicast address based
        on the expected format.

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
        input (str): MAC address to validate.

    Raises:
        ValueError: Input is not a Multicast address based on the expected
        format.

    Returns:
        Any: Input is handed over.
    """
    is_multicast, msg = utils.is_mac_multicast(input)
    if not is_multicast:
        raise ValueError(msg)
    return input


def validate_ip_multicast(input: IPv4Address | IPv6Address | str) -> Any:
    """Custom Validator for Multicast IP addresses.

    Args:
        input (:class:`IPv4Address` | :class:`IPv6Address`): IP address
        to validate.

    Raises:
        ValueError: Input is not a Multicast address based on the
        expected format.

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

    Args:
        input (:class:`IPv4Address` | :class:`IPv6Address` | str):
        IP address or MAC Address to validate.

    Raises:
        ValueError: The address is not a multicast address.

    Returns:
        Any: Input is handed over.
    """
    is_ip, _ = utils.is_ip_address(input)
    if is_ip:
        validate_ip_multicast(input)
    if isinstance(input, str):
        is_mac, _ = utils.is_mac_address(input)
        if is_mac and isinstance(input, str):
            validate_mac_multicast(input)
    return input


def validate_multicast_list_only_ip(input_list: list):
    """Custom Validator for a list of Multicast IP addresses.

    Args:
        input_list (list): List of only Multicast IPs.

    Raises:
        ValueError: Any of the addresses in the list is not an
        IP multicast address.
    """
    for value in input_list:
        validate_ip_multicast(value)
    return input_list


def validate_multicast_list(input_list: list):
    """Custom Validator for a list of Multicast MAC or IP addresses.

    Args:
        input_list (list): List of Multicast IPs and MACs.

    Raises:
        ValueError: Any of the addresses in the list is not a
        multicast address.
    """
    for value in input_list:
        validate_any_multicast_address(value)
    return input_list


def validate_list_items_unique(
    input_list: list, list_label: Optional[str] = None
) -> list:
    """Custom Validator for a list of items where every item should be unique.

    Args:
        input_list (list): List of items.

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
        traffic_classes (list): List of element type `TrafficClass`.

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
    return traffic_classes


def validate_optional_mii_config_compatibility(comp1, comp2, id):
    """Custom validator for optional MII configuration
    compatibility between two components.

    Args:
        comp1 (object): First component that may contain a ``mii_config``
        attribute.

        comp2 (object): Second component that may contain a ``mii_config``
        attribute.

        id (Any): Identifier of the connection (used only in error messages).

    Raises:
        ValueError: One component has an MII config while the other does not.

        ValueError: Both components have an MII config but the *mode*
        values are identical. The modes must differ.

        ValueError: Both components have an MII config but the *speed*
        values are different.

        ValueError: Both components have an MII config but the *type*
        values are different.
    """
    mii_comp1 = comp1.mii_config
    mii_comp2 = comp2.mii_config
    # Look for wrong config variants: neither external nor internal PHYs
    # used
    if (mii_comp1 is None and mii_comp2 is not None) or (
        mii_comp1 is not None and mii_comp2 is None
    ):
        raise ValueError(
            f"Invalid MII config in connection {id}: "
            f"{comp1.name} ↔ {comp2.name} "
            f"(MII mismatch for PHY type). Both or None of "
            f"the components should have a MII config"
        )

    # External PHY is used for this connection
    if (mii_comp1 and mii_comp1 is not None) and (
        mii_comp2 and mii_comp2 is not None
    ):
        if mii_comp1.mode == mii_comp2.mode:
            raise ValueError(
                f"Incompatible MII Mode: {comp1.name} "
                f"({mii_comp1.mode}) ↔ {comp2.name}"
                f"({mii_comp2.mode})"
            )
        if mii_comp1.speed != mii_comp2.speed:
            raise ValueError(
                f"Incompatible MII Speed: {comp1.name} "
                f"({mii_comp1.speed}) ↔ {comp2.name}"
                f"({mii_comp2.speed})"
            )
        if mii_comp1.type != mii_comp2.type:
            raise ValueError(
                f"Incompatible MII Type: {comp1.name} "
                f"({mii_comp1.type}) ↔ {comp2.name}"
                f"({mii_comp2.type})"
            )


def validate_compulsory_mii_config_compatibility(comp1, comp2, id):
    """Validator that enforces a **mandatory** MII configuration
    on both components  and then checks optional compatibility.

    Args:
        comp1 (object): First component. Must have ``mii_config``.

        comp2 (object): Second component. Must have ``mii_config``.

        id (Any): Identifier of the connection (used only in error
        messages).

    Raises:
        ValueError: Either component is missing a required MII
        configuration.

        ValueError: Propagated from
        :func:`validate_optional_mii_config_compatibility`
        when the optional checks fail.
    """
    if comp1.mii_config is None or comp2.mii_config is None:
        raise ValueError(
            f"Invalid MII config in connection {id}: "
            f"{comp1.name} ↔ {comp2.name} "
            f"(MII configuration missing)."
        )
    validate_optional_mii_config_compatibility(comp1, comp2, id)


def validate_htb(comp, speed):
    """Validator that checks an HTB (Hierarchical Token Bucket) configuration
    against the physical link speed.

    Args:
        comp (object): Component that owns an ``htb`` attribute with
        ``child_classes``.

        speed (int): Link speed of the interface (same unit as the HTB rates).

    Raises:
        ValueError: The sum of the ``rate`` values of all child classes exceeds
        the provided ``speed``.
    """

    sum_child_rates = 0
    for child in comp.htb.child_classes:
        sum_child_rates = sum_child_rates + child.rate
    if sum_child_rates > speed:
        raise ValueError(
            f"Incompatible HTB config for {comp.name}"
            f"Sum of all child classes {sum_child_rates} rates "
            f"should be less than link speed {speed}"
        )


def validate_macsec(comp1, comp2, id):
    # Check if macsec_config is compatible
    """Validator for MACsec configuration compatibility between two components.

    Args:
        comp1 (object): First component: May contain a ``macsec_config``.

        comp2 (object): Second component: May contain a ``macsec_config``.

        id (Any): Identifier of the connection (used only in error messages).

    Raises:
        ValueError: One component has a MACsec config while the other does not.

        ValueError: MKA (Key Agreement) enabled state differs between the two
        components.

        ValueError: ``macsec_mode`` differs between the two components.
    """
    macsec1 = comp1.macsec_config
    macsec2 = comp2.macsec_config

    if (macsec1 and not macsec2) or (macsec2 and not macsec1):
        raise ValueError(
            f"Incomplete MACsec Config. Both {comp1.get_type()} "
            f"{comp1.name} and {comp2.get_type()} {comp2.name} "
            f"in connection {id} should have a macsec config"
        )
    if macsec1 and macsec2:
        if (not macsec1.mka_enabled and macsec2.mka_enabled) or (
            macsec1.mka_enabled and not macsec2.mka_enabled
        ):
            raise ValueError(
                f"MACsec should be enabled in both - "
                f"{comp1.get_type()} {comp1.name} and "
                f"{comp2.get_type()} {comp2.name} in connection {id} "
            )

        if macsec1.macsec_mode != macsec2.macsec_mode:
            raise ValueError(
                f"Both {comp1.get_type()} {comp1.name} and {comp2.get_type()} "
                f"{comp2.name} should have the same macsec_mode. "
                f"in connection {id} "
            )


def validate_gptp(comp1, comp2, id):
    """Validator that checks gPTP (generic Precision Time Protocol)
    configuration compatibility between two components.

    Args:
        comp1 (object): First component. May contain a ``ptp_config``.

        comp2 (object): Second component. May contain a ``ptp_config``.

        id (Any): Identifier of the connection (used only in error messages).

    Raises:
        ValueError: PTP configuration present on one side only.

        ValueError: Mismatch of the ``cmlds_linkport_enabled`` flag between
        the two components.

        ValueError: Propagated from :func:`validate_gptp_domains` when domain
        level checks fail.
    """
    ptp1 = comp1.ptp_config
    ptp2 = comp2.ptp_config

    if (ptp1 and ptp2 is None) or (ptp2 and ptp1 is None):
        raise ValueError(
            f"Incompatible PTP config. PTP config not present in "
            f"either {comp1.get_type()} {comp1.name} or {comp2.get_type()} "
            f"{comp2.name} in connection {id} "
        )

    if ptp1 and ptp2:

        validate_gptp_domains(comp1, comp2, ptp1, ptp2, id)
        validate_gptp_domains(comp2, comp1, ptp2, ptp1, id)

        if ptp1.cmlds_linkport_enabled != ptp2.cmlds_linkport_enabled:
            raise ValueError(
                f"CMLDS mismatch: {comp1.get_type()} {comp1.name} has "
                f"cmlds_linkport_enabled="
                f"{ptp1.cmlds_linkport_enabled}, but "
                f"{comp2.get_type()} {comp2.name} has "
                f"{ptp2.cmlds_linkport_enabled}"
            )


def validate_gptp_domains(comp1, comp2, ptp1, ptp2, id):
    """Helper that validates matching PTP domains and sync-config types between
    two components.

    Args:
        comp1 (object): First component (source of ``ptp1``).

        comp2 (object): Second component (source of ``ptp2``).

        ptp1 (object): ``ptp_config`` of ``comp1``.

        ptp2 (object): ``ptp_config`` of ``comp2``.

        id (Any): Identifier of the connection (used only in error messages).

    Raises:
        ValueError: A domain present in ``ptp1`` is missing in ``ptp2``.

        ValueError: The ``sync_config.type`` of a matching domain is identical
        on both sides (they must differ for a valid configuration).
    """
    for ptp_port_iface in ptp1.ptp_ports:
        domain = ptp_port_iface.domain_id
        ptp_port_iface2 = next(
            (p for p in ptp2.ptp_ports if p.domain_id == domain),
            None,
        )
        if ptp_port_iface2 is None:
            raise ValueError(
                f"Incompatible PTP Config: Domain {domain} "
                f"not present in {comp2.get_type()} {comp2.name}"
                f" in connection {id}"
            )
        if ptp_port_iface.sync_config.type == ptp_port_iface2.sync_config.type:
            raise ValueError(
                f"Incompatible PTP Config: Domain ID {domain} "
                f"in {comp1.get_type()} {comp1.name} and "
                f"{comp2.get_type()} {comp2.name} in connection {id}"
            )


def validate_elements_in(
    subset: Iterable[Any], superset: Iterable[Any], msg: Optional[str] = None
):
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


def check_prio_unique(traffic_classes):
    """
    Check if the traffic class prios are unique across
    various traffic classes in a controller interface or switch.
    """
    traffic_class_prios = []
    for traffic_class in traffic_classes:
        if traffic_class.priority not in traffic_class_prios:
            traffic_class_prios.append(traffic_class.priority)
        else:
            raise ValueError(
                "Traffic class priority is not unique in controller"
                " or switch."
            )


def check_pcps_different(traffic_classes):
    """
    Check if the PCPs are different across traffic classes.
    """
    pcp_list = []
    for traffic_class in traffic_classes:
        if traffic_class.frame_priority_values is not None:
            for pcp in traffic_class.frame_priority_values:
                if pcp in pcp_list:
                    raise ValueError(
                        f"The pcp value {pcp} is not unique for two "
                        f"different traffic classes in controller interface"
                        f"or switch port"
                    )
            pcp_list.extend(traffic_class.frame_priority_values)


def check_ipvs_unique(traffic_classes):
    """
    Check if ipvs across traffic classes are unique
    """
    ipv_list = []
    for traffic_class in traffic_classes:
        if traffic_class.internal_priority_values is not None:
            for ipv in traffic_class.internal_priority_values:
                if ipv in ipv_list:
                    raise ValueError(
                        f"The ipv value {ipv} is not unique for two"
                        f" different traffic classes in controller interface."
                        f" or switch port"
                    )
            ipv_list.extend(traffic_class.internal_priority_values)


def validate_traffic_classes(traffic_classes):
    """
    Validate the traffic classes in a controller
    interface and switch to find out if a pcp,
    ipv or traffic class prio is reused or nor

    """
    # Check if priorities of traffic classes are unique
    check_prio_unique(traffic_classes)
    # Check that same pcps are not assigned to two different traffic classes
    check_pcps_different(traffic_classes)
    # Check that same ipvs are not assigned to two different traffic classes
    check_ipvs_unique(traffic_classes)
    return traffic_classes
