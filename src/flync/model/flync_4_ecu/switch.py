import logging
from typing import Annotated, ClassVar, Dict, List, Literal, Optional

import pydantic
from pydantic import Field, PrivateAttr, model_validator
from pydantic.networks import IPvAnyAddress
from pydantic_extra_types.mac_address import MacAddress

import flync.core.utils.base_utils as utils
import flync.core.utils.common_validators as common_validators
from flync.core.base_models.base_model import (
    FlyncBaseModel,
    register_flync_model,
)
from flync.model.flync_4_ecu.controller import ControllerInterface
from flync.model.flync_4_ecu.phy import (
    Mii,
    Rgmii,
    Rmii,
    Sgmii,
    Xfi,
    BaseT1,
    BaseT1S,
    BaseT,
)
from flync.model.flync_4_metadata.metadata import SwitchMetadata
from flync.model.flync_4_security.macsec import MacsecConfig
from flync.model.flync_4_tsn.qos import FrameFilter, Stream, TrafficClass
from flync.model.flync_4_tsn.timesync import PtpConfig
from flync.core.base_models import UniqueName


@register_flync_model(
    pattern="*ecus/*/switches/*", multiple=True, yaml_key="ports"
)
class SwitchPort(FlyncBaseModel, UniqueName):
    """
    Represents a Switch Port and its configuration.

    Parameters
    ----------
    name : str
        Name of the Switch Port.

    silicon_port_no : int
        Silicon hardware port number (vendor-specific).

    default_vlan_id : int
        VLAN ID to be added to an untagged frame ingressing on the port.

    mii_config : :class:`~flync.model.flync_4_ecu.phy.Mii` or \
    :class:`~flync.model.flync_4_ecu.phy.Rmii` or \
    :class:`~flync.model.flync_4_ecu.phy.Sgmii` or \
    :class:`~flync.model.flync_4_ecu.phy.Rgmii`, optional
        Media-independent interface configuration (e.g., MII or RMII).

    ptp_config : :class:`~flync.model.flync_4_tsn.timesync.PtpConfig`, \
    optional
        Precision Time Protocol configuration.

    ingress_streams : list of :class:`~flync.model.flync_4_tsn.qos.Stream`, \
    optional
        Stream-based IEEE 802.1Qci configuration.

    traffic_classes : list of \
    :class:`~flync.model.flync_4_tsn.qos.TrafficClass`, optional
        Traffic class definitions and traffic shaping configuration 
        applied to egress port queues.

    macsec_config : \
    :class:`~flync.model.flync_4_security.macsec.MacsecConfig`, \
    optional
        MACsec configuration for the port.

    Private Attributes
    ------------------
    _type : Literal["switch_port"]

    _mdi_config : :class:`~flync.model.flync_4_ecu.phy.BaseT1` or \
    :class:`~flync.model.flync_4_ecu.phy.BaseT1S` or \
    :class:`~flync.model.flync_4_ecu.phy.BaseT`

    """

    _INSTANCES: ClassVar[Dict[str, "SwitchPort"]] = PrivateAttr(default={})
    _type: Literal["switch_port"] = PrivateAttr()
    name: str
    silicon_port_no: int
    default_vlan_id: int = Field(..., ge=0, le=4095)
    mii_config: Optional[Mii | Rmii | Sgmii | Rgmii | Xfi] = pydantic.Field(
        default=None, discriminator="type"
    )
    ptp_config: Optional[PtpConfig] = pydantic.Field(default=None)
    ingress_streams: Optional[List[Stream]] = pydantic.Field(default=[])
    traffic_classes: Optional[List[TrafficClass]] = pydantic.Field(default=[])
    macsec_config: Optional[MacsecConfig] = pydantic.Field(default=None)
    _mdi_config: BaseT1 | BaseT1S | BaseT = PrivateAttr()

    def get_mdi_config(self):
        return self._mdi_config

    def copy_mdi_config_to_switch(self, mdi_config):
        self._mdi_config = mdi_config

    @model_validator(mode="before")
    @classmethod
    def validate_macsec_config(cls, value):
        if "macsec_config" in value and value["macsec_config"] is not None:
            if (
                not value["macsec_config"]["mka_enabled"]
                and value["macsec_config"]["macsec_mode"] != "disabled"
            ):
                raise ValueError(
                    f" If MKA enabled is false, macsec mode should be "
                    f"disabled.{value['name']}"
                )
            if (
                value["macsec_config"]["life_time"]
                < value["macsec_config"]["hello_time"]
            ):
                raise ValueError(
                    f" Life time should be greater than hello time. "
                    f"{value['name']}"
                )
        return value

    @model_validator(mode="after")
    def validate_traffic_classes(self):
        if self.mii_config and self.traffic_classes:
            common_validators.validate_traffic_classes(
                self.traffic_classes,
                self.mii_config.speed,
            )
        return self

    def model_post_init(self, __context):
        self.__class__._INSTANCES[self.name] = self
        self._type = "switch_port"
        return super().model_post_init(__context)

    def get_connected_components(self, flync):
        """
        Return the component connected  to the controller interface.
        """
        for ecu in flync.ecus:
            for connection in ecu.topology.connections:
                if (
                    connection.root.type
                    == "switch_port_to_controller_interface"
                    and connection.root.ecu_switch_port_name == self.name
                ):
                    return connection.root._iface
                elif (
                    connection.root.type == "switch_to_switch_same_ecu"
                    and connection.root.switch2_port_name == self.name
                ):
                    return connection.root._ecu_switch_port
                elif (
                    connection.root.type == "switch_to_switch_same_ecu"
                    and connection.root.ecu_switch_port_name == self.name
                ):
                    return connection.root._switch2_port

                elif (
                    connection.root.type == "ecu_port_to_switch_port"
                    and connection.root.switch_port_name == self.name
                ):
                    return connection.root._ecu_port
                else:
                    continue
        # TODO can an interface be there without being connected to anything?
        return None

    def get_switch(self, flync):

        for ecu in flync.ecus:
            for switch in ecu.switches:
                for port in switch.ports:
                    if port.name == self.name:
                        return switch

        # TODO check if this is correct
        return None

    def get_multicast_connected_ports(self, address, switch):

        for vlan in switch.vlans:
            for addr in vlan.multicast:
                if addr.address == address:
                    if self.name in addr.ports:
                        return addr.ports
        return []


class MulticastGroup(FlyncBaseModel):
    """
    Represents a multicast group configuration.

    This class defines a multicast group by associating a multicast
    destination address with a set of switch ports that participate
    in the group.

    Parameters
    ----------
    address : :class:`IPv4Address` or :class:`IPv6Address` or \
    :class:`MacAddress`
        The multicast address. Must be a valid MAC or IP multicast address.

    ports : list of str
        A list of switch port names that are part of the multicast group.
    """

    address: Annotated[
        IPvAnyAddress | MacAddress,
        pydantic.AfterValidator(
            common_validators.validate_any_multicast_address
        ),
    ]
    ports: List[str]


class VlanEntry(FlyncBaseModel):
    """
    Represents a VLAN entry for a switch.

    Parameters
    ----------
    name : str
        Human-readable name for the VLAN.

    id : int
        VLAN ID (0-4095).

    default_priority : int
        Default frame priority for the VLAN (0-7).

    ports : list of str
        List of switch port names members of this VLAN.

    multicast : list of :class:`MulticastGroup`, optional
        List of multicast group configurations associated with this VLAN.
    """

    name: str
    id: int = Field(..., ge=0, le=4095)
    default_priority: int = Field(..., ge=0, le=7)
    ports: List[str]
    multicast: Optional[List[MulticastGroup]] = pydantic.Field(default=[])


class Drop(FlyncBaseModel):
    """
    Action that discards traffic on the selected egress ports.

    Parameters
    ----------
    type : Literal["drop"]
        Discriminator used by Pydantic.

    ports : list of str
        Egress ports where the drop action should be applied.
    """

    model_config = {"extra": "forbid"}
    type: Literal["drop"] = pydantic.Field(default="drop")
    ports: List[str]


class Mirror(FlyncBaseModel):
    """
    Action that mirrors incoming traffic to additional egress ports.

    Parameters
    ----------
    type : Literal["mirror"]
        Discriminator used by Pydantic.

    ports : list of str
        Egress ports that will receive the mirrored traffic.
    """

    model_config = {"extra": "forbid"}
    type: Literal["mirror"] = pydantic.Field(default="mirror")
    ports: List[str]


class ForceEgress(FlyncBaseModel):
    """
    Action that forces a packet to leave through a given set of ports,
    bypassing the normal forwarding decision.

    Parameters
    ----------
    type : Literal["force_egress"]
        Discriminator used by Pydantic.

    ports : list of str
        Egress ports to which the messages are force-forwarded.
    """

    model_config = {"extra": "forbid"}
    type: Literal["force_egress"] = pydantic.Field(default="force_egress")
    ports: List[str]


class VlanOverwrite(FlyncBaseModel):
    """
    Action that overwrites VLAN ID and/or PCP values on selected ports.

    Parameters
    ----------
    type : Literal["vlan_overwrite"]
        Discriminator used by Pydantic.

    overwrite_vlan_id : int, optional
        New VLAN identifier (0-4095). If ``None``, the VLAN ID is left unchanged.

    overwrite_vlan_pcp : int, optional
        New PCP value (0-7). If ``None``, the PCP value is left unchanged.

    ports : list of str
        Egress ports at which the overwriting should take place.
    """

    model_config = {"extra": "forbid"}
    type: Literal["vlan_overwrite"] = pydantic.Field(default="vlan_overwrite")
    overwrite_vlan_id: Optional[int] = pydantic.Field(default=None)
    overwrite_vlan_pcp: Optional[int] = pydantic.Field(default=None)
    ports: List[str]


class RemoveVlan(FlyncBaseModel):
    """
    Action that removes the VLAN tag from packets on the given ports.

    Parameters
    ----------
    type : Literal["remove_vlan"]
        Discriminator used by Pydantic.

    ports : list of str
        Egress ports where the VLAN tag will be removed.
    """

    model_config = {"extra": "forbid"}
    type: Literal["remove_vlan"] = pydantic.Field(default="remove_vlan")
    ports: List[str] = pydantic.Field(default=None)


class TCAMRule(FlyncBaseModel):
    """
    Definition of a TCAM (ternary content-addressable memory) rule for a
    switch.

    Parameters
    ----------
    name : str
        Name for the description of the TCAM rule.

    match_filter : :class:`~flync.model.flync_4_tsn.qos.FrameFilter`
        Packet-matching filter used to decide whether the rule applies.

    match_ports : list of str
        Ports to which the rule is bound.

    action : list of :class:`Drop` or :class:`Mirror` or \
    :class:`ForceEgress` or :class:`VlanOverwrite` or \
    :class:`RemoveVlan`
        One or more actions performed when the rule matches.
        The ``type`` field of each action class acts as the discriminating
        key for Pydantic.
    """

    model_config = {"extra": "forbid"}
    name: str
    match_filter: FrameFilter
    match_ports: List[str]
    action: List[
        (Drop | Mirror | VlanOverwrite | ForceEgress | RemoveVlan)
    ] = pydantic.Field()

    @model_validator(mode="after")
    def validate(self):
        # Check if the lists of ports having drop,
        # force_egress or mirror are mutually exclusive.
        drop_ports = []
        force_egress_ports = []
        mirror_ports = []
        for action in self.action:
            if action.type == "drop":
                drop_ports = action.ports
            if action.type == "force_egress":
                force_egress_ports = action.ports
            if action.type == "mirror":
                mirror_ports = action.ports
        all_ports = drop_ports + force_egress_ports + mirror_ports

        if len(all_ports) != len(set(all_ports)):
            raise ValueError(
                f"list of ports having actions drop, force_egress and mirror "
                f"are not mutually exclusive for tcam rule "
                f"with name {self.name} and id {self.rule_id}"
            )

        # Check if the lists of ports where vlans are overwritten and
        # removed are mutually exclusive
        remove_vlan_ports = []
        vlan_overwrite_ports = []
        for action in self.action:
            if action.type == "remove_vlan":
                remove_vlan_ports = action.ports
            if action.type == "vlan_overwrite":
                vlan_overwrite_ports = action.ports
        all_ports = remove_vlan_ports + vlan_overwrite_ports

        if len(all_ports) != len(set(all_ports)):
            raise ValueError(
                f"list of ports where vlans are overwritten and vlans are "
                f"removed are not mutually exclusive for tcam rule "
                f"with name {self.name} and id {self.rule_id}"
            )
        return self


@register_flync_model(pattern="*ecus/*/switches/*", multiple=True)
class Switch(FlyncBaseModel, UniqueName):
    """
    Represents an automotive Ethernet network switch configuration.

    Parameters
    ----------
    meta : :class:`~flync.model.flync_4_metadata.metadata.SwitchMetadata`
        Metadata associated with the switch, such as vendor-specific
        or implementation-specific attributes.

    name : str
        Name of the switch.

    ports : list of :class:`SwitchPort`
        List of external (connected to ECU ports) or internal
        (connected to internal ECU interfaces) switch ports.

    vlans : list of :class:`VlanEntry`
        List of VLAN entries configured on the switch.

    host_controller : \
    :class:`~flync.model.flync_4_ecu.controller.ControllerInterface`, optional
        Switch host controller configuration, if the switch is managed
        by an internal controller.
    
    tcam_rules : list of :class:`TCAMRule`, optional
        List of TCAM rules configured on the switch. These rules define
        packet-matching conditions and associated actions applied to
        ingress or egress traffic.

    """

    name: str
    tcam_rules: Optional[List[TCAMRule]] = pydantic.Field(default=[])
    ports: List[SwitchPort]
    vlans: List[VlanEntry]
    host_controller: Optional[ControllerInterface] = pydantic.Field(
        default=None
    )
    meta: SwitchMetadata = Field()

    @model_validator(mode="after")
    def validate(self):
        """
        Validate the QOS services defined on the switch port.
        """
        for port in self.ports:
            if port.traffic_classes:
                for tr in port.traffic_classes:

                    # Check if internal priority value of traffic classes
                    # is defined in ingress streams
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
                                    f"Not able to find any streams with "
                                    f"internal priority values {iv}. "
                                    f"Traffic class {tr.name}"
                                )
                    # Check if the shaper is ATS, the instance is defined
                    # on some port on ingress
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
                                f"No ATS Instance found for traffic class "
                                f"{tr.name}"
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
                                f"At least one of the field in Frame filter "
                                f"should be present. "
                                f"Stream {ing.name} Port {port.name}"
                            )
                        # if not str.protocol and  str.src_port:
                        #     raise ValueError(f"if source port is set,
                        #     then protocol should also be set.Stream
                        #     {ing.name} Port {port.name}")
                        # if not str.protocol and  str.dst_port:
                        #     raise ValueError(f"if destination port is set,
                        #     then protocol should also be set.Stream
                        #     {ing.name} Port {port.name}")

                    # Verify that the policer configuration is valid
                    if ing.policer:
                        if ing.policer.cbs < ing.max_sdu_size:
                            raise ValueError(
                                f" CBS should be greater than max frame size. "
                                f"Ingress stream {ing.name}"
                            )
                        if (
                            ing.policer.type == "single_rate_three_color"
                            or ing.policer.type == "double_rate_three_color"
                        ):
                            if ing.policer.ebs < ing.max_sdu_size:
                                raise ValueError(
                                    f" EBS should be greater than max frame "
                                    f"size. Ingress stream {ing.name}"
                                )
                            if ing.policer.ebs < ing.policer.cbs:
                                raise ValueError(
                                    f" EBS should be greater than CBS. "
                                    f"Ingress stream {ing.name}"
                                )

        # TCAM validaton rules
        # Check if each port in match_ports/action lists exist on the switch.
        switch_ports = []
        for port in self.ports:
            switch_ports.append(port.name)
        if self.tcam_rules is not None:
            print(switch_ports)
            for tcam_rule in self.tcam_rules:
                if tcam_rule is not None:
                    port_list = []
                    port_list = tcam_rule.match_ports
                    for port in port_list:
                        if port not in switch_ports:
                            raise ValueError(
                                f"{port} in tcam rule with "
                                f"name {tcam_rule.name} does not exist "
                                f"on the switch {self.name}"
                            )
                    for action in tcam_rule.action:
                        port_list = []
                        port_list = action.ports
                        for port in port_list:
                            if port not in switch_ports:
                                raise ValueError(
                                    f"{port} in tcam rule "
                                    f"action {action.type} "
                                    f"with name {tcam_rule.name} "
                                    f"does not exist on the switch {self.name}"
                                )

        # Check if the lists of ports having drop, force_egress or mirror
        # are mutually exclusive and check if the lists of ports where vlans
        # are overwritten and removed are mutually exclusive.
        if self.tcam_rules is not None:
            for tcam_rule in self.tcam_rules:
                if tcam_rule is not None:
                    tcam_rule.validate()

        # Check if  name are unique across a switch.
        names = []
        if self.tcam_rules is not None:
            for tcam_rule in self.tcam_rules:
                if tcam_rule is not None:
                    if tcam_rule.name in names:
                        raise ValueError(
                            f"{tcam_rule.name} is not a unique tcam rule "
                            f"name in the switch {self.name}"
                        )
                    names.append(tcam_rule.name)
        return self

    def get_port_by_name(self, name):
        for port in self.ports:
            if port.name == name:
                return port

    @classmethod
    def load_from_folder(cls, switch_file_path) -> List["Switch"]:
        logger = logging.getLogger(cls.__name__).getChild("load_from_folder")

        switch = utils.read_yaml(switch_file_path)
        switch = cls.model_validate(switch)

        logger.info(f"Parsed Switch: {switch.name}")
        return switch
