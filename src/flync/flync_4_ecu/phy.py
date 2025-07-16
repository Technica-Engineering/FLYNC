import typing
import pydantic
from flync.base_model import FlyncBaseModel

class BaseT1(FlyncBaseModel):
    """
    Represents a BASE-T1 Ethernet interface configuration.

    Description:
        - mode ("BASE-T1"): Interface mode, fixed to "BASE-T1".
        - speed (100 | 10000): Supported speeds (100 Mbps or 1 Gbps).
        - duplex ("full"): Duplex mode, fixed to "full".
        - role ("master" | "slave"]): Role of the PHY (master or slave).
        - autonegotiation (bool): Whether autonegotiation is enabled.
    """
    
    model_config = {
        "extra": "forbid" 
    }
    mode: typing.Literal["BASE-T1"] = pydantic.Field(default="BASE-T1")
    speed: typing.Literal[100, 1000] = pydantic.Field()
    duplex: typing.Literal["full"] = pydantic.Field(default="full")
    role: typing.Literal["master", "slave"] = pydantic.Field()
    autonegotiation: bool = pydantic.Field(default=False)

class BaseT1S(FlyncBaseModel):
    """
    Represents a BASE-T1S Ethernet interface configuration.

    Description:
        - mode ("BASE-T1S"): Interface mode, fixed to "BASE-T1S".
        - speed (10): Supported speed, fixed to 10 Mbps.
        - duplex ("half"): Duplex mode, fixed to "half".
        - role ("master" | "slave"): Role of the PHY (master or slave).
        - autonegotiation (bool): Whether autonegotiation is enabled.
    """
    
    model_config = {
        "extra": "forbid" 
    }
    mode: typing.Literal["BASE-T1S"] = pydantic.Field(default="BASE-T1S")
    speed: typing.Literal[10] = pydantic.Field(default=10)
    duplex: typing.Literal["half"] = pydantic.Field(default="half")
    role: typing.Literal["master", "slave"] = pydantic.Field()
    autonegotiation: bool = pydantic.Field(default=False)

class BaseT(FlyncBaseModel):
    """
    Represents a BASE-T Ethernet interface configuration.

    Description:
        - mode ("BASE-T"): Interface mode, fixed to "BASE-T".
        - speed (100 | 10000): Supported speeds (100 Mbps or 1 Gbps).
        - duplex ("full"): Duplex mode, fixed to "full".
        - autonegotiation (bool): Whether autonegotiation is enabled.
    """
    
    model_config = {
        "extra": "forbid" 
    }
    mode: typing.Literal["BASE-T"] = pydantic.Field(default="BASE-T")
    speed: typing.Literal[100, 1000] = pydantic.Field()
    duplex: typing.Literal["full"] = pydantic.Field(default="full")
    autonegotiation: bool = pydantic.Field(default=False)


# BASE CLASS FOR MII CONFIG. 
"""Applicable in:
    - ECU Port Configuration, if PHYs integrated in the Host Controller/Switch.
    - Controller Interfaces/Switch Ports: if external PHYs are used."""

class Mii(FlyncBaseModel):
    """
    Represents a Media Independent Interface (MII) configuration.

    Description:
        - type ("MII"): Interface type, fixed to "MII".
        - speed (100): Supported speed, fixed to 100 Mbps.
        - mode ("MAC" | "PHY"]): Operating mode, either MAC or PHY.
    """
    
    model_config = {
        "extra": "forbid" 
    }
    type: typing.Literal["MII"] = pydantic.Field(default="MII")
    speed: typing.Literal[100] = pydantic.Field(default=100)
    mode: typing.Literal["MAC","PHY"] = pydantic.Field()

class Rmii(FlyncBaseModel):
    """
    Represents a Reduced Media Independent Interface (RMII) configuration.

    Description:
        - type ("RMII"): Interface type, fixed to "RMII".
        - speed (100, 10): Supported speeds (10 or 100 Mbps).
        - mode ("MAC" | "PHY"): Operating mode, either MAC or PHY.
    """
    
    model_config = {
        "extra": "forbid" 
    }
    type: typing.Literal["RMII"] = pydantic.Field(default="RMII")
    speed: typing.Literal[100,10] = pydantic.Field(default=100)
    mode: typing.Literal["MAC","PHY"] = pydantic.Field()

class Sgmii(FlyncBaseModel):
    """
    Represents a Serial Gigabit Media Independent Interface (SGMII) configuration.

    Description:
        - type ("SGMII"): Interface type, fixed to "SGMII".
        - speed (1000): Supported speed, fixed to 1 Gbps.
        - mode ("MAC" | "PHY"): Operating mode, either MAC or PHY.
    """
    
    model_config = {
        "extra": "forbid" 
    }
    type: typing.Literal["SGMII"] = pydantic.Field(default="SGMII")
    speed: typing.Literal[1000] = pydantic.Field(default=1000)
    mode: typing.Literal["MAC","PHY"] = pydantic.Field()

class Rgmii(FlyncBaseModel):
    """
    Represents a Reduced Gigabit Media Independent Interface (RGMII) configuration.

    Description:
        - type ("RGMII"): Interface type, fixed to "RGMII".
        - speed (1000): Supported speed, fixed to 1 Gbps.
        - mode ("MAC" | "PHY"]): Operating mode, either MAC or PHY.
    """
    
    model_config = {
        "extra": "forbid" 
    }
    type: typing.Literal["RGMII"] = pydantic.Field(default="RGMII")
    speed: typing.Literal[1000] = pydantic.Field(default=1000)
    mode: typing.Literal["MAC","PHY"] = pydantic.Field()


__all__ = ["BaseT1", "BaseT1S", "BaseT", "Mii", "Rmii", "Sgmii", "Rgmii"]
