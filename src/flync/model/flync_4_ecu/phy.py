import typing

import pydantic

from flync.core.base_models.base_model import FlyncBaseModel


class BaseT1(FlyncBaseModel):
    """
    Represents a BASE-T1 Ethernet interface configuration.

    Parameters
    ----------
    mode : Literal["base_t1"]
        Interface mode. Fixed to ``"base_t1"``.

    speed : int
        Supported link speed in megabits per second. Valid values are
        100 or 1000.

    duplex : Literal["full"]
        Duplex mode. Fixed to ``"full"``.

    role : Literal["master", "slave"]
        Role of the PHY, either master or slave.

    autonegotiation : bool
        Indicates whether autonegotiation is enabled.
    """

    mode: typing.Literal["base_t1"] = pydantic.Field(default="base_t1")
    speed: typing.Literal[100, 1000] = pydantic.Field()
    duplex: typing.Literal["full"] = pydantic.Field(default="full")
    role: typing.Literal["master", "slave"] = pydantic.Field()
    autonegotiation: bool = pydantic.Field(default=False)


class BaseT1S(FlyncBaseModel):
    """
    Represents a BASE-T1S Ethernet interface configuration.

    Parameters
    ----------
    mode : Literal["base_t1s"]
        Interface mode. Fixed to ``"base_t1s"``.

    speed : int
        Supported link speed in megabits per second. Fixed to 10.

    duplex : Literal["half"]
        Duplex mode. Fixed to ``"half"``.

    role : Literal["master", "slave"]
        Role of the PHY, either master or slave.

    autonegotiation : bool
        Indicates whether autonegotiation is enabled.
    """

    mode: typing.Literal["base_t1s"] = pydantic.Field(default="base_t1s")
    speed: typing.Literal[10] = pydantic.Field(default=10)
    duplex: typing.Literal["half"] = pydantic.Field(default="half")
    role: typing.Literal["master", "slave"] = pydantic.Field()
    autonegotiation: bool = pydantic.Field(default=False)


class BaseT(FlyncBaseModel):
    """
    Represents a BASE-T Ethernet interface configuration.

    Parameters
    ----------
    mode : Literal["base_t"]
        Interface mode. Fixed to ``"base_t"``.

    speed : int
        Supported link speed in megabits per second. Valid values are
        100 or 1000.

    duplex : Literal["full"]
        Duplex mode. Fixed to ``"full"``.

    autonegotiation : bool
        Indicates whether autonegotiation is enabled.
    """

    mode: typing.Literal["base_t"] = pydantic.Field(default="base_t")
    speed: typing.Literal[100, 1000] = pydantic.Field()
    duplex: typing.Literal["full"] = pydantic.Field(default="full")
    autonegotiation: bool = pydantic.Field(default=False)


class Mii(FlyncBaseModel):
    """
    Represents a Media Independent Interface (MII) configuration.

    Parameters
    ----------
    type : Literal["mii"]
        Interface type. Fixed to ``"mii"``.

    speed : int
        Supported link speed in megabits per second. Valid values are
        10 or 100.

    mode : Literal["mac", "phy"]
        Operating mode, either MAC or PHY.
    """

    type: typing.Literal["mii"] = pydantic.Field(default="mii")
    speed: typing.Literal[10, 100] = pydantic.Field(default=100)
    mode: typing.Literal["mac", "phy"] = pydantic.Field()


class Rmii(FlyncBaseModel):
    """
    Represents a Reduced Media Independent Interface (RMII)
    configuration.

    Parameters
    ----------
    type : Literal["rmii"]
        Interface type. Fixed to ``"rmii"``.

    speed : int
        Supported link speed in megabits per second. Valid values are
        10 or 100.

    mode : Literal["mac", "phy"]
        Operating mode, either MAC or PHY.
    """

    type: typing.Literal["rmii"] = pydantic.Field(default="rmii")
    speed: typing.Literal[10, 100] = pydantic.Field(default=100)
    mode: typing.Literal["mac", "phy"] = pydantic.Field()


class Sgmii(FlyncBaseModel):
    """
    Represents a Serial Gigabit Media Independent Interface
    (SGMII or SGMII+) configuration.

    Parameters
    ----------
    type : Literal["sgmii"]
        Interface type. Fixed to ``"sgmii"``.

    speed : int
        Supported link speed in megabits per second. Valid values are 10,
        100, 1000, or 2500. Defaults to 1000 Mbps.

    mode : Literal["mac", "phy"]
        Operating mode, either MAC or PHY.
    """

    type: typing.Literal["sgmii"] = pydantic.Field(default="sgmii")
    speed: typing.Literal[10, 100, 1000, 2500] = pydantic.Field(default=1000)
    mode: typing.Literal["mac", "phy"] = pydantic.Field()


class Rgmii(FlyncBaseModel):
    """
    Represents a Reduced Gigabit Media Independent Interface (RGMII)
    configuration.

    Parameters
    ----------
    type : Literal["rgmii"]
        Interface type. Fixed to ``"rgmii"``.

    speed : int
        Supported link speed in megabits per second. Valid values are 10,
        100, or 1000. Defaults to 1000 Mbps.

    mode : Literal["mac", "phy"]
        Operating mode, either MAC or PHY.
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
