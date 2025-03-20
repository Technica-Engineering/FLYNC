from pydantic import BaseModel, field_validator, Field
from typing import List, Optional, Union
from enum import Enum
from ipaddress import IPv4Address, IPv6Address, IPv4Network, IPv6Network
import re
import yaml

"""This Flync Configuration Factory parses, validates and fills the FLYNC class configuration factory"""


# FLYNC CLASSES INPUT VALIDATORS
# ********************************

class ValidMdiMode(str, Enum):
    base_t1_1000 = "1000BASE-T1"
    base_t1_100 = "100BASE-T1"
    base_t1s_10 = "10BASE-T1S"

class ValidSpeed(int, Enum):
    mbit_100 = 100000000
    mbit_1000 = 1000000000

class ValidDuplexMode(str, Enum):
    full_duplex = "full"
    half_duplex = "half"

class ValidMdiRole(str, Enum):
    master = "master"
    slave = "slave"

class ValidMiiType(str, Enum):
    mii = "MII"
    rmii = "RMII"
    sgmii = "SGMII"
    rgmii = "RGMII"

class ValidMiiMode(str, Enum):
    mac_mode = "MAC"
    phy_mode = "PHY"

class ValidInternalConnectionTypes(str, Enum):
    ecu_port_to_switch_phy = "ecu_port_to_switch_phy"
    switch_port_to_controller_interface = "switch_port_to_controller_interface"
    switch_to_switch_same_ecu = "switch_to_switch_same_ecu"
    ecu_port_to_controller_interface = "ecu_port_to_controller_interface"
    switch_port_to_internal_cpu = "switch_port_to_internal_cpu"
    controller_interface_to_controller_interface = "controller_interface_to_controller_interface"

class ValidExternalConnectionTypes(str, Enum):
    ecu_port_to_ecu_port = "ecu_port_to_ecu_port"



# FLYNC CONF FACTORY BASE CLASSES
# ********************************

# BASE CLASS FOR MDI CONFIG. 
"""Applicable in:
    - ECU Port Configuration: if External PHYs are used.
    - Controller Interfaces/Switch Ports: if integrated PHYs are used on Controller or Switch."""

class MdiConfig(BaseModel):
    mode: ValidMdiMode
    speed: ValidSpeed
    duplex: ValidDuplexMode
    role: ValidMdiRole
    autonegotiation: bool

# BASE CLASS FOR MII CONFIG. 
"""Applicable in:
    - ECU Port Configuration, if PHYs integrated in the Host Controller/Switch.
    - Controller Interfaces/Switch Ports: if external PHYs are used."""

class MiiConfig(BaseModel):
    type: ValidMiiType
    speed: ValidSpeed
    miimode: ValidMiiMode

# BASE CLASSES FOR ECU PORT CONFIG
class EcuPort(BaseModel):
    name: str
    mdi_config: Optional[MdiConfig]
    mii_config: Optional[MiiConfig]

class EcuPortConfig(BaseModel):
    ports: List[EcuPort]

# BASE CLASSES FOR CONTROLLER CONFIG
class Ipv4AddressEntry(BaseModel):
    address: IPv4Address
    ipv4netmask: IPv4Address

class Ipv6AddressEntry(BaseModel):
    address: IPv6Address
    ipv6prefix: int = Field(..., ge=0, le=128)


class IpAddressEntry(BaseModel):
    address: Union[Ipv4AddressEntry, Ipv6AddressEntry]

class VirtualInterfaceController(BaseModel):
    name: str
    vlanid: int = Field(..., ge=0, le=4095)
    addresses: List[IpAddressEntry]
    multicast: Optional[List[IpAddressEntry]]
    
    @field_validator('multicast')
    @classmethod
    def check_multicast_address(cls, value):
        if isinstance(value, Ipv4AddressEntry):
            # IPv4 multicast range: 224.0.0.0 to 233.255.255.255
            if not (IPv4Address(value.address) in IPv4Network('224.0.0.0/4')):
                raise ValueError(f"{value.address} is not a valid IPv4 multicast address")
        elif isinstance(value, Ipv6AddressEntry):
            # IPv6 multicast addresses start with FF00::/8
            if not str(value.address).startswith('ff'):
                raise ValueError(f"{value.address} is not a valid IPv6 multicast address")
        else:
            raise ValueError(f"Unknown address type: {value}")
        return value
    
class ControllerInterface(BaseModel):
    name: str
    mac_address: str
    mii_config: Optional[MiiConfig]
    virtual_interfaces: List[VirtualInterfaceController]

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

class Controller(BaseModel):
    name: str
    interfaces: List[ControllerInterface]

    
# BASE CLASSES FOR SWITCH CONFIG

class SwitchPort(BaseModel):
    name: str
    silicon_port_no: int
    default_vlan_id: int = Field(..., ge=0, le=4095)
    mii_config: Optional[MiiConfig]

class MulticastGroup(BaseModel):
    address: IpAddressEntry
    ports: List[str]

class VlanEntry(BaseModel):
    name: str
    id: int = Field(..., ge=0, le=4095)
    default_priority: int = Field(..., ge=0, le=7)
    ports: List[str]
    multicast: Optional[List[MulticastGroup]]

class Switch(BaseModel):
    name: str
    ports: List[SwitchPort]
    internal_ports: List[SwitchPort]
    vlans: List[VlanEntry]

# BASE CLASSES FOR INTERNAL TOPOLOGY

class InternalConnection(BaseModel):
    type: ValidInternalConnectionTypes
    id: str
    component1_name: str
    component2_name: str

class InternalTopology(BaseModel):
    connections: List[InternalConnection]

# BASE CLASS for ECU CONFIG

class Ecu(BaseModel):
    name: str
    ports: EcuPortConfig
    controllers: List[Controller]
    switches: Optional[List[Switch]]
    topology: InternalTopology

# BASE CLASS FOR SYSTEM TOPOLOGY

class ExternalConnection(BaseModel):
    type: ValidExternalConnectionTypes
    id: str
    component1_name: str
    component2_name: str

class SystemTopology(BaseModel):
    connections: List[ExternalConnection]

# BASE CLASS FOR FLYNC MODEL
class FlyncModel(BaseModel):
    ecus: List[Ecu]
    system_topology: SystemTopology


# ENUM DUMPER CLASS

class EnumDumper(yaml.Dumper):
    def represent_data(self, data):
        if isinstance(data, Enum):  # Convert Enum to its value
            return self.represent_data(data.value)
        return super().represent_data(data)
    def increase_indent(self, flow=False, indentless=False):
        # Ensure consistent indentation for nested structures
        return super(EnumDumper, self).increase_indent(flow, False)
