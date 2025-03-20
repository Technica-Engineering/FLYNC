from pydantic import BaseModel, field_validator, Field
from typing import List, Optional, Union
from enum import Enum
from ipaddress import IPv4Address, IPv6Address, IPv4Network, IPv6Network
import re
import yaml

"""This Flync Configuration Factory parses, validates and fills the FLYNC class configuration factory"""


# FLYNC CLASSES INPUT VALIDATORS
# ********************************

class valid_mdi_mode(str, Enum):
    base_t1_1000 = "1000BASE-T1"
    base_t1_100 = "100BASE-T1"
    base_t1s_10 = "10BASE-T1S"

class valid_speed(int, Enum):
    mbit_100 = 100000000
    mbit_1000 = 1000000000

class valid_duplex_mode(str, Enum):
    full_duplex = "full"
    half_duplex = "half"

class valid_mdi_role(str, Enum):
    master = "master"
    slave = "slave"

class valid_mii_type(str, Enum):
    mii = "MII"
    rmii = "RMII"
    sgmii = "SGMII"
    rgmii = "RGMII"

class valid_mii_mode(str, Enum):
    mac_mode = "MAC"
    phy_mode = "PHY"

class valid_internal_connection_types(str, Enum):
    ecu_port_to_switch_phy = "ecu_port_to_switch_phy"
    switch_port_to_controller_interface = "switch_port_to_controller_interface"
    switch_to_switch_same_ecu = "switch_to_switch_same_ecu"
    ecu_port_to_controller_interface = "ecu_port_to_controller_interface"
    switch_port_to_internal_cpu = "switch_port_to_internal_cpu"
    controller_interface_to_controller_interface = "controller_interface_to_controller_interface"

class valid_external_connection_type(str, Enum):
    ecu_port_to_ecu_port = "ecu_port_to_ecu_port"



# FLYNC CONF FACTORY BASE CLASSES
# ********************************

# BASE CLASS FOR MDI CONFIG. 
"""Applicable in:
    - ECU Port Configuration: if External PHYs are used.
    - Controller Interfaces/Switch Ports: if integrated PHYs are used on Controller or Switch."""

class mdi_config(BaseModel):
    mode: valid_mdi_mode
    speed: valid_speed
    duplex: valid_duplex_mode
    role: valid_mdi_role
    autonegotiation: bool

# BASE CLASS FOR MII CONFIG. 
"""Applicable in:
    - ECU Port Configuration, if PHYs integrated in the Host Controller/Switch.
    - Controller Interfaces/Switch Ports: if external PHYs are used."""

class mii_config(BaseModel):
    type: valid_mii_type
    speed: valid_speed
    miimode: valid_mii_mode

# BASE CLASSES FOR ECU PORT CONFIG
class ecu_port(BaseModel):
    name: str
    mdi_config: Optional[mdi_config]
    mii_config: Optional[mii_config]

class ecu_port_config(BaseModel):
    ports: List[ecu_port]

# BASE CLASSES FOR CONTROLLER CONFIG
class ipv4address_entry(BaseModel):
    address: IPv4Address
    ipv4netmask: IPv4Address

class ipv6address_entry(BaseModel):
    address: IPv6Address
    ipv6prefix: int = Field(..., ge=0, le=128)


class ipaddress_entry(BaseModel):
    address: Union[ipv4address_entry, ipv6address_entry]

class virtual_interface_controller(BaseModel):
    name: str
    vlanid: int = Field(..., ge=0, le=4095)
    addresses: List[ipaddress_entry]
    multicast: Optional[List[ipaddress_entry]]
    
    @field_validator('multicast')
    @classmethod
    def check_multicast_address(cls, value):
        if isinstance(value, ipv4address_entry):
            # IPv4 multicast range: 224.0.0.0 to 233.255.255.255
            if not (IPv4Address(value.address) in IPv4Network('224.0.0.0/4')):
                raise ValueError(f"{value.address} is not a valid IPv4 multicast address")
        elif isinstance(value, ipv6address_entry):
            # IPv6 multicast addresses start with FF00::/8
            if not str(value.address).startswith('ff'):
                raise ValueError(f"{value.address} is not a valid IPv6 multicast address")
        else:
            raise ValueError(f"Unknown address type: {value}")
        return value
    
class controller_interface(BaseModel):
    name: str
    mac_address: str
    mii_config: Optional[mii_config]
    virtual_interfaces: List[virtual_interface_controller]

    @field_validator('mac_address')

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

class controller(BaseModel):
    name: str
    interfaces: List[controller_interface]

    
# BASE CLASSES FOR SWITCH CONFIG

class switch_port(BaseModel):
    name: str
    silicon_port_no: int
    default_vlan_id: int = Field(..., ge=0, le=4095)
    mii_config: Optional[mii_config]

class multicast_group(BaseModel):
    address: ipaddress_entry
    ports: List[str]

class vlan_entry(BaseModel):
    name: str
    id: int = Field(..., ge=0, le=4095)
    default_priority: int = Field(..., ge=0, le=7)
    ports: List[str]
    multicast: Optional[List[multicast_group]]

class switch(BaseModel):
    name: str
    ports: List[switch_port]
    internal_ports: List[switch_port]
    vlans: List[vlan_entry]

# BASE CLASSES FOR INTERNAL TOPOLOGY

class internal_connection(BaseModel):
    type: valid_internal_connection_types
    id: str
    component1_name: str
    component2_name: str

class internal_topology(BaseModel):
    connections: List[internal_connection]

# BASE CLASS for ECU CONFIG

class ecu(BaseModel):
    name: str
    ports: ecu_port_config
    controllers: List[controller]
    switches: Optional[List[switch]]
    topology: internal_topology

# BASE CLASS FOR SYSTEM TOPOLOGY

class external_connection(BaseModel):
    type: valid_external_connection_type
    id: str
    component1_name: str
    component2_name: str

class system_topology(BaseModel):
    connections: List[external_connection]

# BASE CLASS FOR FLYNC MODEL
class flync_model(BaseModel):
    ecus: List[ecu]
    system_topology: system_topology


# ENUM DUMPER CLASS

class EnumDumper(yaml.Dumper):
    def represent_data(self, data):
        if isinstance(data, Enum):  # Convert Enum to its value
            return self.represent_data(data.value)
        return super().represent_data(data)
    def increase_indent(self, flow=False, indentless=False):
        # Ensure consistent indentation for nested structures
        return super(EnumDumper, self).increase_indent(flow, False)
