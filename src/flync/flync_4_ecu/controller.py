from pydantic import BaseModel, field_validator, Field, ConfigDict, PrivateAttr,model_validator
import typing
import logging
from typing import List, Optional, Union, Literal, ClassVar, Dict, TYPE_CHECKING
if TYPE_CHECKING:
    from flync.flync_4_ecu.ecu import Ecu
from ipaddress import IPv4Address, IPv6Address, ip_address
import pydantic
import re
from flync.base_model import FlyncBaseModel
from flync.flync_4_ecu.phy import Mii, Rmii, Sgmii, Rgmii
from flync.flync_4_tsn.timesync import PtpConfig
from flync.flync_4_tsn.qos import HTBInstance, Stream, TrafficClass
from flync.flync_4_security.macsec import MacsecConfig
from flync.flync_4_security.firewall import Firewall
from flync.helper_models import UniqueName
from flync.datatypes.ipaddress import Ipv4AddressEntry, Ipv6AddressEntry
from flync.flync_4_vsm.vsm import VSMConfig, PowerDistributor   
# BASE CLASSES FOR CONTROLLER CONFIG



class VirtualControllerInterface(FlyncBaseModel):
    """
    Represents a virtual interface on a controller.

    Parameters:
        - name (str): Name of the virtual interface.
        - vlanid (int): VLAN ID (0-4095).
        - addresses (List[:class:`Ipv4AddressEntry` | :class:`Ipv6AddressEntry`]): List of assigned IPv4/IPv6 addresses.
        - multicast (List[:class:`IPv4Address` | :class:`IPv6Address`] | None): List of allowed multicast IPs.

    Methods:
        - validate_multicast_ip: Validates that all provided multicast addresses are indeed multicast.
    """
    
    model_config = {
        "extra": "forbid" 
    }
    name: str
    vlanid: int = Field(..., ge=0, le=4095)
    addresses: List[Union[Ipv4AddressEntry, Ipv6AddressEntry]] = pydantic.Field()
    multicast: Optional[List[Union[IPv4Address, IPv6Address,str]]] = pydantic.Field([])

    @field_validator('multicast', mode='after')
    @classmethod
    def validate_multicast_ip(cls, val_list):
        """
        Validates that all provided IP addresses are multicast.

        Raises:
            ValueError: If any address is not a multicast address.
        """
        for value in val_list:
            try:
                address = ip_address(value) 
            except:
                # Check if MAC address matches the format (xx:xx:xx:xx:xx:xx or xx-xx-xx-xx-xx-xx)
                mac_pattern = re.compile(r'^([0-9a-fA-F]{2}[:\-]){5}[0-9a-fA-F]{2}$')
                if not mac_pattern.match(value):
                    raise ValueError("Invalid multicast MAC address format. It should be xx:xx:xx:xx:xx:xx or xx-xx-xx-xx-xx-xx.")
                # Check if the MAC address is unicast (first byte's least significant bit should be 0)
                mac_bytes = value.replace(":", "").replace("-", "")  # Remove separators
                first_byte = int(mac_bytes[:2], 16)  # Convert the first byte to an integer
                
                if first_byte & 1 == 0:  # If the least significant bit is 1, it's multicast
                    raise ValueError("MAC address must be multicast. The first byte's least significant bit should  be 1.")
                
            if not address.is_multicast:
                    
                raise ValueError('Address is not a multicast address')
        return val_list
    
class ControllerInterface(FlyncBaseModel,UniqueName):
    """
    Represents a physical controller interface including virtual interfaces and optional PTP configuration.

    Parameters:
        - name (str): Interface name.
        - mac_address (str): MAC address in standard format.
        - mii_config (:class:`~flync.flync_4_ecu.phy.Mii` | :class:`~flync.flync_4_ecu.phy.Rmii` | :class:`~flync.flync_4_ecu.phy.Sgmii` | :class:`~flync.flync_4_ecu.phy.Rgmii` | None): MII configuration.
        - virtual_interfaces (List[:class:`VirtualControllerInterface`]): Virtual interfaces under this controller.
        - ptp_config (:class:`~flync.flync_4_tsn.timesync.PtpConfig`| None): Precision Time Protocol port configuration.
        - macsec_config (:class:`~flync.flync_4_security.macsec.MacsecConfig` | None): MACsec port configuration.
        - firewall: (:class:`~flync.flync_4_security.firewall.Firewall` | None): Firewall configuration for the interface.
        - htb: (:class:`~flync.flync_4_qos.HTBInstance` | None): HTB configuration .
        - ingress_streams: (List[:class:`~flync.flync_4_tsn.qos.Stream`] | None): IEEE802.1Qci configuration
        - traffic_classes: (List[:class:`~flync.flync_4_tsn.qos.TrafficClass`] | None): Traffic class configuration
    Methods:
        - validate_mac_address: Ensures the MAC address is in correct format and is unicast.
    """
    
    model_config = {
        "extra": "forbid" 
    }
    _INSTANCES: ClassVar[Dict[str, "ControllerInterface"]] = PrivateAttr(default={})
    name: str
    mac_address: str
    mii_config: Optional[Union[Mii, Rmii, Sgmii, Rgmii]] = pydantic.Field(default=None, discriminator='type')
    virtual_interfaces: List[VirtualControllerInterface] = pydantic.Field(..., min_length=1)
    ptp_config: Optional[PtpConfig] = pydantic.Field(default=None)
    macsec_config: Optional[MacsecConfig] = pydantic.Field(default=None)
    firewall: Optional[Firewall] = pydantic.Field(default=None)
    htb: Optional[HTBInstance] = pydantic.Field(default=None)
    ingress_streams: Optional[List[Stream]] = pydantic.Field(default=[])
    traffic_classes: Optional[List[TrafficClass]] = pydantic.Field(default=[])
    vsm_master: bool = pydantic.Field(default = False)
    vsm_consumer_config: Optional[VSMConfig] = pydantic.Field(default = None)
    vsm_master_config: Optional[List[Dict[str, VSMConfig]]]  = pydantic.Field(default = None)

    @field_validator('mac_address')
    @classmethod
    def validate_mac_address(cls, value):
        """
        Validates the format and type of the MAC address.

        Raises:
            ValueError: If the MAC address is invalid or multicast.
        """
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
    
    @model_validator(mode='before')    
    @classmethod
    def validate_macsec_config(cls,value):
        if 'macsec_config' in value and value['macsec_config'] is not None:
            
            if value['macsec_config']['mka_enabled'] == False and value['macsec_config']['macsec_mode'] != 'disabled':
                raise ValueError(f" If MKA enabled is false, macsec mode should be disabled.{value['name']}")
            if value['macsec_config']['life_time'] < value['macsec_config']['hello_time']:
                raise ValueError(f" Life time should be greater than hello time. {value['name']}")
        return value
    
    def validate_htb(self,controller_name):
        """
        Validates the htb config.

        Raises:
            ValueError: If the config is wrong or inconsistent.
        """
        if self.htb is not None:
            htb=self.htb
            htb.validate(self.name,controller_name)
        return self
    
    def validate_firewall(self,controller):
        """
        Validates the htb config.

        Raises:
            ValueError: If the config is wrong or inconsistent.
        """
        if self.firewall is not None:
            firewall=self.firewall
            firewall.validate(self,controller)
        return self
    

class Controller(FlyncBaseModel,UniqueName):
    """
    Represents a controller device that contains multiple interfaces.

    Parameters:
        - name (str): Name of the controller.
        - interfaces (List[:class:`ControllerInterface`]): List of physical interfaces associated with the controller.
    """
    
    model_config = {
        "extra": "forbid" 
    }
    type: Literal['Controller'] = 'Controller'
    name: str
    interfaces: List[ControllerInterface]
    model_config = ConfigDict(extra='forbid')
    power_distributor_config: Optional[PowerDistributor] = pydantic.Field(default = None)
    
    def get_all_ips(self):
        
        all_ips=[]
        
        for i in self.interfaces:
        
            for vi in i.virtual_interfaces:
        
                for address in vi.addresses:
                    
                    all_ips.append(address.address)
        return all_ips
    
    @model_validator(mode='after')
    def validate_vlans(self):
        if self.interfaces is not None:
            for interface in self.interfaces:
                all_vlans = []
                for virtual_interface in interface.virtual_interfaces:
                    if virtual_interface.vlanid in all_vlans:
                        raise ValueError(f"VLAN with ID {virtual_interface.vlanid} already exists")
                    all_vlans.append(virtual_interface.vlanid)
        return self





    @model_validator(mode='after')
    def validate_htb(self):
        """
        validate the htb config for each interfaces
        """
        for iface in self.interfaces:
            iface.validate_htb(self.name)
        return self
    
    
    @model_validator(mode='after')
    def validate_firewall(self):
        """
        validate the htb config for each interfaces
        """
        for iface in self.interfaces:
            iface.validate_firewall(self)
        return self
    
    @model_validator(mode='after')
    def validate_ingress_streams(self):
        if self.interfaces is not None:
            for interface in self.interfaces:
                for ingress_stream in interface.ingress_streams:
                    if ingress_stream is not None:
                        if hasattr(ingress_stream, "ipv"):
                            value = getattr(ingress_stream, "ipv")
                            if value is not None:
                                raise ValueError(f"ingress stream {ingress_stream.name} at the controller interface {interface.name} should not have an ipv value.")
                        if hasattr(ingress_stream, "ats"):
                            value = getattr(ingress_stream, "ipv")
                            if value is not None:
                                raise ValueError(f"ingress stream {ingress_stream} at the controller interface {interface.name} should not have an ats value")
        return self
                        