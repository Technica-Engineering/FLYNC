from pydantic import BaseModel, field_validator, Field, ConfigDict, PrivateAttr
import typing
import logging
from typing import List, Optional, Union, Literal, ClassVar, Dict
import pydantic
from flync.base_model import FlyncBaseModel

# BASE CLASSES FOR MACsec and MKA Configuration

class CypherPreferenceEntry(FlyncBaseModel):
    confidentiality: typing.Literal["integrity_without_confidentiality", "integrity_with_confidentiality"] = pydantic.Field()
    confidentiality_offset_preference: typing.Literal[0, 30, 50] = pydantic.Field()


class MacsecConfig(FlyncBaseModel):
    macsec_mode : int
    sci_included: bool = pydantic.Field(default=False)
    macsec_enabled: bool = pydantic.Field(default=True)
    ska_rekey_time: int = pydantic.Field(default=3, ge=0)
    mka_enabled: bool = pydantic.Field(default=True)
    key_role: typing.Literal["server", "client"] = pydantic.Field()
    delay_protection: bool = pydantic.Field()
    participant_activation: typing.Literal["disabled","onoperup","always"] = pydantic.Field()
    vlan_bypass: Optional[List[int]] = pydantic.Field([])
    logon_enabled: bool = pydantic.Field()
    eap_used: typing.Literal["never", "immediate", "on_mka_fail"] = pydantic.Field()
    cipher_preference: List['CypherPreferenceEntry']
