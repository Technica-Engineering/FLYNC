import logging
from typing import Annotated, ClassVar, Dict, List, Literal, Optional, Union

from pydantic import (
    Field,
    PrivateAttr,
    model_validator,
    AfterValidator,
    field_validator,
)
from pydantic.networks import IPvAnyAddress
from pydantic_extra_types.mac_address import MacAddress

import flync.core.utils.base_utils as utils
import flync.core.utils.common_validators as common_validators
from flync.core.base_models import FLYNCBaseModel, UniqueName
from flync.core.utils.flync_config_schema import register_flync_model
from flync.model.flync_4_ecu.phy import MII, RGMII, RMII, SGMII, XFI
from flync.model.flync_4_ecu.sockets import (
    IPv4AddressEndpoint,
    IPv6AddressEndpoint,
)
from flync.model.flync_4_fdn.comm_gateway import (
    CAN2EthGatewayEntry,
    Eth2CANGatewayEntry,
)
from flync.model.flync_4_security import Firewall, MACsecConfig
from flync.model.flync_4_tsn import (
    HTBInstance,
    Stream,
    TrafficClass,
    PTPConfig,
)
from flync.model.flync_4_metadata.metadata import EmbeddedMetadata


@register_flync_model(
    pattern="*ecus/*/controllers/*",
    multiple=True,
    yaml_key="virtual_interfaces",
)
class VirtualControllerInterface(FLYNCBaseModel):
    """
    Represents a virtual interface on a controller.

    Parameters
    ----------
    name : str
        Name of the virtual interface.

    vlanid : int
        VLAN identifier in the range 0-4095.

    addresses : list of \
    :class:`~flync.model.flync_4_ecu.sockets.IPv4AddressEndpoint` or \
    :class:`~flync.model.flync_4_ecu.sockets.IPv6AddressEndpoint`
        Assigned IPv4 and IPv6 address endpoints.

    multicast : list of :class:`IPv4Address` or :class:`IPv6Address` \
    or str, optional
        Allowed multicast addresses.
    """

    name: str = Field()
    vlanid: int = Field(..., ge=0, le=4095)
    addresses: List[Union[IPv6AddressEndpoint, IPv4AddressEndpoint]] = Field()
    multicast: Annotated[
        Optional[List[Union[IPvAnyAddress, MacAddress]]],
        AfterValidator(common_validators.validate_multicast_list),
    ] = Field(default=[])


@register_flync_model(
    pattern="*ecus/*/controllers/*", multiple=True, yaml_key="interfaces"
)
class ControllerInterface(FLYNCBaseModel, UniqueName):
    """
    Represents a physical controller interface including virtual
    interfaces and optional PTP configuration.

    Parameters
    ----------
    name : str
        Interface name.

    mac_address : str
        MAC address in standard notation.

    mii_config : :class:`~flync.model.flync_4_ecu.phy.MII` or \
    :class:`~flync.model.flync_4_ecu.phy.RMII` or \
    :class:`~flync.model.flync_4_ecu.phy.SGMII` or \
    :class:`~flync.model.flync_4_ecu.phy.RGMII`, optional
        Media-independent interface configuration.

    virtual_interfaces : list of :class:`VirtualControllerInterface`
        Virtual interfaces configured on top of the physical controller
        interface.

    ptp_config : :class:`~flync.model.flync_4_tsn.timesync.PTPConfig`, \
    optional
        Precision Time Protocol configuration.

    macsec_config : \
    :class:`~flync.model.flync_4_security.macsec.MACsecConfig`, optional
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
    mii_config: Optional[Union[MII, RMII, SGMII, RGMII, XFI]] = Field(
        default=None, discriminator="type"
    )
    virtual_interfaces: List[VirtualControllerInterface] = Field(
        ..., min_length=1
    )
    ptp_config: Optional[PTPConfig] = Field(default=None)
    macsec_config: Optional[MACsecConfig] = Field(default=None)
    firewall: Optional[Firewall] = Field(default=None)
    htb: Optional[HTBInstance] = Field(default=None)
    ingress_streams: Optional[List[Stream]] = Field(default=[])
    traffic_classes: Optional[List[TrafficClass]] = Field(default=[])
    _vsm_master_config: Optional[List] = PrivateAttr()

    def model_post_init(self, __context):
        self.__class__._INSTANCES[self.name] = self
        self._type = "controller_interface"
        return super().model_post_init(__context)

    @field_validator("ingress_streams", mode="after")
    def validate_ingress_streams(cls, value):
        """
        Validate the ``ingress_streams`` field of an Interface model.

        The validator checks each ``IngressStream`` object attached to an
        interface and ensures that no IPv or ATS values are present

        Parameters
        ----------
        cls : type
            The model class on which the validator is defined (automatically
            supplied by *pydantic*).

        value : list of class:`~flync.flync_4_ecu.ingress_stream.IngressStream`

        Returns
        -------
        list
            A list containing the validated ``IngressStream`` objects.  If an
            invalid IPv or ATS attribute is detected the function raises a
            value error.
        """
        ingress_streams = value
        for ingress_stream in ingress_streams:
            if ingress_stream.ipv is not None:

                raise ValueError(
                    f"Validation Error in Ingress Streams. "
                    f"Removing config from the interface. "
                    f"Ingress stream {ingress_stream.name} "
                    f"at the controller interface "
                    f"should not have "
                    f"an ipv value."
                )
            if ingress_stream.ats is not None:
                raise ValueError(
                    f"Validation Error in Ingress Streams. "
                    f"Removing config from the interface. "
                    f"Ingress stream {ingress_stream.name} at the "
                    f"controller interface "
                    f"should not have an ats value"
                )
        return value

    @model_validator(mode="after")
    def validate_vlans(self):

        all_vlans = [vi.vlanid for vi in self.virtual_interfaces]
        list_label = (
            f"VLAN IDs of virtual Controller Interface in"
            f"interface {self.name}"
        )
        common_validators.validate_list_items_unique(all_vlans, list_label)
        return self

    def get_controller(self):
        """
        Returns the controller that the interface is a part of
        """

        for ctrl in Controller.INSTANCES:
            for interface in ctrl.interfaces:
                if interface.name == self.name:
                    return ctrl
        raise ValueError(
            "Fatal Error: " "The interface is not a part of any controller"
        )

    def get_type(self):
        return self._type

    def get_connected_components(self, flync):
        """
        Return the component connected  to the controller interface.
        """
        comp = None
        for ecu in flync.ecus:
            for connection in ecu.topology.connections:
                if (
                    connection.root.type == "ecu_port_to_controller_interface"
                    and connection.root.iface_name == self.name
                ):
                    comp = connection.root._ecu_port
                elif (
                    connection.root.type
                    == "switch_port_to_controller_interface"
                    and connection.root.iface_name == self.name
                ):
                    comp = connection.root.switch_port
                elif (
                    connection.root.type
                    == "controller_interface_to_controller_interface"
                    and connection.root.ecu_iface1_name == self.name
                ):
                    comp = connection.root._ecu_iface2
                elif (
                    connection.root.type
                    == "controller_interface_to_controller_interface"
                    and connection.root.ecu_iface2_name == self.name
                ):
                    comp = connection.root._ecu_iface1
                else:
                    continue
        # TODO can an interface be there without being connected to anything?
        return comp

    def get_other_interfaces(self):

        for controller in Controller._INSTANCES:
            for interface in controller.interfaces:
                if interface.name == self.name:
                    return controller.interfaces


class Controller(FLYNCBaseModel, UniqueName):
    """
    Represents a controller device that contains multiple interfaces.

    Parameters
    ----------
    meta : :class:`~flync.model.flync_4_metadata.metadata.EmbeddedMetadata`
        Metadata describing the embedded controller.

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

    _INSTANCES: ClassVar[List["Controller"]] = []
    meta: EmbeddedMetadata = Field()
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
    ] = Field(default=None)

    def model_post_init(self, __context):
        self._INSTANCES.append(self)
        return super().model_post_init(__context)

    def get_all_ips(self):
        all_ips = []
        for i in self.interfaces:
            for vi in i.virtual_interfaces:
                for address in vi.addresses:
                    all_ips.append(address.address)
        return all_ips

    @classmethod
    def load_from_folder(cls, controller_file_path):
        logger = logging.getLogger(cls.__name__).getChild("load_from_folder")
        controller = utils.read_yaml(controller_file_path)
        controller = cls.model_validate(controller)
        logger.info(f"Parsed Controller: {controller.name}")
        return controller
