from pydantic import BaseModel, field_validator, Field, ConfigDict, PrivateAttr, model_validator
import typing,yaml
import logging
from typing import List, Optional, Union, Literal, ClassVar, Dict
from flync.datatypes.value_range import ValueRange
import pydantic
from flync.base_model import FlyncBaseModel
import re
from flync.datatypes.ipaddress import Ipv4AddressEntry, Ipv6AddressEntry
from ipaddress import IPv4Address, IPv6Address

class nPDU_Ethernet(FlyncBaseModel):
    """
    
    """
    model_config = {
        "extra": "forbid" 
    }
    type: typing.Literal["npdu_ethernet"] = pydantic.Field(default="npdu_ethernet")
    pdu_rx: Optional[bool] = pydantic.Field(default = False)
    pdu_tx: Optional[bool] = pydantic.Field(default = False)
    vlan_id: Optional[int] = pydantic.Field(default = None)
    multicast_address: Optional[IPv4Address] = pydantic.Field(default = None)
    send_method: Optional[str] = pydantic.Field(default = None)
    multicast_port: Optional[int] = pydantic.Field(default = None)
    src_port: Optional[int] = pydantic.Field(default = None)
    dest_port: Optional[int] = pydantic.Field(default = None)
    container_cycle_time: Optional[int] = pydantic.Field(default = None)
    remote_ip_addressess: Optional[List[IPv4Address]] = pydantic.Field(default = [])

class CAN(FlyncBaseModel):
    """
    
    """
    model_config = {
        "extra": "forbid" 
    }
    type: typing.Literal["can"] = pydantic.Field(default="can")
    bus_hw_id: int = pydantic.Field()
    arb_rate: int = pydantic.Field()
    data_rate: int = pydantic.Field()

class Channel(FlyncBaseModel):
    """
    
    """
    model_config = {
        "extra": "forbid" 
    }
    name: str = pydantic.Field(default=None)
    protocol: Union[nPDU_Ethernet,CAN] = pydantic.Field(discriminator='type')
    
    @classmethod
    def load_from_folder(cls,base_dir):
        path_yaml=base_dir / "channels"
        if not path_yaml.exists():
            raise FileNotFoundError("'channels' folder not found")
        channels = []
        yaml_files = list(path_yaml.glob("*.yaml")) + list(path_yaml.glob("*.yml"))
        if yaml_files:
            with open(yaml_files[0], "r", encoding="utf-8") as file:
                channels_yaml = yaml.load(file, yaml.SafeLoader)
                for channel in channels_yaml["channels"]:
                    channel = cls.model_validate(channel)
                    channels.append(channel)
            return channels

class InterfaceRouting(FlyncBaseModel):
    """
    
    """
    model_config = {
        "extra": "forbid" 
    }
    channel: str
    slot_id: Optional[int] = pydantic.Field(default=None)
    base_cycle: Optional[int] = pydantic.Field(default=None)
    cycle_repetition: Optional[int] = pydantic.Field(default=None)
    pdu_offset: Optional[int] = pydantic.Field(default=None)
    msg_length: Optional[int] = pydantic.Field(default=None)
    can_id: Optional[int] = pydantic.Field(default=None)
    is_can_extended: bool = pydantic.Field(default=None)
    lin_id: Optional[int] = pydantic.Field(default=None)


class Routes(FlyncBaseModel):
    """
    
    """
    model_config = {
        "extra": "forbid" 
    }
    in_interface: List[InterfaceRouting]
    out_interface: List[InterfaceRouting]

class PDU(FlyncBaseModel):
    """
    
    """
    model_config = {
        "extra": "forbid" 
    }
    name: str = pydantic.Field(default=None)
    pdu_id: int = pydantic.Field()
    pdu_length: int = pydantic.Field()
    pdu_long_name: str = pydantic.Field(default=None)
    routes: List[Routes]
