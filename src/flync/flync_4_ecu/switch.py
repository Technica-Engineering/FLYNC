from pydantic import BaseModel, field_validator, Field, ConfigDict, PrivateAttr
import typing
import logging
from typing import List, Optional, Union, Literal, ClassVar, Dict, TYPE_CHECKING
if TYPE_CHECKING:
    from flync.flync_4_ecu.ecu import Ecu
from ipaddress import IPv4Address, IPv6Address
import pydantic
import re
from flync.base_model import FlyncBaseModel
from flync.flync_4_ecu.phy import Mii, Rmii, Sgmii, Rgmii
from flync.flync_4_tsn.timesync import PtpPort
from flync.flync_4_tsn.qos import TrafficClass, Stream
from flync.flync_4_security.macsec import MacsecConfig

class SwitchPort(FlyncBaseModel):
    """
    Represents an Switch Port and its configuration.

    In case of a switch port with an integrated PHY: :class `Mii` shall be empty.
    In case of a switch port without integrated PHY: :class `Mii` shall be provided with a correct configuration.

    Parameters:
        - name (str): Name of the Switch Port.
        - silicon_port_no (int): Silicon HW port number (vendor-specific).
        - default_vlan_id (int): VLAN ID to be added to an untagged frame ingressing on the port.
        - mii_config (:class:`~flync.flync_4_ecu.phy.Mii` | :class:`~flync.flync_4_ecu.phy.Rmii` | :class:`~flync.flync_4_ecu.phy.Sgmii` | :class:`~flync.flync_4_ecu.phy.Rgmii` | None): Media-Independent Interface configuration (e.g., MII or RMII).
        - ptp_config (List[:class:`~flync.flync_4_tsn.timesync.PtpPort`] | None): Precision Time Protocol port configuration.
        - macsec_config (:class:`~flync.flync_4_security.macsec.MacsecConfig` | None): MACsec port configuration.
    """
    _INSTANCES: ClassVar[Dict[str, "SwitchPort"]] = PrivateAttr(default={})
    
    name: str
    silicon_port_no: int
    default_vlan_id: int = Field(..., ge=0, le=4095)
    mii_config: Optional[Union[Mii, Rmii, Sgmii, Rgmii]] = pydantic.Field(default=None, discriminator='type')
    ptp_config: Optional[List[PtpPort]] = pydantic.Field(default=[])
    ingress_streams: Optional[List[Stream]] = pydantic.Field(default=[])
    traffic_classes: Optional[List[TrafficClass]] = pydantic.Field(default=[])
    macsec_config: Optional[MacsecConfig] = pydantic.Field(default=None)

    def model_post_init(self, __context):
        self.__class__._INSTANCES[self.name] = self
        return super().model_post_init(__context)

class MulticastGroup(FlyncBaseModel):
    """
    Represents a multicast group configuration.

    Parameters:
        - address (:class:`IPv4Address` | :class:`IPv6Address`): The multicast IP address. Must be a valid multicast address.
        - ports (List[str]): A list of switch port names that are part of the multicast group.

    """
    address: Union[IPv4Address, IPv6Address]
    ports: List[str]

    @field_validator("address", mode="after")
    @classmethod
    def validate_multicast_ip(cls, value):
        if not value.is_multicast:
            raise ValueError('Address is not a multicast address')


class VlanEntry(FlyncBaseModel):
    """
    Represents a VLAN entry for a switch.

    Parameters:
        - name (str): Human-readable name for the VLAN.
        - id (int): VLAN ID (0-4095).
        - default_priority (int): Default frame priority for the VLAN (0-7).
        - ports (List[str]): List of switch port names members of this VLAN.
        - multicast (List[:class:`MulticastGroup`] | None): List of multicast group configurations associated with this VLAN.
    """
    name: str
    id: int = Field(..., ge=0, le=4095)
    default_priority: int = Field(..., ge=0, le=7)
    ports: List[str]
    multicast: Optional[List[MulticastGroup]] = pydantic.Field(default=[])


class Switch(FlyncBaseModel):
    """
    Represents a network switch with VLAN and port configuration.

    Parameters:
        - name (str): Name of the switch.
        - ports (List[:class:`SwitchPort`]): List of external (connected to ECU Ports) or internal (connected to internal ECU interfaces) switch ports.
        - vlans (List[:class:`VlanEntry`]): List of VLAN entries configured on the switch.
    """
    name: str
    ports: List[SwitchPort]
    vlans: List[VlanEntry]