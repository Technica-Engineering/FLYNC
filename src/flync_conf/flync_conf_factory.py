from pydantic import BaseModel, field_validator, Field, ConfigDict, PrivateAttr
from typing import List, Optional, Union, Literal, ClassVar, Dict
from enum import Enum
from ipaddress import IPv4Address, IPv6Address, IPv4Network, IPv6Network
import re
import os
from pathlib import Path
import pydantic_yaml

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
    _INSTANCES: ClassVar[Dict[str, "EcuPort"]] = PrivateAttr(default={})
    _FOLDER_NAME: ClassVar[str] = 'Ports'
    type: Literal['Port'] = 'Port'
    name: str
    mdi_config: MdiConfig
    mii_config: Optional[MiiConfig]

    def model_post_init(self, __context):
        EcuPort._INSTANCES[self.name] = self
        return super().model_post_init(__context)

    @classmethod
    def parse_folder(cls, root):
        os.path.join(root, cls._FOLDER_NAME)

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

    @field_validator("address", mode="before")
    @classmethod
    def validate_ip(cls, value):
        """Ensure raw input is properly converted to an IP entry."""
        if isinstance(value, (Ipv4AddressEntry, Ipv6AddressEntry)):
            return value  #Already correct, return immediately

        if isinstance(value, dict):
            if "ipv4netmask" in value:  
                return Ipv4AddressEntry(
                    address=IPv4Address(value["address"]),
                    ipv4netmask=IPv4Address(value["ipv4netmask"])
                )
            elif "ipv6prefix" in value:
                return Ipv6AddressEntry(
                    address=IPv6Address(value["address"]),
                    ipv6prefix=value["ipv6prefix"]
                )
            else:
                raise ValueError(f"Invalid dictionary format for IP address: {value}")
        
        if isinstance(value, str):  
            try:
                return Ipv4AddressEntry(
                    address=IPv4Address(value),
                    ipv4netmask=IPv4Address("255.255.255.0")  
                )
            except ValueError:
                try:
                    return Ipv6AddressEntry(
                        address=IPv6Address(value),
                        ipv6prefix=64  
                    )
                except ValueError:
                    raise ValueError(f"Invalid IP address format: {value}")

        raise TypeError(f"Unexpected type for IP address: {type(value)}")
    

class MulticastGroup(BaseModel):
    address: Union[IPv4Address, IPv6Address]
    ports: List[str]

    @field_validator("address", mode="before")
    @classmethod
    def parse_address(cls, value):
        """Ensure addresses are correctly parsed as a `IpAddressEntry` object."""
        if isinstance(value, str):
            try:
                return IPv4Address(value)
            except ValueError:
                try:
                    return IPv6Address(value)
                except ValueError:
                    raise TypeError("Addresses must be a valid IPv4 or IPv6 address.")
        return value

class VirtualInterfaceController(BaseModel):
    name: str
    vlanid: int = Field(..., ge=0, le=4095)
    addresses: List[IpAddressEntry]
    multicast: Optional[List[Union[IPv4Address, IPv6Address]]] = []

    @field_validator("addresses", mode="before")
    @classmethod
    def parse_addresses(cls, value):
        """Ensure addresses are correctly parsed as a list of `IpAddressEntry` objects."""
        if not isinstance(value, list):
            raise TypeError("Addresses must be a list.")

        return [IpAddressEntry.model_validate(addr) for addr in value]
    
    def get_all_addresses(self):
        return self.addresses
    
    def get_all_multicast(self):
        return self.multicast
    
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
    
    def get_all_virtual_interfaces(self):
        return self.virtual_interfaces

class Controller(BaseModel):
    type: Literal['Controller'] = 'Controller'
    name: str
    interfaces: List[ControllerInterface]
    model_config = ConfigDict(extra='forbid')

    def get_all_interfaces(self):
        """Return a list of all interfaces of the controller."""
        return self.interfaces

    
# BASE CLASSES FOR SWITCH CONFIG

class SwitchPort(BaseModel):
    name: str
    silicon_port_no: int
    default_vlan_id: int = Field(..., ge=0, le=4095)
    mii_config: Optional[MiiConfig]


class VlanEntry(BaseModel):
    name: str
    id: int = Field(..., ge=0, le=4095)
    default_priority: int = Field(..., ge=0, le=7)
    ports: List[str]
    multicast: Optional[List[MulticastGroup]] = []

    def get_member_ports(self):
        return self.ports
    
    def get_multicast_groups(self):
        return self.multicast

class Switch(BaseModel):
    name: str
    ports: List[SwitchPort]
    internal_ports: List[SwitchPort]
    vlans: List[VlanEntry]

    def get_all_external_ports(self):
        return self.ports
    
    def get_all_internal_ports(self):
        return self.internal_ports
    
    def get_all_vlan_entries(self):
        return self.vlans


# BASE CLASSES FOR INTERNAL TOPOLOGY

class InternalConnection(BaseModel):
    type: ValidInternalConnectionTypes
    id: str
    component1_name: str
    component2_name: str

class InternalTopology(BaseModel):
    connections: List[InternalConnection]

    def get_all_connections(self):
        return self.connections

# BASE CLASS for ECU CONFIG

class Ecu(BaseModel):
    name: str
    ports: Optional[EcuPortConfig] = None
    controllers: List[Controller] = []
    switches: Optional[List[Switch]] = None
    topology: Optional[InternalTopology] = None  # Should be a single object

    @classmethod
    def load_from_folder(cls, ecu_name: str, base_dir: Path) -> "Ecu":
        """Load ECU data from its folder."""
        ecu_path = base_dir / "ECUs" / ecu_name
        controllers_path = ecu_path / "Controllers"
        switches_path = ecu_path / "Switches"
        ecu_ports_path = ecu_path / "Ports"
        int_topology_path = ecu_path / "Topology"

        # print(f"\nLoading ECU: {ecu_name}")
        # print(f"Checking directory: {ecu_path.resolve()}")
        # print(f"Controllers: {controllers_path.resolve()} (Exists? {controllers_path.exists()})")
        # print(f"Ports: {ecu_ports_path.resolve()} (Exists? {ecu_ports_path.exists()})")
        # print(f"Switches: {switches_path.resolve()} (Exists? {switches_path.exists()})")
        # print(f"Internal Topology: {int_topology_path.resolve()} (Exists? {int_topology_path.exists()})")

        # Parse ECU Ports (Single File Expected)
        ecu_ports = None
        if ecu_ports_path.exists():
            yaml_files = list(ecu_ports_path.glob("*.yaml")) + list(ecu_ports_path.glob("*.yml"))
            # print(f"Found ECU Port files: {[f.name for f in yaml_files]}")
            if yaml_files:
                ecu_ports = pydantic_yaml.parse_yaml_file_as(EcuPortConfig, yaml_files[0])
                # print(f"Parsed ECU Ports: {ecu_ports}")

        

        # Parse Switches (Multiple Files Possible)
        switches = []
        if switches_path.exists():
            yaml_files = list(switches_path.glob("*.yaml")) + list(switches_path.glob("*.yml"))
            # print(f"Found Switch files: {[f.name for f in yaml_files]}")
            for file in yaml_files:
                switch = pydantic_yaml.parse_yaml_file_as(Switch, file)
                # print(f"Parsed Switch: {switch}")
                switches.append(switch)

        # Parse Internal Topology (Single File Expected)
        int_topology = None
        if int_topology_path.exists():
            yaml_files = list(int_topology_path.glob("*.yaml")) + list(int_topology_path.glob("*.yml"))
            # print(f"Found Internal Topology files: {[f.name for f in yaml_files]}")
            if yaml_files:
                int_topology = pydantic_yaml.parse_yaml_file_as(InternalTopology, yaml_files[0])
                # print(f"Parsed Internal Topology: {int_topology}")

        # Parse Controllers (Multiple Files Possible)
        controllers = []
        if controllers_path.exists():
            yaml_files = list(controllers_path.glob("*.yaml")) + list(controllers_path.glob("*.yml"))
            # print(f"Found Controller files: {[f.name for f in yaml_files]}")
            for file in yaml_files:
                controller = pydantic_yaml.parse_yaml_file_as(Controller, file)
                # print(f"Parsed Controller: {controller}")
                controllers.append(controller)

        ecu = cls(
            name=ecu_name,
            controllers=controllers,
            ports=ecu_ports,
            switches=switches if switches else None,  # Avoid empty lists if no switches
            topology=int_topology
        )

        print(f"Finished Parsing ECU: {ecu_name}")
        return ecu
    
    def get_all_controllers(self):
        """Return a list of all controllers of the ECU."""
        return self.controllers
    
    def get_all_ports(self):
        """Return a list of all ports of the ECU."""
        return self.ports.ports
    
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
    
    def get_all_switch_external_ports(self):
        """Return a list of all external ports of the ECU."""
        if self.switches is None:
            return None
        ext_ports = []
        for switch in self.switches:
            for port in switch.ports:
                if port:
                    ext_ports.append(port)
        return ext_ports if ext_ports else None
    
    def get_all_switch_internal_ports(self):
        """Return a list of all internal ports of the ECU."""
        if self.switches is None:
            return None
        int_ports = []
        for switch in self.switches:
            for port in switch.internal_ports:
                if port:
                    int_ports.append(port)
        return int_ports if int_ports else None
    
    def get_all_ecu_elements(self):
        """Return all the entries of the ECU"""
        elements = []
        #Add controllers elements
        for controller in self.controllers:
            elements.append(controller)
            for iface in controller.interfaces:
                elements.append(iface)
                for viface in iface.virtual_interfaces:
                    for ipaddr_entry in viface.addresses:
                        elements.append(ipaddr_entry.address)
        # Add switch elements
        if self.switches:
            for switch in self.switches:
                elements.append(switch)
                elements.append(switch.ports)
                elements.append(switch.internal_ports)
                elements.append(switch.vlans)
        # Add Port Elements
        for port in self.ports:
            elements.append(port)
        # Add Topology Elements
        for conn in self.topology.connections:
            elements.append(conn)
        return elements

# BASE CLASS FOR SYSTEM TOPOLOGY

class ExternalConnection(BaseModel):
    type: ValidExternalConnectionTypes
    id: str
    component1_name: str
    component2_name: str

class SystemTopology(BaseModel):
    connections: List[ExternalConnection]

    def get_all_connections(self):
        return self.connections

# BASE CLASS FOR FLYNC MODEL
class FlyncModel(BaseModel):
    ecus: List[Ecu]
    system_topology: SystemTopology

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

    def get_interfaces_for_ecu(self, ecu_name: str):
        """Return a list of all interfaces for a given ECU."""
        ecu = self.get_ecu_by_name(ecu_name)
        if ecu:
            return [iface.name for controller in ecu.controllers for iface in controller.interfaces]
        return []

    def get_system_topology_info(self):
        """Return system topology details."""
        return self.system_topology.model_dump()
