import typing

import pydantic

from flync.base_model import FlyncBaseModel


class BaseT1(FlyncBaseModel):
    """
    Represents a BASE-T1 Ethernet interface configuration.

    **Description**:
        - **mode** ("base_t1"): Interface mode, fixed to "base_t1".
        - **speed** (100 | 10000): Supported speeds (100 Mbps or 1 Gbps).
        - **duplex** ("full"): Duplex mode, fixed to "full".
        - **role** ("master" | "slave"]): Role of the PHY (master or slave).
        - **autonegotiation** (bool): Whether autonegotiation is enabled.
    """

    mode: typing.Literal["base_t1"] = pydantic.Field(default="base_t1")
    speed: typing.Literal[100, 1000] = pydantic.Field()
    duplex: typing.Literal["full"] = pydantic.Field(default="full")
    role: typing.Literal["master", "slave"] = pydantic.Field()
    autonegotiation: bool = pydantic.Field(default=False)


class BaseT1S(FlyncBaseModel):
    """
    Represents a BASE-T1S Ethernet interface configuration.

    **Description**:
        - **mode** ("base_t1s"): Interface mode, fixed to "base_t1s".
        - **speed** (10): Supported speed, fixed to 10 Mbps.
        - **duplex** ("half"): Duplex mode, fixed to "half".
        - **role** ("master" | "slave"): Role of the PHY (master or slave).
        - **autonegotiation** (bool): Whether autonegotiation is enabled.
    """

    mode: typing.Literal["base_t1s"] = pydantic.Field(default="base_t1s")
    speed: typing.Literal[10] = pydantic.Field(default=10)
    duplex: typing.Literal["half"] = pydantic.Field(default="half")
    role: typing.Literal["master", "slave"] = pydantic.Field()
    autonegotiation: bool = pydantic.Field(default=False)


class BaseT(FlyncBaseModel):
    """
    Represents a BASE-T Ethernet interface configuration.

    **Description**:
        - **mode** ("base_t"): Interface mode, fixed to "base_t".
        - **speed** (100 | 10000): Supported speeds (100 Mbps or 1 Gbps).
        - **duplex** ("full"): Duplex mode, fixed to "full".
        - **autonegotiation** (bool): Whether autonegotiation is enabled.
    """

    mode: typing.Literal["base_t"] = pydantic.Field(default="base_t")
    speed: typing.Literal[100, 1000] = pydantic.Field()
    duplex: typing.Literal["full"] = pydantic.Field(default="full")
    autonegotiation: bool = pydantic.Field(default=False)


class Mii(FlyncBaseModel):
    """
    Represents a Media Independent Interface (MII) configuration.

    **Description**:
        - **type** ("mii"): Interface type, fixed to "mii".
        - **speed** (10 | 100): Supported speeds (10 or 100 Mbps).
        - **mode** ("mac" | "phy"): Operating mode, either MAC or PHY.
    """

    type: typing.Literal["mii"] = pydantic.Field(default="mii")
    speed: typing.Literal[10, 100] = pydantic.Field(default=100)
    mode: typing.Literal["mac", "phy"] = pydantic.Field()


class Rmii(FlyncBaseModel):
    """
    Represents a Reduced Media Independent Interface (RMII) configuration.

    **Description**:
        - **type** ("rmii"): Interface type, fixed to "rmii".
        - **speed** (100, 10): Supported speeds (10 or 100 Mbps).
        - **mode** ("mac" | "phy"): Operating mode, either MAC or PHY.
    """

    type: typing.Literal["rmii"] = pydantic.Field(default="rmii")
    speed: typing.Literal[10, 100] = pydantic.Field(default=100)
    mode: typing.Literal["mac", "phy"] = pydantic.Field()


class Sgmii(FlyncBaseModel):
    """
    Represents a Serial Gigabit Media Independent Interface (SGMII or SGMII+)
    configuration.

    **Description**:
        - **type** ("sgmii"): Interface type, fixed to "sgmii".
        - **speed** (10 | 100 | 1000 | 2500): Supported speed,
            default to 1000 (Mbps).
        - **mode** ("mac" | "phy"): Operating mode, either MAC or PHY.
    """

    type: typing.Literal["sgmii"] = pydantic.Field(default="sgmii")
    speed: typing.Literal[10, 100, 1000, 2500] = pydantic.Field(default=1000)
    mode: typing.Literal["mac", "phy"] = pydantic.Field()


class Rgmii(FlyncBaseModel):
    """
    Represents a Reduced Gigabit Media Independent Interface (RGMII)
    configuration.

    **Description**:
        - **type** ("rgmii"): Interface type, fixed to "rgmii".
        - **speed** (10 | 100 | 1000): Supported speed, default to 1000 (Mbps).
        - **mode** ("mac" | "phy"): Operating mode, either MAC or PHY.
    """

    type: typing.Literal["rgmii"] = pydantic.Field(default="rgmii")
    speed: typing.Literal[10, 100, 1000] = pydantic.Field(default=1000)
    mode: typing.Literal["mac", "phy"] = pydantic.Field()


class Xfi(FlyncBaseModel):
    """
    Represents a 10-Gigabit Ethernet (10GbE) serial electrical interface
    (XFI) configuration.

    Parameters
    ----------
    type : Literal["xfi"]
        Interface type. Fixed to "xfi".

    speed : int, optional
        Supported speed in Mbps. Defaults to 10000.

    mode : Literal["mac", "phy"]
        Operating mode of the interface, either MAC or PHY.
    """


    type: typing.Literal["xfi"] = pydantic.Field(default="xfi")
    speed: typing.Literal[10000] = pydantic.Field(default=10000)
    mode: typing.Literal["mac", "phy"] = pydantic.Field()


__all__ = [
    "BaseT1",
    "BaseT1S",
    "BaseT",
    "Mii",
    "Rmii",
    "Sgmii",
    "Rgmii",
    "Xfi",
]
