from pydantic import BaseModel, field_validator, Field, ConfigDict, PrivateAttr
import typing
import logging
from typing import List, Optional, Union, Literal, ClassVar, Dict, TYPE_CHECKING
if TYPE_CHECKING:
    from flync.flync_4_ecu.ecu import Ecu
from ipaddress import IPv4Address, IPv6Address
import pydantic
import re
from flync.base_model import FlyncBaseModel
from flync.flync_4_ecu.phy import Mii, Rmii, Sgmii, Rgmii
from flync.flync_4_tsn.timesync import PtpPort

# BASE CLASSES FOR CONTROLLER CONFIG
class Ipv4AddressEntry(FlyncBaseModel):
    address: IPv4Address = pydantic.Field()
    ipv4netmask: IPv4Address = pydantic.Field()

class Ipv6AddressEntry(FlyncBaseModel):
    address: IPv6Address = pydantic.Field()
    ipv6prefix: int = pydantic.Field(..., ge=0, le=128)


class VirtualControllerInterface(FlyncBaseModel):
    name: str
    vlanid: int = Field(..., ge=0, le=4095)
    addresses: List[Union[Ipv4AddressEntry, Ipv6AddressEntry]] = pydantic.Field(..., min_length=1)
    multicast: Optional[List[Union[IPv4Address, IPv6Address]]] = pydantic.Field([])

    @field_validator('multicast', mode='after')
    @classmethod
    def validate_multicast_ip(cls, val_list):
        for val in val_list:
            if val and not val.is_multicast:
                raise ValueError("Address must be a Multicast Address. Unicast provided")
    
class ControllerInterface(FlyncBaseModel):
    _INSTANCES: ClassVar[Dict[str, "ControllerInterface"]] = PrivateAttr(default={})
    name: str
    mac_address: str
    mii_config: Optional[Union[Mii, Rmii, Sgmii, Rgmii]] = pydantic.Field(default=None, discriminator='type')
    virtual_interfaces: List[VirtualControllerInterface] = pydantic.Field(..., min_length=1)
    ptp_config: Optional[List[PtpPort]] = pydantic.Field(default=[])

    @field_validator('mac_address')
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


class Controller(FlyncBaseModel):
    type: Literal['Controller'] = 'Controller'
    name: str
    interfaces: List[ControllerInterface]
    model_config = ConfigDict(extra='forbid')