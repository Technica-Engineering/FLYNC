from pydantic import (
    BaseModel,
    field_validator,
    model_validator,
    Field,
    ConfigDict,
    PrivateAttr,
)
import typing
import logging
from typing import List, Optional, Union, Literal, ClassVar, Dict, TYPE_CHECKING

if TYPE_CHECKING:
    from flync.flync_4_ecu.ecu import Ecu
from ipaddress import IPv4Address, IPv6Address, ip_address
import pydantic
import re
from flync.base_model import FlyncBaseModel, register_flync_model
from flync.flync_4_ecu.phy import Mii, Rmii, Sgmii, Rgmii
from flync.flync_4_ecu.controller import ControllerInterface
from flync.flync_4_tsn.timesync import PtpConfig
from flync.helper_models import UniqueName
from flync.flync_4_tsn.qos import TrafficClass, Stream
from flync.flync_4_security.macsec import MacsecConfig
from flync.flync_4_ecu.phy import *


@register_flync_model(pattern="*ecus/*/switches/*", multiple=True, yaml_key="ports")
class SwitchPort(FlyncBaseModel, UniqueName):
    """
    Represents an Switch Port and its configuration.

    .. note::

        In case of a switch port with an integrated PHY: :class:`~flync.flync_4_ecu.phy.Mii` shall be empty.

        In case of a switch port without integrated PHY: :class:`~flync.flync_4_ecu.phy.Mii` shall be provided with a correct configuration.

    **Parameters**:
        - **name** (str): Name of the Switch Port.
        - **silicon_port_no** (int): Silicon HW port number (vendor-specific).
        - **default_vlan_id** (int): VLAN ID to be added to an untagged frame ingressing on the port.
        - **mii_config** (:class:`~flync.flync_4_ecu.phy.Mii` | :class:`~flync.flync_4_ecu.phy.Rmii` | :class:`~flync.flync_4_ecu.phy.Sgmii` | :class:`~flync.flync_4_ecu.phy.Rgmii` | None): Media-Independent Interface configuration (e.g., MII or RMII).
        - **ptp_config** (:class:`~flync.flync_4_tsn.timesync.PtpConfig` | None): Precision Time Protocol configuration.
        - **ingress_streams** (List[:class:`~flync.flync_4_tsn.qos.Stream`] | None): stream-based IEEE802.1Qci configuration.
        - **traffic_classes** (List[:class:`~flync.flync_4_tsn.qos.TrafficClass`] | None): traffic class definition and traffic shaping configuration on egress port queues.
        - **macsec_config** (:class:`~flync.flync_4_security.macsec.MacsecConfig` | None): MACsec port configuration.
    """

    model_config = {"extra": "forbid"}
    _INSTANCES: ClassVar[Dict[str, "SwitchPort"]] = PrivateAttr(default={})
    _type: Literal['switch_port'] = PrivateAttr()
    name: str
    silicon_port_no: int
    default_vlan_id: int = Field(..., ge=0, le=4095)
    mii_config: Optional[Union[Mii, Rmii, Sgmii, Rgmii]] = pydantic.Field(
        default=None, discriminator="type"
    )
    ptp_config: Optional[PtpConfig] = pydantic.Field(default=None)
    ingress_streams: Optional[List[Stream]] = pydantic.Field(default=[])
    traffic_classes: Optional[List[TrafficClass]] = pydantic.Field(default=[])
    macsec_config: Optional[MacsecConfig] = pydantic.Field(default=None)
    _mdi_config: Union[BaseT1, BaseT1S, BaseT] = PrivateAttr()

    def get_mdi_config(self):
        return self._mdi_config

    def copy_mdi_config_to_switch(self, mdi_config):
        self._mdi_config = mdi_config

    @model_validator(mode="before")
    @classmethod
    def validate_macsec_config(cls, value):
        if "macsec_config" in value and value["macsec_config"] is not None:
            if (
                value["macsec_config"]["mka_enabled"] == False
                and value["macsec_config"]["macsec_mode"] != "disabled"
            ):
                raise ValueError(
                    f" If MKA enabled is false, macsec mode should be disabled.{value['name']}"
                )
            if (
                value["macsec_config"]["life_time"]
                < value["macsec_config"]["hello_time"]
            ):
                raise ValueError(
                    f" Life time should be greater than hello time. {value['name']}"
                )
        return value

    def model_post_init(self, __context):
        self.__class__._INSTANCES[self.name] = self
        self._type = 'switch_port'
        return super().model_post_init(__context)
    
    def get_connected_components(self,flync):
        """
        Return the component connected  to the controller interface.
        """       
        for ecu in flync.ecus:
            for connection in ecu.topology.connections:
                if connection.root.type == 'switch_port_to_controller_interface' and connection.root.ecu_switch_port_name == self.name:
                    return connection.root._iface
                elif connection.root.type == 'switch_to_switch_same_ecu' and connection.root.switch2_port_name == self.name:
                    return connection.root._ecu_switch_port
                elif connection.root.type == 'switch_to_switch_same_ecu' and connection.root.ecu_switch_port_name == self.name:
                    return connection.root._switch2_port
                
                elif connection.root.type == 'ecu_port_to_switch_port' and connection.root.switch_port_name == self.name:
                    return connection.root._ecu_port
                else:
                    continue
        #### can an interface be there without being connected to anything???????
        return None

    def get_switch(self,flync):
        for ecu in flync.ecus:
            for switch in ecu.switches:
                for port in switch.ports:
                    if port.name == self.name:
                        return switch

    def get_multicast_connected_ports(self,address,switch):
        
        for vlan in switch.vlans:
            for addr in vlan.multicast:
                if addr.address == address:
                    if self.name in addr.ports:
                        return addr.ports
        return [] 
    
    
class MulticastGroup(FlyncBaseModel):
    """
    Represents a multicast group configuration.

    **Parameters**:
        - **address** (:class:`IPv4Address` | :class:`IPv6Address`): The multicast IP address. Must be a valid multicast address.
        - **ports** (List[str]): A list of switch port names that are part of the multicast group.
    """

    model_config = {"extra": "forbid"}
    address: Union[IPv4Address, IPv6Address, str]
    ports: List[str]

    @field_validator("address", mode="after")
    @classmethod
    def validate_multicast_ip(cls, value):
        try:
            address = ip_address(value)
        except:
            # Check if MAC address matches the format (xx:xx:xx:xx:xx:xx or xx-xx-xx-xx-xx-xx)
            mac_pattern = re.compile(r"^([0-9a-fA-F]{2}[:\-]){5}[0-9a-fA-F]{2}$")
            if not mac_pattern.match(value):
                raise ValueError(
                    "Invalid multicast MAC address format. It should be xx:xx:xx:xx:xx:xx or xx-xx-xx-xx-xx-xx."
                )
            # Check if the MAC address is unicast (first byte's least significant bit should be 0)
            mac_bytes = value.replace(":", "").replace("-", "")  # Remove separators
            first_byte = int(mac_bytes[:2], 16)  # Convert the first byte to an integer

            if first_byte & 1 == 0:  # If the least significant bit is 1, it's multicast
                raise ValueError(
                    "MAC address must be multicast. The first byte's least significant bit should  be 1."
                )
            return value
        if not address.is_multicast:

            raise ValueError("Address is not a multicast address")
        return value


class VlanEntry(FlyncBaseModel):
    """
    Represents a VLAN entry for a switch.

    **Parameters**:
        - **name** (str): Human-readable name for the VLAN.
        - **id** (int): VLAN ID (0-4095).
        - **default_priority** (int): Default frame priority for the VLAN (0-7).
        - **ports** (List[str]): List of switch port names members of this VLAN.
        - **multicast** (List[:class:`MulticastGroup`] | None): List of multicast group configurations associated with this VLAN.
    """

    model_config = {"extra": "forbid"}
    name: str
    id: int = Field(..., ge=0, le=4095)
    default_priority: int = Field(..., ge=0, le=7)
    ports: List[str]
    multicast: Optional[List[MulticastGroup]] = pydantic.Field(default=[])


@register_flync_model(pattern="*ecus/*/switches/*", multiple=True)
class Switch(FlyncBaseModel, UniqueName):
    """
    Represents a network switch with VLAN and port configuration.

    **Parameters**:
        - **name** (str): Name of the switch.
        - **ports** (List[:class:`SwitchPort`]): List of external (connected to ECU Ports) or internal (connected to internal ECU interfaces) switch ports.
        - **vlans** (List[:class:`VlanEntry`]): List of VLAN entries configured on the switch.
        - **host_controller** (:class:`~flync.flync_4_ecu.controller.ControllerInterface`] | None): Switch Host Controller configuration.
    """

    model_config = {"extra": "forbid"}
    name: str
    ports: List[SwitchPort]
    vlans: List[VlanEntry]
    host_controller: Optional[ControllerInterface] = pydantic.Field(default=None)

    @model_validator(mode="after")
    def validate(self):
        """
        Validate the QOS services defined on the switch port.
        """
        for port in self.ports:
            if port.traffic_classes:
                for tr in port.traffic_classes:

                    # Verify CBS shaper parameters
                    if (
                        tr.selection_mechanisms
                        and tr.selection_mechanisms.type == "cbs"
                        and port.mii_config
                    ):
                        idleslope = tr.selection_mechanisms.idleslope
                        if idleslope > port.mii_config.speed * 1000:
                            raise ValueError(
                                f"Idleslope cannot be more than link speed. Port {port.name}"
                            )
                        hilimit = tr.selection_mechanisms.hilimit
                        lolimit = tr.selection_mechanisms.lolimit
                        if (hilimit - lolimit) * 1000 < 1522:

                            raise ValueError(
                                f"Hilimit - lolimit should be greater than max frame size. Port {port.name} "
                            )
                        hilimit_ceil = idleslope / (port.mii_config.speed * 1000) * 1522
                        if hilimit > hilimit_ceil:
                            raise ValueError(
                                f"Hilimit should be less than (IdleSlope / LinkRate) * MaxFrameSize {hilimit_ceil}"
                            )
                        lolimit_ceil = (
                            (idleslope - port.mii_config.speed * 1000)
                            / (port.mii_config.speed * 1000)
                            * 1522
                        )
                        if lolimit < lolimit_ceil:
                            raise ValueError(
                                f"Lolimit should be greater  than (sendslope / LinkRate) * MaxFrameSize {lolimit_ceil}"
                            )

                    # Check if internal priority value of traffic classes is defined in ingress streams
                    if tr.internal_priority_values:
                        for iv in tr.internal_priority_values:
                            found_stream = False
                            for port_find in self.ports:
                                if port_find.ingress_streams:
                                    for str in port_find.ingress_streams:
                                        if str.ipv == iv:
                                            found_stream = True
                            if not found_stream:
                                raise ValueError(
                                    f"Not able to find any streams with internal priority values {iv}. Traffic class {tr.name}"
                                )
                    # Check if the shaper is ATS, the instance is defined on some port on ingress
                    if (
                        tr.selection_mechanisms
                        and tr.selection_mechanisms.type == "ats"
                    ):
                        found_ats = False
                        for port_find in self.ports:
                            if port_find.ingress_streams:
                                for str in port_find.ingress_streams:
                                    if str.ats:
                                        found_ats = True
                        if not found_ats:
                            raise ValueError(
                                f"No ATS Instance found for traffic class {tr.name}"
                            )

        # Verify frame filters in streams are valid.
        for port in self.ports:
            if port.ingress_streams:
                for ing in port.ingress_streams:
                    for str in ing.stream_identification:
                        if (
                            str.src_mac is None
                            and str.dst_mac is None
                            and str.vlan_tagged is None
                            and str.vlanid is None
                            and str.pcp is None
                            and str.src_ipv4 is None
                            and str.src_ipv6 is None
                            and str.dst_ipv4 is None
                            and str.dst_ipv6 is None
                            and str.protocol is None
                            and str.src_port is None
                            and str.dst_port is None
                        ):
                            raise ValueError(
                                f"At least one of the field in Frame filter should be present. Stream {ing.name} Port {port.name}"
                            )
                        # if not str.protocol and  str.src_port:
                        #     raise ValueError(f"if source port is set, then protocol should also be set.Stream {ing.name} Port {port.name}")
                        # if not str.protocol and  str.dst_port:
                        #     raise ValueError(f"if destination port is set, then protocol should also be set.Stream {ing.name} Port {port.name}")

                    # Verify that the policer configuration is valid
                    if ing.policer:
                        if ing.policer.cbs < ing.max_sdu_size:
                            raise ValueError(
                                f" CBS should be greater than max frame size. Ingress stream {ing.name}"
                            )
                        if (
                            ing.policer.type == "single_rate_three_color"
                            or ing.policer.type == "double_rate_three_color"
                        ):
                            if ing.policer.ebs < ing.max_sdu_size:

                                raise ValueError(
                                    f" EBS should be greater than max frame size. Ingress stream {ing.name}"
                                )
                            if ing.policer.ebs < ing.policer.cbs:
                                raise ValueError(f" EBS should be greater than CBS. Ingress stream {ing.name}")
        return self    
    
    def get_port_by_name(self,name):
        for port in self.ports:
            if port.name == name:
                return port          
                          