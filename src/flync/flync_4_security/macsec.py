from pydantic import BaseModel, field_validator, Field, ConfigDict, PrivateAttr
import typing
import logging
from typing import List, Optional, Union, Literal, ClassVar, Dict
import pydantic
from flync.base_model import FlyncBaseModel
import re
from ipaddress import IPv4Address, IPv6Address

# BASE CLASSES FOR MACsec and MKA Configuration

class KeyAgreementEntity(FlyncBaseModel):
    key_role: Literal["server", "client"] = pydantic.Field()
    delay_protection: bool = pydantic.Field()
    participant_activation: Literal["disabled","onoperup","always"] = pydantic.Field()

class CypherPreference(FlyncBaseModel):
    pass
    


class MacsecConfig(FlyncBaseModel):
    auth_method = Literal["psk","eap"] = pydantic.Field(default="psk")
    sci_inclusion: bool = pydantic.Field(default=False)
    macsec_enabled: bool = pydantic.Field(default=True)
    mka_enabled: bool = pydantic.Field(default=True)
    rekey_time: int = pydantic.Field(default=3, ge=0)
    vlan_bypass: List[int] = pydantic.Field([])
    kay_settings: KeyAgreementEntity
