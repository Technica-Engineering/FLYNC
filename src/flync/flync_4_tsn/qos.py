from pydantic import BaseModel, field_validator, Field, ConfigDict, PrivateAttr
import typing
import logging
from typing import List, Optional, Union, Literal, ClassVar, Dict
import pydantic
from flync.base_model import FlyncBaseModel
import re
from ipaddress import IPv4Address, IPv6Address

# BASE CLASSES FOR IEEE802.1Q QoS CONFIG
class AtsInstance(FlyncBaseModel):
    """
    Defines an ATS (Asynchronous Traffic Shaping) instance configuration for an ingress stream. ATS Shaping will take place on egress, when :class:`AtsShaper` configured.

    Parameters:
        - committed_information_rate (int): Guaranteed data rate in kilobits per second (kbps).
        - committed_burst_size (int): Maximum burst size allowed within the committed rate in kilobytes (kB).
        - max_residence_time (int): Maximum time a frame can reside within the switch in microseconds (us).
    """
    committed_information_rate: int = pydantic.Field(..., ge=0)
    committed_burst_size: int = pydantic.Field(..., ge=0)
    max_residence_time: int = pydantic.Field(..., ge=0)

class AtsShaper(FlyncBaseModel):
    """
    Specifies a shaper using ATS (Asynchronous Traffic Shaping) mechanism. This shaper will apply for a specific stream ATS instance configured on an :class:`AtsInstance`.

    """
    type: typing.Literal["ats"] = pydantic.Field(default="ats")

class CbsShaper(FlyncBaseModel):
    """
    Credit-Based Shaper (CBS) configuration model.

    This class represents the configuration for a CBS traffic shaping mechanism,
    which is used to manage bandwidth allocation and latency for
    time-sensitive networking (TSN) streams. CBS uses a credit-based algorithm
    to control frame transmission rates.

    Parameters:
        - idleslope (int): The rate at which credits accumulate
            when the stream is not transmitting. Determines bandwidth allocation.
            Value specified in kilobits per second (kbps). Must be between 0 and 1000000.
        - hilimit (int): Maximum credit value before transmission is paused.
            Value specified in kilobytes (kB). Must be positive.
        - lolimit (int): Minimum credit threshold to resume transmission.
            Value specified in kilobytes (kB). Must be negative.
    """
    type: typing.Literal["cbs"] = pydantic.Field(default="cbs")
    idleslope: int = pydantic.Field(..., ge=0, le=1000000000)
    hilimit: int = pydantic.Field(..., ge=0, le=1000000000)
    lolimit: int = pydantic.Field(..., ge=-1000000000, le=0)

        
class FrameFilter(FlyncBaseModel):
    """
    Defines filtering rules for frames based on MAC/IP addresses, VLAN, and transport protocol ports.

    Parameters:
        - src_mac (str | None): Source MAC address to filter by. 
            Format: "xx:xx:xx:xx:xx:xx" or "xx-xx-xx-xx-xx-xx" (hexadecimal).
        
        - dst_mac (str | None): Destination MAC address to filter by. 
            Format: "xx:xx:xx:xx:xx:xx" or "xx-xx-xx-xx-xx-xx" (hexadecimal).

        - vlanid (int | None): VLAN Identifier. 
            Accepted values: 0 to 4095.

        - pcp (int | None): Priority Code Point (IEEE 802.1p traffic class). 
            Accepted values: 0 to 7.

        - src_ip (IPv4Address | IPv6Address | None): Source IP address to filter by. 
            Accepted types: IPv4 or IPv6.

        - dst_ip (IPv4Address | IPv6Address | None): Destination IP address to filter by. 
            Accepted types: IPv4 or IPv6.

        - src_port (int | None): Source transport layer port. 
            Accepted values: Integer >= 1 (e.g., TCP/UDP port number).

        - dst_port (int | None): Destination transport layer port. 
            Accepted values: Integer >= 1 (e.g., TCP/UDP port number).
    """
    src_mac: Optional[str] = pydantic.Field(default=None)
    dst_mac: Optional[str] = pydantic.Field(default=None)
    vlanid: Optional[int] = pydantic.Field(default=None, ge=0, le=4095)
    pcp: Optional[int] = pydantic.Field(default=None, ge=0, le=7)
    src_ip: Optional[Union[IPv4Address, IPv6Address]] = pydantic.Field(default=None)
    dst_ip: Optional[Union[IPv4Address, IPv6Address]] = pydantic.Field(default=None)
    protocol: Optional[Union[Literal["tcp", "udp"]]] = pydantic.Field(default=None)
    src_port: Optional[int] = pydantic.Field(default=None, ge=1)
    dst_port: Optional[int] = pydantic.Field(default=None, ge=1)

    @field_validator('src_mac', 'dst_mac', mode="after")
    @classmethod
    def validate_mac_address(cls, value):
        # Check if MAC address matches the format (xx:xx:xx:xx:xx:xx or xx-xx-xx-xx-xx-xx)
        mac_pattern = re.compile(r'^([0-9a-fA-F]{2}[:\-]){5}[0-9a-fA-F]{2}$')
        if not mac_pattern.match(value):
            raise ValueError("Invalid MAC address format. It should be xx:xx:xx:xx:xx:xx or xx-xx-xx-xx-xx-xx.")
        # Check if the MAC address is unicast (first byte's least significant bit should be 0)
        mac_bytes = value.replace(":", "").replace("-", "")  # Remove separators
        first_byte = int(mac_bytes[:2], 16)  # Convert the first byte to an integer
        
        if first_byte & 1 != 0:  # If the least significant bit is 1, it's multicast
            raise ValueError("MAC address must be unicast. The first byte's least significant bit should be 0.")
        return value
    

class SingleRateTwoColorMarker(FlyncBaseModel):
    """
    Policer model implementing a single-rate, two-color marker.

    This model marks traffic based on a single committed rate (CIR), with two traffic colors:
    conforming and exceeding. It does not support excess information rate (EIR) and
    operates without coupling.

    Parameters:
        - cir (int): Committed Information Rate in kilobits per second (kbps).
            Must be greater than 0.
        - cbs (int): Committed Burst Size in kilobytes (kB).
            Must be greater than 0.
        - eir (Literal[0]): Excess Information Rate.
            Fixed at 0 for this model.
        - ebs (int): Excess Burst Size in kilobytes (kB).
            Must be greater than 0.
        - coupling (Literal[False]): Coupling Flag.
            Disabled for two-color model.
    """
    type: typing.Literal["single_rate_two_color"] = pydantic.Field(default="single_rate_two_color")
    cir: int = pydantic.Field(..., gt=0)
    cbs: int = pydantic.Field(..., gt=0)
    eir: typing.Literal[0] = pydantic.Field(0)
    ebs: int = pydantic.Field(..., gt=0)
    coupling: typing.Literal[False] = pydantic.Field(False)

class SingleRateThreeColorMarker(FlyncBaseModel):
    """
    Policer model implementing a single-rate, three-color marker.

    This model uses a single committed rate (CIR) and marks packets as conforming,
    exceeding, or violating based on bucket fill levels. Coupling is enabled to
    allow the excess bucket to draw from the committed bucket.

    Parameters:
        - cir (int): Committed Information Rate in kilobits per second (kbps).
            Must be greater than 0.
        - cbs (int): Committed Burst Size in kilobytes (kB).
            Must be greater than 0.
        - eir (Literal[0]): Excess Information Rate.
            Fixed at 0 for this model.
        - ebs (int): Excess Burst Size in kilobytes (kB).
            Must be greater than 0.
        - coupling (Literal[True]): Coupling Flag.
            Enabled for three-color behavior.
    """
    type: typing.Literal["single_rate_three_color"] = pydantic.Field(default="single_rate_three_color")
    cir: int = pydantic.Field(..., gt=0)
    cbs: int = pydantic.Field(..., gt=0)
    eir: typing.Literal[0] = pydantic.Field(0)
    ebs: int = pydantic.Field(..., gt=0)
    coupling: typing.Literal[True] = pydantic.Field(True)

class DoubleRateThreeColorMarker(FlyncBaseModel):
    """
    Policer model implementing a double-rate, three-color marker.

    This model supports both committed and excess information rates (CIR and EIR)
    and marks traffic with three colors: conforming, exceeding, and violating.
    Coupling behavior is configurable.

    Parameters:
        - cir (int): Committed Information Rate in kilobits per second (kbps).
            Must be greater than 0.
        - cbs (int): Committed Burst Size in kilobytes (kB).
            Must be greater than 0.
        - eir (int): Excess Information Rate in kilobits per second (kbps).
            Must be greater than 0.
        - ebs (int): Excess Burst Size in kilobytes (kB).
            Must be greater than 0.
        - coupling (bool): Coupling Flag.
            Determines whether excess bucket draws from committed bucket.
    """
    type: typing.Literal["double_rate_three_color"] = pydantic.Field(default="double_rate_three_color")
    cir: int = pydantic.Field(..., gt=0)
    cbs: int = pydantic.Field(..., gt=0)
    eir: int = pydantic.Field(..., gt=0)
    ebs: int = pydantic.Field(..., gt=0)
    coupling: bool = pydantic.Field(default=True)

class Stream(FlyncBaseModel):
    """
    Represents a IEEE802.1Qci stream with optional traffic policing and filtering.

    Parameters:
        - name (str): Unique name of the stream.
        - stream_identification (List[:class:`FrameFilter`]): Filters used to identify stream traffic.
        - drop_at_ingress (bool): Whether to drop traffic at ingress.
        - max_sdu_size (int): Maximum size of the Service Data Unit (default: 1522 bytes).
        - policer (:class:`SingleRateTwoColorMarker` | :class:`SingleRateThreeColorMarker` | :class:`DoubleRateThreeColorMarker` | None): Optional traffic policer configuration, based on metering algorithm.
        - ipv (int | None): Internal priority value (0-7) assigned to the stream, if applied.
        - ats (:class:`AtsInstance` | None): Optional ATS configuration for ingress streams.
    """
    name: str = pydantic.Field()
    stream_identification: List[FrameFilter] = pydantic.Field([])
    drop_at_ingress: bool = pydantic.Field(default=False)
    max_sdu_size: int = pydantic.Field(default=1522, ge=0)
    policer: Optional[Union[SingleRateTwoColorMarker, SingleRateThreeColorMarker, DoubleRateThreeColorMarker]] = pydantic.Field(discriminator='type')
    ipv: Optional[int] = pydantic.Field(..., ge=0, le=7)
    ats: Optional[AtsInstance] = pydantic.Field()

class TrafficClass(FlyncBaseModel):
    """
    Defines a traffic class for prioritizing and shaping traffic on device egress queues.

    Parameters:
        - name (str): Name of the traffic class.
        - priority (int): Priority value (1-8).
        - frame_priority_values (List[int] | None): Mapped priority values from Ethernet frame (PCP values) (1-7).
        - internal_priority_values (List[int] | None): Mapped internal switch priority values (1-7).
        - selection_mechanisms (:class:`CbsShaper` | :class:`AtsShaper` | None): Shaping mechanism (ATS or CBS), if applied.
    """
    name: str
    priority: int = pydantic.Field(..., ge=1, le=8)
    frame_priority_values: Optional[List[int]] = pydantic.Field([])
    internal_priority_values: Optional[List[int]] = pydantic.Field([])
    selection_mechanisms: Optional[Union[CbsShaper, AtsShaper]] = pydantic.Field(discriminator="type")

    @field_validator('frame_priority_values', 'internal_priority_values', mode='after')
    def validate_numbers(cls, v):
        if v:
            for num in v:
                if not 0 <= num <= 7:
                    raise ValueError(f"All values must be between 0 and 7. Found: {num}")
        return v

    @field_validator('internal_priority_values', mode='after')
    def validate_at_least_one_list(
        cls, 
        internal_priority_values: Optional[List[int]], 
        values: dict  # Contains previously validated fields
    ) -> Optional[List[int]]:
        frame_priority_values = values.data.get('frame_priority_values')
        
        # Check if both are None or empty lists
        if (frame_priority_values is None or len(frame_priority_values) == 0) and \
           (internal_priority_values is None or len(internal_priority_values) == 0):
            raise ValueError(
                "At least one of frame_priority_values or internal_priority_values must be provided and non-empty"
            )
        return internal_priority_values

class HTBFilter(FrameFilter):
    """
    Defines HTB filter for child classes. 
    prio: priority of the filter.    
    
    """
    prio:int = pydantic.Field()

class ChildClass(FlyncBaseModel):
    """
    Defines a child class for htb.

    Parameters:
        - classid (int): An int describing classid.
        - rate (int): the minimum rate guranteed for the child class.
        - ceil (int): The maximum rate in MBPS the child class can take if there is leftover bandwidth.
        - filter : (List[:class:`HTBFilter`]): Filters used to identify stream traffic.
        - child_classes : (List[:class:`ChildClass`]): list of the child classes.
    """
    classid: int = pydantic.Field()
    rate: int = pydantic.Field()
    ceil: int = pydantic.Field()
    filter: List[HTBFilter] = pydantic.Field([])
    child_classes: Optional[List["ChildClass"]] = pydantic.Field(default = [])

    class Config:
        arbitrary_types_allowed = True 

  
class HTBInstance(FlyncBaseModel):
    """
    Defines a HTB instance for dividing the traffic into classes and then shaping it.

    Parameters:
        - root_id (str): root id of htb.
        - default_class (int): The default class where the traffic which does not fit into any class is directed
        - child (List[:class:`ChildClass`]): list of child classes of the htb root
    """
    root_id:str = pydantic.Field(default="1:")
    default_class: Optional[int] = pydantic.Field(default=None)
    child: list[ChildClass] = pydantic.Field()