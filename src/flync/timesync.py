from pydantic import BaseModel, field_validator, Field, ConfigDict, PrivateAttr
import typing
import logging
from typing import List, Optional, Union, Literal
import pydantic
from flync.base_model import FlyncBaseModel


class PtpTimeTransmitterConfig(FlyncBaseModel):
    tx_period: int
    two_step: bool
    tlv: List[int]

class PtpTimeReceiverConfig(FlyncBaseModel):
    sync_timeout: int
    followup_timeout: int

class PtpPdelayConfig(FlyncBaseModel):
    tx_period: int

    
class PtpPort(FlyncBaseModel):
    domain_id: int = pydantic.Field(..., ge=0)
    src_port_identity: str
    sync_config: Union[PtpTimeTransmitterConfig, PtpTimeReceiverConfig]
    pdelay_config: PtpPdelayConfig