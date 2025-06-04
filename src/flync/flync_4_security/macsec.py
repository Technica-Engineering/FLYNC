from pydantic import BaseModel, field_validator, Field, ConfigDict, PrivateAttr
import typing
import logging
from typing import List, Optional, Union, Literal, ClassVar, Dict, Annotated
import pydantic
from flync.base_model import FlyncBaseModel

# BASE CLASSES FOR MACsec and MKA Configuratiom

class IntegrityWithoutConfidentiality(FlyncBaseModel):
    type: typing.Literal["integrity_without_confidentiality"] = pydantic.Field(default="integrity_without_confidentiality")
    offset_preference: typing.Literal[0] = pydantic.Field(default=0)

class IntegrityWithConfidentiality(FlyncBaseModel):
    type: typing.Literal["integrity_with_confidentiality"] = pydantic.Field(default="integrity_with_confidentiality")
    offset_preference: typing.Literal[0, 30, 50] = pydantic.Field(default=0)


DiscriminatedCipher = Annotated[
    Union['IntegrityWithoutConfidentiality', 'IntegrityWithConfidentiality'],
    pydantic.Field(discriminator='type')
]

class MacsecConfig(FlyncBaseModel):
    # MKA global settings
    mka_enabled: bool = pydantic.Field(default=True)
    hello_time: int = pydantic.Field()
    bounded_hello_time: int = pydantic.Field()
    life_time: int = pydantic.Field()
    sak_retire_time: int = pydantic.Field()
    hello_time_rampup: typing.List[int] = pydantic.Field([])
    sak_rekey_time: int = pydantic.Field(default=3, ge=0)

    # Port/Iface settings for MKA
    macsec_mode: typing.Literal["disabled", "integrity", "integrity_confidentiality"] = pydantic.Field()
    kay_on: bool = pydantic.Field() # Whether to enable/disable KaY module in MKA. When KaY module is disabled, no MACSEC is negotiated.
    key_role: typing.Literal["key_server", "key_client"] = pydantic.Field()
    delay_protect: bool = pydantic.Field()
    participant_activation: typing.Literal["disabled","onoperup","always"] = pydantic.Field()
    sci_included: bool = pydantic.Field(default=False)
    cipher_preference: List[DiscriminatedCipher] = pydantic.Field(
        default_factory=lambda: [IntegrityWithoutConfidentiality()])


