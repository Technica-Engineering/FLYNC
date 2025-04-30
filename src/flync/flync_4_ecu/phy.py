import typing
import pydantic
from flync.base_model import FlyncBaseModel

class BaseT1(FlyncBaseModel):
    mode: typing.Literal["BASE-T1"] = pydantic.Field(default="BASE-T1")
    speed: typing.Literal[100, 1000] = pydantic.Field()
    duplex: typing.Literal["full"] = pydantic.Field(default="full")
    role: typing.Literal["master", "slave"] = pydantic.Field()
    autonegotiation: bool = pydantic.Field(default=False)

class BaseT1S(FlyncBaseModel):
    mode: typing.Literal["BASE-T1S"] = pydantic.Field(default="BASE-T1S")
    speed: typing.Literal[10] = pydantic.Field(default=10)
    duplex: typing.Literal["half"] = pydantic.Field(default="half")
    role: typing.Literal["master", "slave"] = pydantic.Field()
    autonegotiation: bool = pydantic.Field(default=False)


# BASE CLASS FOR MII CONFIG. 
"""Applicable in:
    - ECU Port Configuration, if PHYs integrated in the Host Controller/Switch.
    - Controller Interfaces/Switch Ports: if external PHYs are used."""

class Mii(FlyncBaseModel):
    type: typing.Literal["MII"] = pydantic.Field(default="MII")
    speed: typing.Literal[100] = pydantic.Field(default=100)
    mode: typing.Literal["MAC","PHY"] = pydantic.Field()

class Rmii(FlyncBaseModel):
    type: typing.Literal["RMII"] = pydantic.Field(default="RMII")
    speed: typing.Literal[100,10] = pydantic.Field(default=100)
    mode: typing.Literal["MAC","PHY"] = pydantic.Field()

class Sgmii(FlyncBaseModel):
    type: typing.Literal["SGMII"] = pydantic.Field(default="SGMII")
    speed: typing.Literal[1000] = pydantic.Field(default=1000)
    mode: typing.Literal["MAC","PHY"] = pydantic.Field()

class Rgmii(FlyncBaseModel):
    type: typing.Literal["RGMII"] = pydantic.Field(default="RGMII")
    speed: typing.Literal[1000] = pydantic.Field(default=1000)
    mode: typing.Literal["MAC","PHY"] = pydantic.Field()