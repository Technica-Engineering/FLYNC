import re
import typing
from ipaddress import IPv4Address, IPv6Address
from typing import List, Literal, Optional, Union

import pydantic
from pydantic import field_validator

from flync.core.base_models.base_model import (
    FlyncBaseModel,
    register_flync_model,
)
from flync.model.datatypes.ipaddress import Ipv4AddressEntry, Ipv6AddressEntry
from flync.model.datatypes.macaddress import MacAddressEntry
from flync.model.datatypes.value_range import ValueRange


class AtsInstance(FlyncBaseModel):
    """
    Defines an ATS (Asynchronous Traffic Shaping) instance configuration
    for an ingress stream. ATS shaping is applied on egress when an
    :class:`AtsShaper` is configured.

    Parameters
    ----------
    committed_information_rate : int
        Guaranteed data rate in kilobits per second (kbps).

    committed_burst_size : int
        Maximum burst size allowed within the committed rate
        in kilobytes (kB).

    max_residence_time : int
        Maximum time a frame can reside within the switch
        in microseconds (µs).
    """

    committed_information_rate: int = pydantic.Field(..., ge=0)
    committed_burst_size: int = pydantic.Field(..., ge=0)
    max_residence_time: int = pydantic.Field(..., ge=0)


class AtsShaper(FlyncBaseModel):
    """
    Specifies a shaper using the ATS (Asynchronous Traffic Shaping)
    mechanism.

    This shaper applies to a specific stream ATS instance configured on
    an :class:`AtsInstance`.

    Parameters
    ----------
    type : Literal["ats"]
        Literal identifier specifying the shaper type.
        Fixed to "ats" for schema identification.
    """

    type: typing.Literal["ats"] = pydantic.Field(default="ats")


class CbsShaper(FlyncBaseModel):
    """
    Credit-Based Shaper (CBS) configuration model.

    This class represents the configuration for a CBS traffic shaping
    mechanism, which manages bandwidth allocation and latency for
    time-sensitive networking (TSN) streams. CBS uses a credit-based
    algorithm to control frame transmission rates.

    Parameters
    ----------
    type : Literal["cbs"]
        Literal identifier specifying the shaper type.
        Fixed to "cbs" for schema identification.

    idleslope : int
        The rate at which credits accumulate when the stream is not
        transmitting. Determines bandwidth allocation.
        Value specified in kilobits per second (kbps).
        Must be between 0 and 1000000.
    """

    type: typing.Literal["cbs"] = pydantic.Field(default="cbs")
    idleslope: int = pydantic.Field(..., ge=0, le=1000000)


class SingleRateTwoColorMarker(FlyncBaseModel):
    """
    Policer model implementing a single-rate, two-color marker.

    This model marks traffic based on a single committed rate (CIR),
    with two traffic colors: conforming and exceeding.
    It does not support excess information rate (EIR) and operates
    without coupling.

    Parameters
    ----------
    type : Literal["single_rate_two_color"]
        Literal identifier specifying the policer type.
        Fixed to "single_rate_two_color" for schema identification.

    cir : int
        Committed Information Rate in kilobits per second (kbps).
        Must be greater than 0.

    cbs : int
        Committed Burst Size in kilobytes (kB).
        Must be greater than 0.

    eir : Literal[0]
        Excess Information Rate.
        Fixed at 0 for this model.

    ebs : int
        Excess Burst Size in kilobytes (kB).
        Must be greater than or equal to 0.

    coupling : Literal[False]
        Coupling flag.
        Disabled for the two-color model.
    """

    type: typing.Literal["single_rate_two_color"] = pydantic.Field(
        default="single_rate_two_color"
    )
    cir: int = pydantic.Field(..., gt=0)
    cbs: int = pydantic.Field(..., gt=0)
    eir: typing.Literal[0] = pydantic.Field(0)
    ebs: int = pydantic.Field(..., ge=0)
    coupling: typing.Literal[False] = pydantic.Field(False)


class SingleRateThreeColorMarker(FlyncBaseModel):
    """
    Policer model implementing a single-rate, three-color marker.

    This model uses a single committed rate (CIR) and marks packets as
    conforming, exceeding, or violating based on bucket fill levels.
    Coupling is enabled to allow the excess bucket to draw from the
    committed bucket.

    Parameters
    ----------
    type : Literal["single_rate_three_color"]
        Literal identifier specifying the policer type.
        Fixed to "single_rate_three_color" for schema identification.

    cir : int
        Committed Information Rate in kilobits per second (kbps).
        Must be greater than 0.

    cbs : int
        Committed Burst Size in kilobytes (kB).
        Must be greater than 0.

    eir : Literal[0]
        Excess Information Rate.
        Fixed at 0 for this model.

    ebs : int
        Excess Burst Size in kilobytes (kB).
        Must be greater than 0.

    coupling : Literal[True]
        Coupling flag.
        Enabled for three-color behavior.
    """

    type: typing.Literal["single_rate_three_color"] = pydantic.Field(
        default="single_rate_three_color"
    )
    cir: int = pydantic.Field(..., gt=0)
    cbs: int = pydantic.Field(..., gt=0)
    eir: typing.Literal[0] = pydantic.Field(0)
    ebs: int = pydantic.Field(..., gt=0)
    coupling: typing.Literal[True] = pydantic.Field(True)


class DoubleRateThreeColorMarker(FlyncBaseModel):
    """
    Policer model implementing a double-rate, three-color marker.

    This model supports both committed and excess information rates
    (CIR and EIR) and marks traffic with three colors:
    conforming, exceeding, and violating.
    Coupling behavior is configurable.

    Parameters
    ----------
    type : Literal["double_rate_three_color"]
        Literal identifier specifying the policer type.
        Fixed to "double_rate_three_color" for schema identification.

    cir : int
        Committed Information Rate in kilobits per second (kbps).
        Must be greater than 0.

    cbs : int
        Committed Burst Size in kilobytes (kB).
        Must be greater than 0.

    eir : int
        Excess Information Rate in kilobits per second (kbps).
        Must be greater than 0.

    ebs : int
        Excess Burst Size in kilobytes (kB).
        Must be greater than 0.

    coupling : bool
        Coupling flag.
        Determines whether the excess bucket draws from the committed
        bucket.
    """

    type: typing.Literal["double_rate_three_color"] = pydantic.Field(
        default="double_rate_three_color"
    )
    cir: int = pydantic.Field(..., gt=0)
    cbs: int = pydantic.Field(..., gt=0)
    eir: int = pydantic.Field(..., gt=0)
    ebs: int = pydantic.Field(..., gt=0)
    coupling: bool = pydantic.Field(default=True)


class FrameFilter(FlyncBaseModel):
    """
    Defines filtering rules for frames based on MAC/IP addresses, VLAN,
    and transport protocol ports.

    Parameters
    ----------
    src_mac : str or :class:`~flync.model.datatypes.macaddress.MacAddressEntry` \
    or list of  \
    (str | :class:`~flync.model.datatypes.macaddress.MacAddressEntry`), optional
        Source MAC address(es) to filter by.
        Acceptable formats are ``xx:xx:xx:xx:xx:xx`` or
        ``xx-xx-xx-xx-xx-xx`` (hexadecimal). Must be unicast.

    dst_mac : str or :class:`~flync.model.datatypes.macaddress.MacAddressEntry` \
    or list of \
    (str | :class:`~flync.model.datatypes.macaddress.MacAddressEntry`), optional
        Destination MAC address(es) to filter by.
        Same format rules as ``src_mac``.

    vlan_tagged : bool, optional
        Whether the frame has a 802.1Q VLAN tag.

    vlanid : int or :class:`~flync.model.datatypes.value_range.ValueRange` or \
    list of \
    (int | :class:`~flync.model.datatypes.value_range.ValueRange`), optional
        VLAN Identifier(s) to match.
        Integer values must be in the range 0-4095.
        ``ValueRange`` can specify an inclusive interval.

    pcp : int or list of int, optional
        Priority Code Point (IEEE 802.1p traffic class). Values 0-7.

    src_ipv4 : :class:`~flync.model.datatypes.ipaddress.Ipv4AddressEntry` or \
    :class:`IPv4Address` or list of \
    (:class:`~flync.model.datatypes.ipaddress.Ipv4AddressEntry` | \
    :class:`IPv4Address`), optional
        Source IPv4 address(es) to filter by.

    dst_ipv4 : :class:`~flync.model.datatypes.ipaddress.Ipv4AddressEntry` or \
    :class:`IPv4Address` or list of \
    (:class:`~flync.model.datatypes.ipaddress.Ipv4AddressEntry` | \
    :class:`IPv4Address`), optional
        Destination IPv4 address(es) to filter by.

    src_ipv6 : :class:`~flync.model.datatypes.ipaddress.Ipv6AddressEntry` or \
    :class:`IPv6Address` or list of \
    (:class:`~flync.model.datatypes.ipaddress.Ipv6AddressEntry` | \
    :class:`IPv6Address`), optional
        Source IPv6 address(es) to filter by.

    dst_ipv6 : :class:`~flync.model.datatypes.ipaddress.Ipv6AddressEntry` or \
    :class:`IPv6Address` or list of \
    (:class:`~flync.model.datatypes.ipaddress.Ipv6AddressEntry` | \
    :class:`IPv6Address`), optional
        Destination IPv6 address(es) to filter by.

    protocol : Literal["tcp", "udp"], optional
        Transport protocol to filter by.

    src_port : int or :class:`~flync.model.datatypes.value_range.ValueRange` \
    or list of \
    (int | :class:`~flync.model.datatypes.value_range.ValueRange`), optional
        Source transport layer port(s). Integers must be > 0.

    dst_port : int or :class:`~flync.model.datatypes.value_range.ValueRange` \
    or list of \
    (int | :class:`~flync.model.datatypes.value_range.ValueRange`), optional
        Destination transport layer port(s). Integers must be > 0.
    """

    model_config = {"extra": "forbid"}
    src_mac: Optional[
        Union[str, MacAddressEntry, List[Union[str, MacAddressEntry]]]
    ] = pydantic.Field(default=None)
    dst_mac: Optional[
        Union[str, MacAddressEntry, List[Union[str, MacAddressEntry]]]
    ] = pydantic.Field(default=None)
    vlan_tagged: Optional[bool] = pydantic.Field(default=None)
    vlanid: Optional[Union[int, ValueRange, List[Union[int, ValueRange]]]] = (
        pydantic.Field(default=None, ge=0, le=4095)
    )
    pcp: Optional[Union[int, List[int]]] = pydantic.Field(
        default=None, ge=0, le=7
    )
    src_ipv4: Optional[
        Union[
            Ipv4AddressEntry,
            IPv4Address,
            List[Union[Ipv4AddressEntry, IPv4Address]],
        ]
    ] = pydantic.Field(default=None)
    dst_ipv4: Optional[
        Union[
            Ipv4AddressEntry,
            IPv4Address,
            List[Union[Ipv4AddressEntry, IPv4Address]],
        ]
    ] = pydantic.Field(default=None)
    src_ipv6: Optional[
        Union[
            Ipv6AddressEntry,
            IPv6Address,
            List[Union[Ipv6AddressEntry, IPv6Address]],
        ]
    ] = pydantic.Field(default=None)
    dst_ipv6: Optional[
        Union[
            Ipv6AddressEntry,
            IPv6Address,
            List[Union[Ipv6AddressEntry, IPv6Address]],
        ]
    ] = pydantic.Field(default=None)
    protocol: Optional[Union[Literal["tcp", "udp"]]] = pydantic.Field(
        default=None
    )
    src_port: Optional[
        Union[int, ValueRange, List[Union[int, ValueRange]]]
    ] = pydantic.Field(default=None)
    dst_port: Optional[
        Union[int, ValueRange, List[Union[int, ValueRange]]]
    ] = pydantic.Field(default=None)

    def mac_validator(value):
        mac_pattern = re.compile(r"^([0-9a-fA-F]{2}[:\-]){5}[0-9a-fA-F]{2}$")
        if not mac_pattern.match(value):
            raise ValueError(
                "Invalid MAC address format."
                "It should be xx:xx:xx:xx:xx:xx or xx-xx-xx-xx-xx-xx."
            )
        # Check if the MAC address is unicast
        # (first byte's least significant bit should be 0)
        mac_bytes = value.replace(":", "").replace(
            "-", ""
        )  # Remove separators
        # Convert the first byte to an integer
        first_byte = int(mac_bytes[:2], 16)

        # If the least significant bit is 1, it's multicast
        if first_byte & 1 != 0:
            raise ValueError(
                "MAC address must be unicast."
                "The first byte's least significant bit should be 0."
            )
        return True

    @field_validator("src_mac", "dst_mac", mode="after")
    @classmethod
    def validate_mac_address(cls, value):
        # Check if MAC address matches the format
        # (xx:xx:xx:xx:xx:xx or xx-xx-xx-xx-xx-xx)
        print(value, "value zaha")
        if isinstance(value, str):
            cls.mac_validator(value)
        elif isinstance(value, MacAddressEntry):
            print("yaha")
            cls.mac_validator(value.address)
        elif isinstance(value, list):
            for v in value:
                if isinstance(v, str):
                    cls.mac_validator(v)
                elif isinstance(v, MacAddressEntry):
                    print("yaha")
                    cls.mac_validator(v.address)

        return value

    @field_validator("src_port", "dst_port", mode="after")
    @classmethod
    def validate_port_assignment(cls, value):
        if type(value) == ValueRange:
            if value.from_value <= 0 or value.to_value <= 0:
                raise ValueError(
                    "Transport protocol port must be greater than 0."
                )
        if type(value) == int:
            if value <= 0:
                raise ValueError(
                    "Transport protocol port must be greater than 0."
                )
        return value


@register_flync_model(
    pattern="*ecus/*", multiple=True, yaml_key="ingress_streams"
)
class Stream(FlyncBaseModel):
    """
    Represents an IEEE 802.1Qci stream with optional traffic policing,
    and filtering.

    Parameters
    ----------
    name : str
        Unique name of the stream.

    stream_identification : list of :class:`FrameFilter`
        List of filters used to identify stream traffic.

    drop_at_ingress : bool, optional
        Whether to drop traffic at ingress. Default is False.

    max_sdu_size : int, optional
        Maximum size of the Service Data Unit in bytes.
        Default is 1522 bytes.

    policer : :class:`SingleRateTwoColorMarker`, \
    :class:`SingleRateThreeColorMarker`, \
    or :class:`DoubleRateThreeColorMarker`, optional
        Optional traffic policer configuration for this stream.
        Determines how traffic is metered or marked.
        The correct subclass is selected based on the `type` discriminator.

    ipv : int, optional
        Internal Priority Value (0-7) assigned to the stream, if used.

    ats : :class:`AtsInstance`, optional
        Optional Asynchronous Traffic Shaping configuration for ingress 
        streams.
    """

    name: str = pydantic.Field()
    stream_identification: List[FrameFilter] = pydantic.Field([])
    drop_at_ingress: bool = pydantic.Field(default=False)
    max_sdu_size: int = pydantic.Field(default=1522, ge=0)
    policer: Optional[
        Union[
            SingleRateTwoColorMarker,
            SingleRateThreeColorMarker,
            DoubleRateThreeColorMarker,
        ]
    ] = pydantic.Field(discriminator="type")
    ipv: Optional[int] = pydantic.Field(default=None, ge=0, le=7)
    ats: Optional[AtsInstance] = pydantic.Field(default=None)


@register_flync_model(
    pattern="*ecus/*", multiple=True, yaml_key="traffic_classes"
)
class TrafficClass(FlyncBaseModel):
    """
    Defines a traffic class for prioritizing and shaping traffic on 
    device egress queues.

    Parameters
    ----------
    name : str
        Name or description of the traffic class.

    priority : int
        Traffic Class priority value.
        Valid range: 0-7.

    frame_priority_values : list of int, optional
        Mapped priority values from Ethernet frames (PCP values).
        Valid range for each entry: 0-7.
        Default is an empty list.

    internal_priority_values : list of int, optional
        Mapped internal switch priority values (IPV).
        Valid range for each entry: 0-7.
        Default is an empty list.

    selection_mechanisms : :class:`CbsShaper` or :class:`AtsShaper`, \
    optional
        Optional shaping mechanism applied to the traffic class.
        Can be a CBS (Credit-Based Shaper) or ATS 
        (Asynchronous Traffic Shaper) instance. 
        The correct subclass is selected using the `type` discriminator.
    """

    name: str
    priority: int = pydantic.Field(..., ge=0, le=7)
    frame_priority_values: Optional[List[int]] = pydantic.Field([])
    internal_priority_values: Optional[List[int]] = pydantic.Field([])
    selection_mechanisms: Optional[Union[CbsShaper, AtsShaper]] = (
        pydantic.Field(discriminator="type")
    )

    @field_validator(
        "frame_priority_values", "internal_priority_values", mode="after"
    )
    def validate_numbers(cls, v):
        if v:
            for num in v:
                if not 0 <= num <= 7:
                    raise ValueError(
                        f"All values must be between 0 and 7. Found: {num}"
                    )
        return v

    @field_validator("internal_priority_values", mode="after")
    def validate_at_least_one_list(
        cls,
        internal_priority_values: Optional[List[int]],
        values: dict,  # Contains previously validated fields
    ) -> Optional[List[int]]:
        frame_priority_values = values.data.get("frame_priority_values")

        # Check if both are None or empty lists
        if (
            frame_priority_values is None or len(frame_priority_values) == 0
        ) and (
            internal_priority_values is None
            or len(internal_priority_values) == 0
        ):
            raise ValueError(
                "At least one of frame_priority_values or "
                "internal_priority_values must be provided and non-empty"
            )
        return internal_priority_values


class HTBFilter(FrameFilter):
    """
    Defines a filter for HTB (Hierarchical Token Bucket) child
    classes.

    Parameters
    ----------
    prio : int
        Priority of the filter.
    """

    prio: int = pydantic.Field()


class ChildClass(FlyncBaseModel):
    """
    Defines a child class for HTB (Hierarchical Token Bucket).

    Parameters
    ----------
    classid : int
        Unique identifier for the child class.

    rate : int
        Minimum guaranteed bandwidth for this child class in Mbps.

    ceil : int
        Maximum bandwidth this class can consume if leftover \
        capacity is available (in Mbps).

    filter : list of :class:`HTBFilter`, optional
        List of filters applied to identify traffic belonging to this 
        class.

    child_classes : list of :class:`ChildClass`, optional
        Nested child classes under this HTB class.
    """

    classid: int = pydantic.Field()
    rate: int = pydantic.Field()
    ceil: int = pydantic.Field()
    filter: Optional[List[HTBFilter]] = pydantic.Field(default=[])
    child_classes: Optional[List["ChildClass"]] = pydantic.Field(default=[])


@register_flync_model(pattern="*ecus/*", multiple=True, yaml_key="htb")
class HtbInstance(FlyncBaseModel):
    """
    Defines an HTB (Hierarchical Token Bucket) instance for traffic shaping
    and class-based bandwidth management.

    Parameters
    ----------
    root_id : str
        Identifier for the root of the HTB hierarchy.
        Must follow the format `"number:"`.

    default_class : int, optional
        Default class ID to which traffic is assigned if it does not match
        any child class.

    child_classes : list of :class:`ChildClass`
        List of child classes under the HTB root, defining traffic
        priorities, guaranteed rates, ceilings, and filters.
    """

    root_id: str = pydantic.Field(..., pattern=r"^\d+:$")
    default_class: Optional[int] = pydantic.Field(default=None)
    child_classes: list[ChildClass] = pydantic.Field()

    @field_validator("root_id")
    @classmethod
    def must_start_with(cls, value):
        if not value.startswith("1:"):
            raise ValueError("path must start with '..'")
        return value

    def check_default(self, child_class, default, name, controller_name):
        if child_class.classid == default:
            if child_class.child_classes:
                raise ValueError(
                    f"Default class must be a leaf class in HTB comfig of "
                    f"{name} interface in controller{controller_name}"
                )
            return True
        exists = False
        if child_class.child_classes:

            for child in child_class.child_classes:
                if self.check_default(child, default, name, controller_name):
                    exists = True
        return exists

    def check_ceil_greater_than_rate(self, child, name, controller_name):
        if child.ceil < child.rate:
            raise ValueError(
                f"Incompatible HTB config.Ceil cannot be less than  rate. "
                f"Class {child.classid} of interface {name} in "
                f"controller {controller_name}"
            )
        else:
            if child.child_classes:
                for child_class in child.child_classes:
                    self.check_ceil_greater_than_rate(
                        child_class, name, controller_name
                    )
        return

    def check_all_classes_unique(
        self, child_classes, name, controller_name, names
    ):
        for child in child_classes:
            if child.classid in names:
                raise ValueError(
                    f"All classids must be unique, classid {child.classid} of "
                    f"interface {name} in controller {controller_name}"
                )
            else:
                names.append(child.classid)
                if child.child_classes:
                    self.check_all_classes_unique(
                        child.child_classes, name, controller_name, names
                    )
        return

    def check_rate_consistency(self, child_classes, name, controller_name):

        rate = 0
        for child in child_classes:
            if child.child_classes:
                rate_sum_child = self.check_rate_consistency(
                    child.child_classes, name, controller_name
                )
                if rate_sum_child > child.rate:
                    raise ValueError(
                        f"Incompatible HTB config. "
                        f"Sum of rate of child classes is greater than the "
                        f"rate of parent class. Class {child.classid} of "
                        f"interface {name} in controller {controller_name}"
                    )
            rate = rate + child.rate

        return rate

    def check_ceil_consistency(self, child_classes, name, controller_name):

        ceil = 0
        for child in child_classes:
            if child.child_classes:
                ceil_child = self.check_ceil_consistency(
                    child.child_classes, name, controller_name
                )
                if ceil_child > child.ceil:
                    raise ValueError(
                        f"Incompatible HTB config. Ceil of child class should "
                        f"be less than parent's class. Class {child.classid} "
                        f"of interface {name} in controller {controller_name}"
                    )
            ceil = max(ceil, child.ceil)
        return ceil

    def validate(self, name, controller_name):
        """
        Validate the HTB config
        """

        # Default class should exist if specified and must be a leaf class.

        if self.default_class is not None:
            default = self.default_class
            exists = False
            for child in self.child_classes:
                if self.check_default(child, default, name, controller_name):
                    exists = True
                    break
            if not exists:
                raise ValueError(
                    f"Default class {default} should exist in the HTB config "
                    f"of interface {name} in controller {controller_name}"
                )

        # Ceil must be greater than rate for every child class.

        for child in self.child_classes:
            self.check_ceil_greater_than_rate(child, name, controller_name)

        # Each classid must be unique
        self.check_all_classes_unique(
            self.child_classes, name, controller_name, []
        )

        # Check that sum of child's rate should be less than parent's rate

        self.check_rate_consistency(self.child_classes, name, controller_name)

        # Check if child's ceil is lower than parent's ceil

        self.check_ceil_consistency(self.child_classes, name, controller_name)
