from pydantic import BaseModel, field_validator, Field, ConfigDict, PrivateAttr
import typing
import logging
from typing import List, Optional, Union, Literal, ClassVar, Dict
from enum import Enum
from ipaddress import IPv4Address, IPv6Address, IPv4Network, IPv6Network
import pydantic
import re
import yaml
import os
from pathlib import Path
import pydantic_yaml

class FlyncBaseModel(BaseModel):
    _logger: logging.Logger = pydantic.PrivateAttr(default=None)

    @property
    def logger(self):
        return self._logger

    def model_post_init(self, __context):
        self._logger = logging.getLogger(self.__class__.__name__)
        return super().model_post_init(__context)

"""This Flync Configuration Factory parses, validates and fills the FLYNC class configuration factory"""

# FLYNC CONF BASE CLASSES
# ********************************
# BASE CLASS FOR MDI CONFIG. 
"""Applicable in:
    - ECU Port Configuration: if External PHYs are used.
    - Controller Interfaces/Switch Ports: if integrated PHYs are used on Controller or Switch."""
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

# BASE CLASS FOR PTP CONFIG
class PtpConfig(FlyncBaseModel):
    profile: str
    mode: typing.Literal["grandmaster", "time_receiver", "time_transmitter"] = pydantic.Field()

# BASE CLASSES FOR EGRESS QoS CONFIG
class CbsShaper(FlyncBaseModel):
    type: typing.Literal["cbs"] = pydantic.Field(default="cbs")
    idleslope: int = pydantic.Field(..., ge=0, le=1000000000)
    hilimit: int = pydantic.Field(..., ge=0, le=1000000000)
    lolimit: int = pydantic.Field(..., ge=-1000000000, le=0)

class AtsShaper(FlyncBaseModel):
    type: typing.Literal["ats"] = pydantic.Field(default="ats")


class TrafficClass(FlyncBaseModel):
    name: str
    priority: int = pydantic.Field(..., ge=1, le=8)
    pcp_values: List[int] = pydantic.Field()
    shaper: Optional[Union[CbsShaper, AtsShaper]] = pydantic.Field(discriminator="type")

    @field_validator('pcp_values', mode='after')
    @classmethod
    def validate_values(cls, v):
        if any(not (0 <= item <= 7) for item in v):
            raise ValueError('All values must be between 0 and 7')

class StrictPrioScheduler(FlyncBaseModel):
    type: typing.Literal["strict_prio"] = pydantic.Field(default="strict_prio")
    input_traffic_classes: List[str] = pydantic.Field([])
    output_traffic_classes: Optional[List[str]] = pydantic.Field([])
    

class WeightedRoundRobinScheduler(FlyncBaseModel):
    type: typing.Literal["wrr"] = pydantic.Field(default="wrr")
    parameter: typing.Any
    input_traffic_classes: List[str] = pydantic.Field([])
    output_traffic_classes: Optional[List[str]] = pydantic.Field([])

class Scheduler(FlyncBaseModel):
    id: int = pydantic.Field(..., gt=0)
    type: Union[StrictPrioScheduler, WeightedRoundRobinScheduler] = pydantic.Field()


class PortEgressQosConfig(FlyncBaseModel):
    port: str
    traffic_classes: List[TrafficClass]
    schedulers: List[Scheduler]

class EgressQosConfig(FlyncBaseModel):
    qos_per_egress_port: List[PortEgressQosConfig]

# BASE CLASSES FOR INGRESS QoS CONFIG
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
    src_mac: Optional[MacAddressFilter] = pydantic.Field()
    dst_mac: Optional[MacAddressFilter] = pydantic.Field()
    vlan_id: Optional[int] = pydantic.Field()
    pcp: Optional[int] = pydantic.Field()
    src_ip: Optional[IpAddressFilter] = pydantic.Field()
    dst_ip: Optional[IpAddressFilter] = pydantic.Field()
    transport_protocol: Optional[typing.Literal["udp", "tcp"]] = pydantic.Field()
    src_port: Optional[TransportPortFilter] = pydantic.Field()
    dst_port: Optional[TransportPortFilter] = pydantic.Field()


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

class Policer(FlyncBaseModel):
    type: Union[SingleRateTwoColorMarker, SingleRateThreeColorMarker, DoubleRateThreeColorMarker] = pydantic.Field(discriminator='type')

class QciStream(FlyncBaseModel):
    name: str
    match_criteria: List[FrameFilter] = pydantic.Field([])
    policer: Optional[Policer]


class PortIngressQosConfig(FlyncBaseModel):
    port: str
    streams: List[QciStream] = pydantic.Field([])

class IngressQosConfig(FlyncBaseModel):
    qos_per_ingress_port: List[PortIngressQosConfig]

# BASE CLASSES FOR ECU PORT CONFIG
class EcuPort(FlyncBaseModel):
    _INSTANCES: ClassVar[Dict[str, "EcuPort"]] = PrivateAttr(default={})
    _FOLDER_NAME: ClassVar[str] = 'Ports'
    type: Literal['Port'] = 'Port'
    name: str
    mdi_config: Union[BaseT1, BaseT1S] = pydantic.Field(default_factory=BaseT1, discriminator='mode')
    mii_config: Optional[Union[Mii, Rmii, Sgmii, Rgmii]] = pydantic.Field(default=None, discriminator='type')
    _ecu: 'Ecu' = pydantic.PrivateAttr(default=None)

    @property
    def ecu(self) -> 'Ecu':
        return self._ecu

    def validate(self, ecu: 'Ecu'):
        self._ecu = ecu

    def model_post_init(self, __context):
        EcuPort._INSTANCES[self.name] = self
        return super().model_post_init(__context)

    @classmethod
    def parse_folder(cls, root):
        os.path.join(root, cls._FOLDER_NAME)

# BASE CLASSES FOR CONTROLLER CONFIG
class Ipv4AddressEntry(FlyncBaseModel):
    address: IPv4Address = pydantic.Field()
    ipv4netmask: IPv4Address = pydantic.Field()

class Ipv6AddressEntry(FlyncBaseModel):
    address: IPv6Address = pydantic.Field()
    ipv6prefix: int = pydantic.Field(..., ge=0, le=128)


class VirtualControllerInterface(FlyncBaseModel):
    name: str
    vlanid: int = Field(..., ge=0, le=4095)
    addresses: List[Union[Ipv4AddressEntry, Ipv6AddressEntry]] = pydantic.Field(..., min_length=1)
    multicast: Optional[List[Union[IPv4Address, IPv6Address]]] = pydantic.Field([])

    @field_validator('multicast', mode='after')
    @classmethod
    def validate_multicast_ip(cls, val_list):
        for val in val_list:
            if val and not val.is_multicast:
                raise ValueError("Address must be a Multicast Address. Unicast provided")
    
class ControllerInterface(FlyncBaseModel):
    _INSTANCES: ClassVar[Dict[str, "ControllerInterface"]] = PrivateAttr(default={})
    name: str
    mac_address: str
    mii_config: Optional[Union[Mii, Rmii, Sgmii, Rgmii]] = pydantic.Field(default=None, discriminator='type')
    virtual_interfaces: List[VirtualControllerInterface]
    ptp_config: Optional[PtpConfig] = pydantic.Field()

    @field_validator('mac_address')
    @classmethod
    def validate_mac_address(cls, value):
        # Check if MAC address matches the format (xx:xx:xx:xx:xx:xx or xx-xx-xx-xx-xx-xx)
        mac_pattern = re.compile(r'^([0-9a-fA-F]{2}[:\-]){5}[0-9a-fA-F]{2}$')
        if not mac_pattern.match(value):
            raise ValueError("Invalid MAC address format. It should be xx:xx:xx:xx:xx:xx or xx-xx-xx-xx-xx-xx.")
        # Check if the MAC address is unicast (first byte's least significant bit should be 0)
        mac_bytes = value.replace(":", "").replace("-", "")  # Remove separators
        first_byte = int(mac_bytes[:2], 16)  # Convert the first byte to an integer
        
        if first_byte & 1 != 0:  # If the least significant bit is 1, it's multicast
            raise ValueError("MAC address must be unicast. The first byte's least significant bit should be 0.")
        return value


class Controller(FlyncBaseModel):
    type: Literal['Controller'] = 'Controller'
    name: str
    interfaces: List[ControllerInterface]
    model_config = ConfigDict(extra='forbid')

    
# BASE CLASSES FOR SWITCH CONFIG

class SwitchPort(FlyncBaseModel):
    _INSTANCES: ClassVar[Dict[str, "SwitchPort"]] = PrivateAttr(default={})
    
    name: str
    silicon_port_no: int
    default_vlan_id: int = Field(..., ge=0, le=4095)
    mii_config: Optional[Union[Mii, Rmii, Sgmii, Rgmii]] = pydantic.Field(default=None, discriminator='type')
    ptp_config: Optional[PtpConfig] = pydantic.Field()

    
    def model_post_init(self, __context):
        self.__class__._INSTANCES[self.name] = self
        return super().model_post_init(__context)

class MulticastGroup(FlyncBaseModel):
    address: Union[IPv4Address, IPv6Address]
    ports: List[str]

    @field_validator("address", mode="after")
    @classmethod
    def validate_multicast_ip(cls, value):
        if not value.is_multicast:
            raise ValueError('Address is not a multicast address')


class VlanEntry(FlyncBaseModel):
    name: str
    id: int = Field(..., ge=0, le=4095)
    default_priority: int = Field(..., ge=0, le=7)
    ports: List[str]
    multicast: Optional[List[MulticastGroup]] = pydantic.Field(default=[])


class Switch(FlyncBaseModel):
    name: str
    ports: List[SwitchPort]
    internal_ports: List[SwitchPort]
    vlans: List[VlanEntry]



# BASE CLASSES FOR INTERNAL TOPOLOGY

class InternalConnection(FlyncBaseModel):
    type: str
    id: str
    component1_name: typing.Optional[str] = None
    component2_name: typing.Optional[str] = None
    _ecu: 'Ecu' = pydantic.PrivateAttr(default=None)

    def validate(self, ecu: 'Ecu'):
        self._ecu = ecu

class EcuPortToXConnection(InternalConnection):
    ecu_port_name: str = pydantic.Field(alias='ecu_port')
    _ecu_port: EcuPort = pydantic.PrivateAttr(default=None)

    @property
    def ecu_port(self) -> EcuPort:
        return self._ecu_port
    
    @ecu_port.setter
    def ecu_port(self, val: EcuPort):
        """
        this allows me to do <connection>.ecu_port = <some-other-port>
        """
        # we would have to make sure that "val" is a child of "our" Ecu --> run validation on assignment
        self.ecu_port_name = val.name
        self._ecu_port = val
        self.validate(self._ecu)

    def validate(self, ecu: 'Ecu'):
        self._ecu_port = {p.name: p for p in ecu.ports}[self.ecu_port_name]
        return super().validate(ecu)

class SwitchPortToXConnection(InternalConnection):
    ecu_switch_port_name: str = pydantic.Field(alias='switch_port')
    _ecu_switch_port: SwitchPort = pydantic.PrivateAttr(default=None)

    @property
    def ecu_switch_port(self) -> SwitchPort:
        return self._ecu_switch_port
    
    @ecu_switch_port.setter
    def ecu_switch_port(self, val: SwitchPort):
        """
        this allows me to do <connection>.ecu_switch_port = <some-other-port>
        """
        # we would have to make sure that "val" is a child of "our" Ecu --> run validation on assignment
        self.ecu_switch_port_name = val.name
        self._ecu_switch_port = val
        self.validate(self._ecu)

    def validate(self, ecu: 'Ecu'):
        self._ecu_switch_port = {p.name: p for p in ecu.get_all_switch_internal_ports()}[self.ecu_switch_port_name]
        return super().validate(ecu)

class EcuPortToSwitchPort(EcuPortToXConnection):
    type: typing.Literal["ecu_port_to_switch_port"] = pydantic.Field("ecu_port_to_switch_port")
    
    switch_port_name: str = pydantic.Field(alias='switch_port')

    _switch_port: SwitchPort = pydantic.PrivateAttr(default=None)

    @property
    def switch_port(self) -> SwitchPort:
        return self._switch_port

    def validate(self, ecu: 'Ecu'):
        super().validate(ecu)
        self._switch_port = {s.name: s for s in ecu.get_all_switch_external_ports()}[self.switch_port_name]
        
        mii_port = self.ecu_port.mii_config
        mii_sw_port = self.switch_port.mii_config

        # Look for wrong config variants: neither external or internal PHYs used
        if (not mii_port or mii_port is None) and (mii_sw_port and mii_sw_port is not None):
            raise ValueError(f"Invalid MII config in connection {self.id}: {self.ecu_port_name} ↔ {self.switch_port_name} which is not correct neither for external or internal PHY variants.")
        if (mii_port and mii_port is not None) and (not mii_sw_port or mii_sw_port is None):
            raise ValueError(f"Invalid MII config in connection {self.id}: {self.ecu_port_name} ↔ {self.switch_port_name} which is not correct neither for external or internal PHY variants.")
        
        # External PHY is used for this connection
        if (mii_port and mii_port is not None) and (mii_sw_port and mii_sw_port is not None):
            if mii_port.mode == mii_sw_port.mode:
                    raise ValueError(f"Incompatible MII Mode: {self.ecu_port.name} ({mii_port.mode}) ↔ {self.switch_port.name}({mii_sw_port.mode})")
            if mii_port.speed != mii_sw_port.speed:
                    raise ValueError(f"Incompatible MII Speed: {self.ecu_port.name} ({mii_port.speed}) ↔ {self.switch_port.name}({mii_sw_port.speed})")
            if mii_port.type != mii_sw_port.type:
                    raise ValueError(f"Incompatible MII Type: {self.ecu_port.name} ({mii_port.type}) ↔ {self.switch_port.name}({mii_sw_port.type})")
            
            self.logger.info(f"MII Config for connection {self.id} of ECU '{ecu.name}' using an external PHY are correct and compatible")
            
        # Internal PHY on the controller side is used for this connection
        if (not mii_port or mii_port is None) and (not mii_sw_port or mii_sw_port is None):
            self.logger.info(f"MII Config for connection {self.id} of ECU '{ecu.name}' using an internal PHY are correct and compatible")


class EcuPortToControllerInterface(EcuPortToXConnection):
    type: typing.Literal["ecu_port_to_controller_interface"] = pydantic.Field("ecu_port_to_controller_interface")

    _iface: ControllerInterface = pydantic.PrivateAttr(default=None)
    iface_name: str = pydantic.Field(alias="controller_interface")

    @property
    def iface(self) -> ControllerInterface:
        return self._iface
    
    def validate(self, ecu: 'Ecu'):
        self._iface = {c.name: c for c in ecu.get_all_interfaces()}[self.iface_name]
        super().validate(ecu)

        '''Validation of the MII compatibility of the connection'''

        mii_port = self.ecu_port.mii_config
        mii_iface = self.iface.mii_config

        # Case: Invalid config (only one has MII Config, neither purely external nor internal PHY)
        if (mii_port is None and mii_iface is not None) or (mii_port is not None and mii_iface is None):
            raise ValueError(f"Invalid MII config in connection {self.id}: {self.ecu_port.name} ↔ {self.iface.name} (MII mismatch for PHY type).")

        # Case: External PHY - both must have MII Config and be compatible
        if mii_port and mii_iface:
            if mii_port.mode == mii_iface.mode:
                raise ValueError(f"Incompatible MII Mode: {self.ecu_port.name} ({mii_port.mode}) ↔ {self.iface.name} ({mii_iface.mode})")
            if mii_port.speed != mii_iface.speed:
                raise ValueError(f"Incompatible MII Speed: {self.ecu_port.name} ({mii_port.speed}) ↔ {self.iface.name} ({mii_iface.speed})")
            if mii_port.type != mii_iface.type:
                raise ValueError(f"Incompatible MII Type: {self.ecu_port.name} ({mii_port.type}) ↔ {self.iface.name} ({mii_iface.type})")

            self.logger.info(f"MII Config for connection {self.id} of ECU '{ecu.name}' using an external PHY are correct and compatible.")

        # Case: Internal PHY - neither should have MII Config
        if not mii_port and not mii_iface:
            self.logger.info(f"MII Config for connection {self.id} of ECU '{ecu.name}' using an internal PHY are correct and compatible.")
        


class SwitchPortToControllerInterface(SwitchPortToXConnection):
    type: typing.Literal["switch_port_to_controller_interface"] = pydantic.Field("switch_port_to_controller_interface")

    _iface: ControllerInterface = pydantic.PrivateAttr(default=None)
    iface_name: str = pydantic.Field(alias="controller_interface")

    @property
    def iface(self) -> ControllerInterface:
        return self._iface
    
    def validate(self, ecu: 'Ecu'):
        self._iface = {c.name: c for c in ecu.int()}[self.iface_name]
        super().validate(ecu)
        mii_switch_port = self.ecu_switch_port.mii_config
        mii_iface = self.iface.mii_config

        # Case: Correct - both must have MII Config and be compatible
        if mii_switch_port and mii_iface:
            if mii_switch_port.mode == mii_iface.mode:
                raise ValueError(f"Incompatible MII Mode: {self.ecu_switch_port.name} ({mii_switch_port.mode}) ↔ {self.iface.name} ({mii_iface.mode})")
            if mii_switch_port.speed != mii_iface.speed:
                raise ValueError(f"Incompatible MII Speed: {self.ecu_switch_port.name} ({mii_switch_port.speed}) ↔ {self.iface.name} ({mii_iface.speed})")
            if mii_switch_port.type != mii_iface.type:
                raise ValueError(f"Incompatible MII Type: {self.ecu_switch_port.name} ({mii_switch_port.type}) ↔ {self.iface.name} ({mii_iface.type})")

            self.logger.info(f"MII Config for connection {self.id} of ECU '{ecu.name}' are correct and compatible.")

        # Case: Not correct MII config
        if not mii_switch_port or not mii_iface:
            raise ValueError(f"Invalid MII config in connection {self.id}: {self.ecu_switch_port.name} ↔ {self.iface.name} (MII configuration missing).")

class SwitchPortToInternalCpu(SwitchPortToXConnection):
    type: typing.Literal["switch_port_to_internal_cpu"] = pydantic.Field("switch_port_to_internal_cpu")

    _iface: ControllerInterface = pydantic.PrivateAttr(default=None)
    iface_name: str = pydantic.Field(alias="internal_cpu_interface")

    @property
    def iface(self) -> ControllerInterface:
        return self._iface
    
    def validate(self, ecu: 'Ecu'):
        self._iface = {c.name: c for c in ecu.get_all_interfaces()}[self.iface_name]
        super().validate(ecu)
        mii_switch_port = self.ecu_switch_port.mii_config
        mii_iface = self.iface.mii_config

        # Case: Not correct MII config
        if mii_switch_port or mii_iface:
            raise ValueError(f"Invalid MII config in connection {self.id}: {self.ecu_switch_port.name} ↔ {self.iface.name} (MII Config must be empty).")

class SwitchPortToSwitchPort(SwitchPortToXConnection):
    type: typing.Literal["switch_to_switch_same_ecu"] = pydantic.Field("switch_to_switch_same_ecu")

    _switch2_port: SwitchPort = pydantic.PrivateAttr(default=None)
    switch2_port_name: str = pydantic.Field(alias="switch2_port")

    @property
    def switch2_port(self) -> SwitchPort:
        return self._switch2_port
    
    def validate(self, ecu: 'Ecu'):
        self._switch2_port = {c.name: c for c in ecu.get_all_switch_internal_ports()}[self.switch2_port_name]
        super().validate(ecu)
        mii_switch_port = self.ecu_switch_port.mii_config
        mii_switch2_port = self.switch2_port.mii_config

        # Case: Correct - both must have MII Config and be compatible
        if mii_switch_port and mii_switch2_port:
            if mii_switch_port.mode == mii_switch2_port.mode:
                raise ValueError(f"Incompatible MII Mode: {self.ecu_switch_port.name} ({mii_switch_port.mode}) ↔ {self.switch2_port.name} ({mii_switch2_port.mode})")
            if mii_switch_port.speed != mii_switch2_port.speed:
                raise ValueError(f"Incompatible MII Speed: {self.ecu_switch_port.name} ({mii_switch_port.speed}) ↔ {self.switch2_port.name} ({mii_switch2_port.speed})")
            if mii_switch_port.type != mii_switch2_port.type:
                raise ValueError(f"Incompatible MII Type: {self.ecu_switch_port.name} ({mii_switch_port.type}) ↔ {self.switch2_port.name} ({mii_switch2_port.type})")

            self.logger.info(f"MII Config for connection {self.id} of ECU '{ecu.name}' are correct and compatible.")

        # Case: Not correct MII config
        if not mii_switch_port or not mii_switch2_port:
            raise ValueError(f"Invalid MII config in connection {self.id}: {self.ecu_switch_port.name} ↔ {self.switch2_port.name} (MII configuration missing).")
        
class ControllerInterfaceToControllerInterface(InternalConnection):
    type: typing.Literal["controller_interface_to_controller_interface"] = pydantic.Field("controller_interface_to_controller_interface")
    ecu_iface1_name: str = pydantic.Field(alias='controller_interface1')
    _ecu_iface1: ControllerInterface = pydantic.PrivateAttr(default=None)

    ecu_iface2_name: str = pydantic.Field(alias='controller_interface2')
    _ecu_iface2: ControllerInterface = pydantic.PrivateAttr(default=None)

    @property
    def ecu_iface1(self) -> ControllerInterface:
        return self._ecu_iface1
    
    @ecu_iface1.setter
    def ecu_iface1(self, val: ControllerInterface):
        """
        this allows me to do <connection>.ecu_iface1 = <some-other-port>
        """
        # we would have to make sure that "val" is a child of "our" Ecu --> run validation on assignment
        self.ecu_iface1_name = val.name
        self._ecu_iface1 = val
        self.validate(self._ecu)

    @property
    def ecu_iface2(self) -> ControllerInterface:
        return self._ecu_iface2
    
    @ecu_iface2.setter
    def ecu_iface2(self, val: ControllerInterface):
        """
        this allows me to do <connection>.ecu_iface2 = <some-other-port>
        """
        # we would have to make sure that "val" is a child of "our" Ecu --> run validation on assignment
        self.ecu_iface2_name = val.name
        self._ecu_iface2 = val
        self.validate(self._ecu)

    def validate(self, ecu: 'Ecu'):
        self._ecu_iface1 = {p.name: p for p in ecu.get_all_interfaces()}[self.ecu_iface1_name]
        self._ecu_iface2 = {p.name: p for p in ecu.get_all_interfaces()}[self.ecu_iface2_name]
        super().validate(ecu)
    
        mii_iface1 = self.ecu_iface1.mii_config
        mii_iface2 = self.ecu_iface2.mii_config

        # Case: Correct - both must have MII Config and be compatible
        if mii_iface1 and mii_iface2:
            if mii_iface1.mode == mii_iface2.mode:
                raise ValueError(f"Incompatible MII Mode: {self.ecu_iface1.name} ({mii_iface1.mode}) ↔ {self.ecu_iface2.name} ({mii_iface2.mode})")
            if mii_iface1.speed != mii_iface2.speed:
                raise ValueError(f"Incompatible MII Speed: {self.ecu_iface1.name} ({mii_iface1.speed}) ↔ {self.ecu_iface2.name} ({mii_iface2.speed})")
            if mii_iface1.type != mii_iface2.type:
                raise ValueError(f"Incompatible MII Type: {self.ecu_iface1.name} ({mii_iface1.type}) ↔ {self.ecu_iface2.name} ({mii_iface2.type})")

            self.logger.info(f"MII Config for connection {self.id} of ECU '{ecu.name}' are correct and compatible.")

        # Case: Not correct MII config
        if not mii_iface1 or not mii_iface2:
            raise ValueError(f"Invalid MII config in connection {self.id}: {self.ecu_iface1.name} ↔ {self.ecu_iface2.name} (MII configuration missing).")
    
class InternalConnectionUnion(pydantic.RootModel):
    root: Union[EcuPortToSwitchPort, EcuPortToControllerInterface, SwitchPortToControllerInterface, 
                            SwitchPortToInternalCpu, SwitchPortToSwitchPort, ControllerInterfaceToControllerInterface] = pydantic.Field(discriminator='type')

class InternalTopology(FlyncBaseModel):
    connections: List[InternalConnectionUnion] = pydantic.Field([])

    def get_all_connections(self):
        return self.connections

# BASE CLASS for ECU CONFIG
class Ecu(FlyncBaseModel):
    name: str
    ports: typing.List[EcuPort] = pydantic.Field(min_length=1)
    controllers: List[Controller]
    switches: Optional[List[Switch]]
    topology: InternalTopology

    @pydantic.model_validator(mode='after')
    def post_validation(self, info):
        """
        allows the children attributes to access ._ecu
        """
        [setattr(p, '_ecu', self) for p in self.ports]
        [c.root.validate(self) for c in self.topology.connections]
        return self

    @classmethod
    def load_from_folder(cls, ecu_name: str, base_dir: Path) -> "Ecu":
        """Load ECU data from its folder."""
        logger = logging.getLogger(cls.__name__).getChild('load_from_folder')
        ecu_path = base_dir / "ECUs" / ecu_name
        controllers_path = ecu_path / "Controllers"
        switches_path = ecu_path / "Switches"
        ecu_ports_path = ecu_path / "Ports"
        int_topology_path = ecu_path / "Topology"

        logger.info(f"\nLoading ECU: {ecu_name}")
        logger.info(f"Checking directory: {ecu_path.resolve()}")
        logger.info(f"Controllers: {controllers_path.resolve()} (Exists? {controllers_path.exists()})")
        logger.info(f"Ports: {ecu_ports_path.resolve()} (Exists? {ecu_ports_path.exists()})")
        logger.info(f"Switches: {switches_path.resolve()} (Exists? {switches_path.exists()})")
        logger.info(f"Internal Topology: {int_topology_path.resolve()} (Exists? {int_topology_path.exists()})")
        import yaml
        # Parse ECU Ports (Single File Expected)
        if ecu_ports_path.exists():
            yaml_files = list(ecu_ports_path.glob("*.yaml")) + list(ecu_ports_path.glob("*.yml"))
            logger.info(f"Found ECU Port files: {[f.name for f in yaml_files]}")

            if yaml_files:
                with open(yaml_files[0], "r", encoding="utf-8") as file:
                    data = yaml.load(file, yaml.SafeLoader)
                    ecu_ports = data.get("ports", [])

        logger.info(f"Parsed ECU Ports: {ecu_ports}")

        # Parse Switches (Multiple Files Possible)
        switches = []
        if switches_path.exists():
            yaml_files = list(switches_path.glob("*.yaml")) + list(switches_path.glob("*.yml"))
            logger.info(f"Found Switch files: {[f.name for f in yaml_files]}")
            if yaml_files:
                for file in yaml_files:
                    with open(file, "r", encoding="utf-8") as f:
                        switch = yaml.load(f, yaml.SafeLoader)
                        logger.info(f"Parsed Switch: {switch}")
                        switches.append(switch)

        # Parse Internal Topology (Single File Expected)
        int_topology = None
        if int_topology_path.exists():
            yaml_files = list(int_topology_path.glob("*.yaml")) + list(int_topology_path.glob("*.yml"))
            logger.info(f"Found Internal Topology files: {[f.name for f in yaml_files]}")
            if yaml_files:
                with open(yaml_files[0], "r", encoding="utf-8") as file:
                        int_topology = yaml.load(file, yaml.SafeLoader)
                logger.info(f"Parsed Internal Topology: {int_topology}")

        # Parse Controllers (Multiple Files Possible)
        controllers = []
        if controllers_path.exists():
            yaml_files = list(controllers_path.glob("*.yaml")) + list(controllers_path.glob("*.yml"))
            logger.info(f"Found Controller files: {[f.name for f in yaml_files]}")
            for file in yaml_files:
                    with open(file, "r", encoding="utf-8") as f:
                        controller = yaml.load(f, yaml.SafeLoader)
                        logger.info(f"Parsed Controller: {controller}")
                        controllers.append(controller)

        ecu = cls.model_validate(
            dict(
                name=ecu_name,
                controllers=controllers,
                ports=ecu_ports,
                switches=switches if switches else None,  # Avoid empty lists if no switches
                topology=int_topology
            )
        )

        logger.info(f"Finished Parsing ECU: {ecu_name}")
        return ecu
    
    def get_all_controllers(self):
        """Return a list of all controllers of the ECU."""
        return self.controllers
    
    def get_all_ports(self):
        """Return a list of all ports of the ECU."""
        return self.ports
    
    def get_all_switches(self):
        """Return a list of all switches of the ECU."""
        return self.switches
    
    def get_internal_topology(self):
        """Return a list of all switches of the ECU."""
        return self.topology
    
    def get_all_interfaces(self):
        """Return a list of all physical interfaces of the ECU."""
        interfaces = []
        for controller in self.controllers:
            for iface in controller.interfaces:
                if iface:
                    interfaces.append(iface)
        return interfaces if interfaces else None
    
    def get_all_switch_external_ports(self) -> List[SwitchPort]:
        """Return a list of all external ports of the ECU."""
        ext_ports = []
        for switch in self.switches:
            for port in switch.ports:
                if port:
                    ext_ports.append(port)
        return ext_ports
    
    def get_all_switch_internal_ports(self) -> List[SwitchPort]:
        """Return a list of all internal ports of the ECU."""
        int_ports = []
        for switch in self.switches:
            for port in switch.internal_ports:
                if port:
                    int_ports.append(port)
        return int_ports
    


# BASE CLASSES FOR SYSTEM TOPOLOGY


class ExternalConnection(FlyncBaseModel):
    type: typing.Literal["ecu_port_to_ecu_port"] = pydantic.Field(default="ecu_port_to_ecu_port")
    id: str
    ecu1_port_name: str = pydantic.Field(alias="ecu1_port")
    ecu2_port_name: str = pydantic.Field(alias="ecu2_port")

    _ecu1_port: EcuPort = pydantic.PrivateAttr(default=None)
    _ecu2_port: EcuPort = pydantic.PrivateAttr(default=None)

    @property
    def ecu1_port(self) -> EcuPort:
        return self._ecu1_port

    @property
    def ecu2_port(self) -> EcuPort:
        return self._ecu2_port

    _system_topology: 'SystemTopology' = pydantic.PrivateAttr(default=None)

    def validate(self, flync_model: 'FlyncModel', system_topology: 'SystemTopology'):
        self._system_topology = system_topology
        self._ecu1_port = flync_model.get_all_ecu_ports_by_name()[self.ecu1_port_name]
        self._ecu2_port = flync_model.get_all_ecu_ports_by_name()[self.ecu2_port_name]
    
        mdi_ecu1_port = self.ecu1_port.mdi_config
        mdi_ecu2_port = self.ecu2_port.mdi_config

        # If no MDI config exists, error
        if not mdi_ecu1_port or not mdi_ecu2_port:
            raise ValueError(f"One or both ports missing MDI config: {self.ecu1_port.ecu.name}:{self.ecu1_port_name}, {self.ecu2_port.ecu.name}:{self.ecu2_port_name}")
        # Check mdi mode
        if mdi_ecu1_port.mode != mdi_ecu2_port.mode:
            raise ValueError(f"Incompatible MDI Mode: {self.ecu1_port.ecu.name}:{self.ecu1_port_name} ({mdi_ecu1_port.mode}) ↔ {self.ecu2_port.ecu.name}:{self.ecu2_port_name} ({mdi_ecu2_port.mode})")
        # Check mdi speed
        if mdi_ecu1_port.speed != mdi_ecu2_port.speed:
            raise ValueError(f"Incompatible MDI Speed: {self.ecu1_port.ecu.name}:{self.ecu1_port_name} ({mdi_ecu1_port.speed}) ↔ {self.ecu2_port.ecu.name}:{self.ecu2_port_name} ({mdi_ecu2_port.speed})")

        # Check mdi duplex mode
        if mdi_ecu1_port.duplex != mdi_ecu2_port.duplex:
            raise ValueError(f"Incompatible MDI Duplex Mode: {self.ecu1_port.ecu.name}:{self.ecu1_port_name} ({mdi_ecu1_port.duplex}) ↔ {self.ecu2_port.ecu.name}:{self.ecu2_port_name} ({mdi_ecu2_port.duplex})")

        # Check mdi role (should be complementary, e.g., MASTER ↔ SLAVE)
        if mdi_ecu1_port.role == mdi_ecu2_port.role:
            raise ValueError(f"Incompatible MDI Roles: {self.ecu1_port.ecu.name}:{self.ecu1_port_name} ({mdi_ecu1_port.role}) ↔ {self.ecu2_port.ecu.name}:{self.ecu2_port_name} ({mdi_ecu2_port.role})")

        # Check mdi autonegotiation
        if mdi_ecu1_port.autonegotiation != mdi_ecu2_port.autonegotiation:
            raise ValueError(f"Incompatible MDI Autonegotiation: {self.ecu1_port.ecu.name}:{self.ecu1_port_name} ({mdi_ecu1_port.autonegotiation}) ↔ {self.ecu2_port.ecu.name}:{self.ecu2_port_name} ({mdi_ecu2_port.autonegotiation})")
        # Check mdi speed

        self.logger.info(f"Connection {self.id} passed MDI compatibility check.")

class SystemTopology(FlyncBaseModel):
    connections: List[ExternalConnection] = pydantic.Field([])
    _flync_model: 'FlyncModel' = pydantic.PrivateAttr(default=None)

    @property
    def flync_model(self) -> 'FlyncModel':
        return self._flync_model

    def validate(self, flync_model: 'FlyncModel'):
        self._flync_model = flync_model
        [c.validate(flync_model, self) for c in self.connections]

    @classmethod
    def load_from_folder(cls, base_dir: Path) -> "SystemTopology":
        """Load System Topology from its folder."""
        logger = logging.getLogger(cls.__name__).getChild('load_from_folder')
        topology_path = base_dir / "Topology"

        logger.info(f"\nLoading System Topology")
        logger.info(f"Checking directory: {topology_path.resolve()}")
        logger.info(f"System Topology: {topology_path.resolve()} (Exists? {topology_path.exists()})")

        import yaml
        # Parse Topology (Single File Expected)
        if topology_path.exists():
            yaml_files = list(topology_path.glob("*.yaml")) + list(topology_path.glob("*.yml"))
            logger.info(f"Found System Topology file: {[f.name for f in yaml_files]}")

            if yaml_files:
                with open(yaml_files[0], "r", encoding="utf-8") as file:
                    data = yaml.load(file, yaml.SafeLoader)
                    topology_conns = data.get("connections", [])

            logger.info(f"Parsed Topology Connections: {topology_conns}")
            
        system_topology = cls.model_validate(
            dict(
                connections= topology_conns
            )
        )

        logger.info(f"Finished Parsing System Topology")
        return system_topology

    def get_all_connections(self):
        return self.connections
    
class SyncProperties(FlyncBaseModel):
    log_sync_init_interval: int = pydantic.Field(..., ge=-124, le=123)
    log_sync_op_interval: int = pydantic.Field(..., ge=-124, le=123)
    sync_timeout: int
    two_step_enabled: bool = pydantic.Field(default=True)
    followup_tlv: bool = pydantic.Field(default=True)
    followup_timeout: int

class PdelayProperties(FlyncBaseModel):
    log_pdelay_init_interval: int = pydantic.Field(..., ge=-124, le=123)
    log_pdelay_op_interval: int = pydantic.Field(..., ge=-124, le=123)
    max_neighbor_prop_delay: int = pydantic.Field(..., ge=0) #microseconds

    
class GptpProfileProperties(FlyncBaseModel):
    domain: int = Field(..., ge=0, le=255)
    announce_enabled: bool = pydantic.Field(default=False)
    signaling_enabled: bool = pydantic.Field(default=False)
    vlan_id: int = pydantic.Field(..., ge=0, le=4095)
    dst_mac_address: str
    sync_properties: SyncProperties
    pdelay_properties: PdelayProperties

    @field_validator('dst_mac_address')
    @classmethod
    def validate_mac_address(cls, value):
        mac_pattern = re.compile(r'^([0-9a-fA-F]{2}[:\-]){5}[0-9a-fA-F]{2}$')
        if not mac_pattern.match(value):
            raise ValueError("Invalid MAC address format. It should be xx:xx:xx:xx:xx:xx or xx-xx-xx-xx-xx-xx.")
        mac_bytes = value.replace(":", "").replace("-", "")
        first_byte = int(mac_bytes[:2], 16)
        if first_byte & 1 != 0:
            raise ValueError("MAC address must be unicast. The first byte's least significant bit should be 0.")
        return value
    
# Time Synchronization
class TimeSyncProfile(FlyncBaseModel):
    name: str
    profile_properties: GptpProfileProperties


class TimeSyncConnections(FlyncBaseModel):
    type: str
    id: str
    component1_name: typing.Optional[str] = None
    component2_name: typing.Optional[str] = None

class TimeSynchronization(FlyncBaseModel):
    timesync_profiles: List[TimeSyncProfile] = pydantic.Field([])
    timesync_topology: List[TimeSyncConnections] = pydantic.Field([])
    _flync_model: 'FlyncModel' = pydantic.PrivateAttr(default=None)


# BASE CLASS FOR FLYNC MODEL
class FlyncModel(FlyncBaseModel):
    ecus: List[Ecu]
    system_topology: SystemTopology
    time_synchronization: TimeSynchronization

    @pydantic.model_validator(mode='after')
    def post_validation(self, info):
        """
        allows the children attributes to access ._ecu
        """
        self.system_topology.validate(self)
        return self

    @classmethod
    def from_ecus_and_topology(cls, ecus: List[Ecu], system_topology: SystemTopology):
        """Create a FlyncModel instance from ECUs and topology."""
        return cls(ecus=ecus, system_topology=system_topology)

    def get_all_ecus(self):
        """Return a list of all ECU names."""
        return [ecu.name for ecu in self.ecus]

    def get_ecu_by_name(self, ecu_name: str):
        """Retrieve an ECU by name."""
        for ecu in self.ecus:
            if ecu.name == ecu_name:
                return ecu
        return None  # Return None if not found

    def get_all_controllers(self):
        """Return a list of all controllers in all ECUs."""
        controllers = []
        for ecu in self.ecus:
            controllers.extend(ecu.controllers)
        return controllers
    
    def get_all_ecu_ports(self) -> typing.List[EcuPort]:
        """Return a list of all ECU ports"""
        ecu_ports = []
        for ecu in self.ecus:
            ecu_ports.extend(ecu.get_all_ports())
        return ecu_ports
    
    def get_all_ecu_ports_by_name(self) -> typing.Dict[str, EcuPort]:
        return { e.name: e for e in self.get_all_ecu_ports() }

    def get_interfaces_for_ecu(self, ecu_name: str):
        """Return a list of all interfaces for a given ECU."""
        ecu = self.get_ecu_by_name(ecu_name)
        if ecu:
            return [iface.name for controller in ecu.controllers for iface in controller.interfaces]
        return []

    def get_system_topology_info(self):
        """Return system topology details."""
        return self.system_topology.model_dump()


# ENUM DUMPER CLASS

class EnumDumper(yaml.Dumper):
    def represent_data(self, data):
        if isinstance(data, Enum):  # Convert Enum to its value
            return self.represent_data(data.value)
        return super().represent_data(data)
    def increase_indent(self, flow=False, indentless=False):
        # Ensure consistent indentation for nested structures
        return super(EnumDumper, self).increase_indent(flow, False)
