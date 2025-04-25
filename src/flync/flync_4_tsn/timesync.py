from pydantic import BaseModel, field_validator, Field, ConfigDict, PrivateAttr
import typing
import logging
from typing import List, Optional, Union, Literal
import pydantic
from flync.base_model import FlyncBaseModel

"""Global classes for TimeSync Configuration"""

class PtpTimeTransmitterConfig(FlyncBaseModel):
    type: typing.Literal["time_transmitter"] = pydantic.Field(default="time_transmitter")
    log_tx_period: int = pydantic.Field(..., ge=-7, le=1)
    two_step: bool = pydantic.Field(default=True)
    tlv: Optional[List[str]] = pydantic.Field([])
    
class PtpTimeReceiverConfig(FlyncBaseModel):
    type: typing.Literal["time_receiver"] = pydantic.Field(default="time_receiver")
    sync_timeout: int
    followup_timeout: int

class PtpPdelayConfig(FlyncBaseModel):
    log_tx_period: int = pydantic.Field(..., ge=-4, le=3)


"""Class associated with each ECU"""  
class PtpPort(FlyncBaseModel):
    domain_id: int = pydantic.Field(..., ge=0)
    src_port_identity: str
    sync_config: Union[PtpTimeTransmitterConfig, PtpTimeReceiverConfig]
    pdelay_config: Optional[PtpPdelayConfig] = pydantic.Field(default=None)