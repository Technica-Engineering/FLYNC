import logging
import typing
from typing import Annotated, ClassVar, Dict, List, Literal, Optional, Union

import pydantic
from pydantic import Field, PrivateAttr, model_validator
from pydantic.networks import IPvAnyAddress
from pydantic_extra_types.mac_address import MacAddress

import flync.core.utils.base_utils as utils
import flync.core.utils.common_validators as common_validators
from flync.core.base_models.base_model import FlyncBaseModel
from flync.core.utils.flync_config_schema import register_flync_model
from flync.model.flync_4_ecu.phy import Mii, Rgmii, Rmii, Sgmii, Xfi
from flync.model.flync_4_ecu.sockets import (
    Ipv4AddressEndpoint,
    Ipv6AddressEndpoint,
)
from flync.model.flync_4_fdn.comm_gateway import (
    CAN2EthGatewayEntry,
    Eth2CANGatewayEntry,
)
from flync.model.flync_4_security.firewall import Firewall
from flync.model.flync_4_security.macsec import MacsecConfig
from flync.model.flync_4_tsn.qos import HTBInstance, Stream, TrafficClass
from flync.model.flync_4_tsn.timesync import PtpConfig
from flync.core.base_models import UniqueName
from flync.model.flync_4_metadata.metadata import ControllerMetadata


@register_flync_model(
    pattern="*ecus/*/controllers/*",
    multiple=True,
    yaml_key="virtual_interfaces",
)
class VirtualControllerInterface(FlyncBaseModel):
    """
    Represents a virtual interface on a controller.

    Parameters
    ----------
    name : str
        Name of the virtual interface.

    vlanid : int
        VLAN identifier in the range 0-4095.

    addresses : list of \
    :class:`~flync.model.flync_4_ecu.sockets.Ipv4AddressEndpoint` or \
    :class:`~flync.model.flync_4_ecu.sockets.Ipv6AddressEndpoint`
        Assigned IPv4 and IPv6 address endpoints.

    multicast : list of :class:`IPv4Address` or :class:`Ipv6Address` \
    or str, optional
        Allowed multicast addresses.
    """

    name: str
    vlanid: int = Field(..., ge=0, le=4095)
    addresses: List[Union[Ipv6AddressEndpoint, Ipv4AddressEndpoint]] = (
        pydantic.Field()
    )
    multicast: Annotated[
        Optional[List[Union[IPvAnyAddress, MacAddress]]],
        pydantic.AfterValidator(common_validators.validate_multicast_list),
    ] = pydantic.Field([])


@register_flync_model(
    pattern="*ecus/*/controllers/*", multiple=True, yaml_key="interfaces"
)
class ControllerInterface(FlyncBaseModel, UniqueName):
    """
    Represents a physical controller interface including virtual 
    interfaces and optional PTP configuration.

    Parameters
    ----------
    name : str
        Interface name.

    mac_address : str
        MAC address in standard notation.

    mii_config : :class:`~flync.model.flync_4_ecu.phy.Mii` or \
    :class:`~flync.model.flync_4_ecu.phy.Rmii` or \
    :class:`~flync.model.flync_4_ecu.phy.Sgmii` or \
    :class:`~flync.model.flync_4_ecu.phy.Rgmii`, optional
        Media-independent interface configuration.

    virtual_interfaces : list of :class:`VirtualControllerInterface`
        Virtual interfaces configured on top of the physical controller
        interface.

    ptp_config : :class:`~flync.model.flync_4_tsn.timesync.PtpConfig`, \
    optional
        Precision Time Protocol configuration.

    macsec_config : \
    :class:`~flync.model.flync_4_security.macsec.MacsecConfig`, optional
        MACsec configuration.

    firewall : :class:`~flync.model.flync_4_security.firewall.Firewall`, \
    optional
        Firewall configuration for the interface.

    htb : :class:`~flync.model.flync_4_qos.HTBInstance`, optional
        Hierarchical Token Bucket (HTB) configuration.

    ingress_streams : list of :class:`~flync.model.flync_4_tsn.qos.Stream`, \
    optional
        Stream-based IEEE 802.1Qci configuration.

    traffic_classes : list of \
    :class:`~flync.model.flync_4_tsn.qos.TrafficClass`, optional
        Traffic class definitions and traffic shaping configuration
        applied to egress queues.

    Private Attributes
    ------------------
    _vsm_master_config : list, optional
        Internal Vehicle State Manager configuration. This attribute 
        is managed internally and is not part of the public API.
    """

    _type: Literal["controller_interface"] = PrivateAttr()
    _INSTANCES: ClassVar[Dict[str, "ControllerInterface"]] = PrivateAttr(
        default={}
    )
    name: str
    mac_address: MacAddress
    mii_config: Optional[Union[Mii, Rmii, Sgmii, Rgmii, Xfi]] = pydantic.Field(
        default=None, discriminator="type"
    )
    virtual_interfaces: List[VirtualControllerInterface] = pydantic.Field(
        ..., min_length=1
    )
    ptp_config: Optional[PtpConfig] = pydantic.Field(default=None)
    macsec_config: Optional[MacsecConfig] = pydantic.Field(default=None)
    firewall: Optional[Firewall] = pydantic.Field(default=None)
    htb: Optional[HTBInstance] = pydantic.Field(default=None)
    ingress_streams: Optional[List[Stream]] = pydantic.Field(default=[])
    traffic_classes: Optional[List[TrafficClass]] = pydantic.Field(default=[])
    _vsm_master_config: Optional[List] = PrivateAttr()

    def model_post_init(self, __context):
        self.__class__._INSTANCES[self.name] = self
        self._type = "controller_interface"
        return super().model_post_init(__context)

    @model_validator(mode="before")
    @classmethod
    def validate_macsec_config(cls, value):
        if "macsec_config" in value and value["macsec_config"] is not None:

            if (
                not value["macsec_config"]["mka_enabled"]
                and value["macsec_config"]["macsec_mode"] != "disabled"
            ):
                raise ValueError(
                    f"If MKA enabled is false, "
                    f"macsec mode should be disabled.{value['name']}"
                )
            if (
                value["macsec_config"]["life_time"]
                < value["macsec_config"]["hello_time"]
            ):
                raise ValueError(
                    f"Life time should be greater than hello time. "
                    f"{value['name']}"
                )
        return value

    def validate_htb(self, controller_name):
        """
        Validates the htb config.

        Raises:
            ValueError: If the config is wrong or inconsistent.
        """
        if self.htb is not None:
            htb = self.htb
            htb.validate(self.name, controller_name)
        return self

    def get_controller(self, flync):
        """
        Returns the controller that the interface is a part of
        """
        for ctrl in flync.get_all_controllers():
            for interface in ctrl.interfaces:
                if interface.name == self.name:
                    return ctrl
        raise ValueError(
            "Fatal Error: " "The interface is not a part of any controller"
        )

    def get_connected_components(self, flync):
        """
        Return the component connected  to the controller interface.
        """
        for ecu in flync.ecus:
            for connection in ecu.topology.connections:
                if (
                    connection.root.type == "ecu_port_to_controller_interface"
                    and connection.root.iface_name == self.name
                ):
                    return connection.root._ecu_port
                elif (
                    connection.root.type
                    == "switch_port_to_controller_interface"
                    and connection.root.iface_name == self.name
                ):
                    return connection.root._ecu_switch_port
                elif (
                    connection.root.type
                    == "controller_interface_to_controller_interface"
                    and connection.root.ecu_iface1_name == self.name
                ):
                    return connection.root._ecu_iface2
                elif (
                    connection.root.type
                    == "controller_interface_to_controller_interface"
                    and connection.root.ecu_iface2_name == self.name
                ):
                    return connection.root._ecu_iface1
                else:
                    continue
        # TODO can an interface be there without being connected to anything?
        return None

    def get_other_interfaces(self, flync):

        for controller in flync.get_all_controllers():
            for interface in controller.interfaces:
                if interface.name == self.name:
                    return controller.interfaces


class Controller(FlyncBaseModel, UniqueName):
    """
    Represents a controller device that contains multiple interfaces.

    Parameters
    ----------
    meta : :class:`~flync.model.flync_4_metadata.metadata.ControllerMetadata`
        Metadata describing the controller.

    type : Literal["Controller"]
        Indicates the type of the device. Default is "Controller".

    name : str
        Name of the controller.

    interfaces : list of :class:`ControllerInterface`
        Physical interfaces of the controller.

    gateway : list of \
    :class:`~flync.model.flync_4_fdn.comm_gateway.CAN2EthGatewayEntry` or \
    :class:`~flync.model.flync_4_fdn.comm_gateway.Eth2CANGatewayEntry`], \
    optional
        Optional gateway entries, either CAN-to-Ethernet or 
        Ethernet-to-CAN.
        Uses `type` as a discriminator for correct parsing.
    """

    INSTANCES: typing.ClassVar[typing.List["Controller"]] = []
    meta: ControllerMetadata = Field()
    type: Literal["Controller"] = "Controller"
    name: str
    interfaces: List[ControllerInterface]
    gateway: Optional[
        List[
            Annotated[
                CAN2EthGatewayEntry | Eth2CANGatewayEntry,
                Field(discriminator="type"),
            ]
        ]
    ] = pydantic.Field(default=None)

    def model_post_init(self, __context):
        self.INSTANCES.append(self)
        return super().model_post_init(__context)

    def get_all_ips(self):
        all_ips = []
        for i in self.interfaces:
            for vi in i.virtual_interfaces:
                for address in vi.addresses:
                    all_ips.append(address.address)
        return all_ips

    @model_validator(mode="after")
    def validate_vlans(self):
        if self.interfaces is not None:
            for interface in self.interfaces:
                all_vlans = []
                for virtual_interface in interface.virtual_interfaces:
                    if virtual_interface.vlanid in all_vlans:
                        raise ValueError(
                            f"VLAN with ID {virtual_interface.vlanid} "
                            f"already exists"
                        )
                    all_vlans.append(virtual_interface.vlanid)
        return self

    @model_validator(mode="after")
    def validate_htb(self):
        """
        validate the htb config for each interfaces
        """
        for iface in self.interfaces:
            iface.validate_htb(self.name)
        return self

    @model_validator(mode="after")
    def validate_ingress_streams(self):
        if self.interfaces is not None:
            for interface in self.interfaces:
                for ingress_stream in interface.ingress_streams:
                    if ingress_stream is not None:
                        if hasattr(ingress_stream, "ipv"):
                            value = getattr(ingress_stream, "ipv")
                            if value is not None:
                                raise ValueError(
                                    f"ingress stream {ingress_stream.name} "
                                    f"at the controller interface "
                                    f"{interface.name} should not have "
                                    f"an ipv value."
                                )
                        if hasattr(ingress_stream, "ats"):
                            value = getattr(ingress_stream, "ipv")
                            if value is not None:
                                raise ValueError(
                                    f"ingress stream {ingress_stream} at the "
                                    f"controller interface {interface.name} "
                                    f"should not have an ats value"
                                )
        return self

    @classmethod
    def load_from_folder(cls, controller_file_path):
        logger = logging.getLogger(cls.__name__).getChild("load_from_folder")
        controller = utils.read_yaml(controller_file_path)
        controller = cls.model_validate(controller)
        logger.info(f"Parsed Controller: {controller.name}")
        return controller
