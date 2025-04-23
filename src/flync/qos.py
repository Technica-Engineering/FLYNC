from pydantic import BaseModel, field_validator, Field, ConfigDict, PrivateAttr
import typing
import logging
from typing import List, Optional, Union, Literal, ClassVar, Dict
import pydantic
from flync.base_model import FlyncBaseModel

# BASE CLASSES FOR IEEE802.1Q QoS CONFIG
class AtsInstance(FlyncBaseModel):
    committed_information_rate: int = pydantic.Field(..., ge=0)
    commited_burst_size: int = pydantic.Field(..., ge=0)
    max_residence_time: int = pydantic.Field(..., ge=0)

class AtsShaper(FlyncBaseModel):
    type: typing.Literal["ats"] = pydantic.Field(default="ats")

class CbsShaper(FlyncBaseModel):
    type: typing.Literal["cbs"] = pydantic.Field(default="cbs")
    idleslope: int = pydantic.Field(..., ge=0, le=1000000000)
    hilimit: int = pydantic.Field(..., ge=0, le=1000000000)
    lolimit: int = pydantic.Field(..., ge=-1000000000, le=0)


class MacAddressFilter(FlyncBaseModel):
    value: str
    mask: Optional[int] = pydantic.Field(default=0)

class IpAddressFilter(FlyncBaseModel):
    value: str
    mask: Optional[int] = pydantic.Field(default=0)

class TransportPortFilter(FlyncBaseModel):
    value: Optional[int] = pydantic.Field(..., gt=0)
    range: Optional[typing.Tuple[int, int]] = pydantic.Field()

    @field_validator('range')
    @classmethod
    def check_coords(cls, v):
        if any(i <= 0 for i in v):
            raise ValueError("Both integers must be greater than 0")
        
class FrameFilter(FlyncBaseModel):
    src_mac: Optional[str]
    dst_mac: Optional[str]
    vlanid: Optional[int] = Field(..., ge=0, le=4095)
    pcp: Optional[int] = Field(..., ge=0, le=7)
    ingress_port: Optional[str]
    

class SingleRateTwoColorMarker(FlyncBaseModel):
    type: typing.Literal["single_rate_two_color"] = pydantic.Field(default="single_rate_two_color")
    cir: int = pydantic.Field(..., gt=0)
    cbs: int = pydantic.Field(..., gt=0)
    eir: typing.Literal[0] = pydantic.Field(0)
    ebs: int = pydantic.Field(..., gt=0)
    coupling: typing.Literal[False] = pydantic.Field(False)

class SingleRateThreeColorMarker(FlyncBaseModel):
    type: typing.Literal["single_rate_three_color"] = pydantic.Field(default="single_rate_three_color")
    cir: int = pydantic.Field(..., gt=0)
    cbs: int = pydantic.Field(..., gt=0)
    eir: typing.Literal[0] = pydantic.Field(0)
    ebs: int = pydantic.Field(..., gt=0)
    coupling: typing.Literal[True] = pydantic.Field(True)

class DoubleRateThreeColorMarker(FlyncBaseModel):
    type: typing.Literal["double_rate_three_color"] = pydantic.Field(default="double_rate_three_color")
    cir: int = pydantic.Field(..., gt=0)
    cbs: int = pydantic.Field(..., gt=0)
    eir: int = pydantic.Field(..., gt=0)
    ebs: int = pydantic.Field(..., gt=0)
    coupling: bool = pydantic.Field(default=True)

class Stream(FlyncBaseModel):
    name: str
    stream_identification: List[FrameFilter]
    drop_at_ingress: bool = pydantic.Field(default=False)
    max_sdu_size: int = pydantic.Field(default=1522, ge=0)
    policer: Optional[Union[SingleRateTwoColorMarker, SingleRateThreeColorMarker, DoubleRateThreeColorMarker]] = pydantic.Field(discriminator='type')
    ipv: int
    ats: Optional[AtsInstance]

class TrafficClass(FlyncBaseModel):
    name: str
    priority: int = pydantic.Field(..., ge=1, le=8)
    frame_priorities: List[int] = pydantic.Field()
    internal_priority_values: List[int]
    selection_mechanisms: Optional[Union[CbsShaper, AtsShaper]] = pydantic.Field(discriminator="type")

    @field_validator('frame_priorities', mode='after')
    @classmethod
    def validate_values(cls, v):
        if any(not (0 <= item <= 7) for item in v):
            raise ValueError('All values must be between 0 and 7')