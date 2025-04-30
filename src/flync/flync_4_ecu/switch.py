from pydantic import BaseModel, field_validator, Field, ConfigDict, PrivateAttr
from typing import List, Optional, Union, ClassVar, Dict
from ipaddress import IPv4Address, IPv6Address
import pydantic
from flync.base_model import FlyncBaseModel
from flync.flync_4_ecu.phy import Mii, Rmii, Sgmii, Rgmii
from flync.flync_4_tsn.timesync import PtpPort
from flync.flync_4_tsn.qos import TrafficClass, Stream

class SwitchPort(FlyncBaseModel):
    _INSTANCES: ClassVar[Dict[str, "SwitchPort"]] = PrivateAttr(default={})
    
    name: str
    silicon_port_no: int
    default_vlan_id: int = Field(..., ge=0, le=4095)
    mii_config: Optional[Union[Mii, Rmii, Sgmii, Rgmii]] = pydantic.Field(default=None, discriminator='type')
    ptp_config: Optional[List[PtpPort]] = pydantic.Field(default=[])
    ingress_streams: Optional[List[Stream]] = pydantic.Field(default=[])
    traffic_classes: Optional[List[TrafficClass]] = pydantic.Field(default=[])

    def model_post_init(self, __context):
        self.__class__._INSTANCES[self.name] = self
        return super().model_post_init(__context)

class MulticastGroup(FlyncBaseModel):
    address: Union[IPv4Address, IPv6Address]
    ports: List[str]

    @field_validator("address", mode="after")
    @classmethod
    def validate_multicast_ip(cls, value):
        if not value.is_multicast:
            raise ValueError('Address is not a multicast address')


class VlanEntry(FlyncBaseModel):
    name: str
    id: int = Field(..., ge=0, le=4095)
    default_priority: int = Field(..., ge=0, le=7)
    ports: List[str]
    multicast: Optional[List[MulticastGroup]] = pydantic.Field(default=[])


class Switch(FlyncBaseModel):
    name: str
    ports: List[SwitchPort]
    internal_ports: List[SwitchPort]
    vlans: List[VlanEntry]