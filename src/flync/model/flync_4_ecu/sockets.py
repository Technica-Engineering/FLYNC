import pydantic
from pydantic import model_validator, ValidationError, parse_obj_as, StrictBool
from flync.core.base_models.base_model import FlyncBaseModel
from flync.model.flync_4_someip.deployment import (
    SomeIpServiceProviderDeployment,
    SomeIpServiceConsumerDeployment,
)
from flync.model.flync_4_signal.ethernet_npdu import (
    NPduContainerReceiverDeployment,
    NPduContainerTransmitterDeployment,
)
import logging
from flync.model.flync_4_vsm.vsm import VsmConfig, PowerDistributor, VsmMaster
from typing import List, Optional, Union, Any
from flync.model.datatypes.ipaddress import Ipv4AddressEntry, Ipv6AddressEntry
import flync.core.utils.base_utils as utils
from flync.core.utils.constants import Colors as color

import typing


class Ipv4AddressEndpoint(Ipv4AddressEntry):
    """
    Represents an IPv4 address endpoint for a network interface.

    Parameters
    ----------
    sockets : list of :class:`~flync.model.flync_4_ecu.sockets.SocketTcp` or \
    :class:`~flync.model.flync_4_ecu.sockets.SocketUdp`
        TCP and UDP sockets that are part of this IPv4 address endpoint.
    """

    sockets: Optional[List[Union["SocketTcp", "SocketUdp"]]] = pydantic.Field(
        default=[], exclude=True
    )

    @model_validator(mode="after")
    def check_if_sockets_have_the_same_ip(self):
        for socket in self.sockets:
            if str(socket.endpoint_address) != str(self.address):
                raise ValueError(
                    "Sockets can be tied to the same endpoint IpV4 address"
                )

        return self


class Ipv6AddressEndpoint(Ipv6AddressEntry):
    """
    Represents an IPv6 address endpoint for a network interface.

    Parameters
    ----------
    sockets : list of :class:`~flync.model.flync_4_ecu.sockets.SocketTcp` or \
    :class:`~flync.model.flync_4_ecu.sockets.SocketUdp`
        TCP and UDP sockets that are part of this IPv6 address endpoint.
    """

    sockets: Optional[List[Union["SocketTcp", "SocketUdp"]]] = pydantic.Field(
        default=[], exclude=True
    )

    @model_validator(mode="after")
    def check_if_sockets_have_the_same_ip(self):
        for socket in self.sockets:
            if str(socket.endpoint_address) != str(self.address):
                raise ValueError(
                    "Sockets can be tied to the same endpoint Ipv6 address"
                )
        return self


class Socket(FlyncBaseModel):
    """
    Defines a virtual-interface socket that is bound to a specific IP
    address.

    Parameters
    ----------
    ip : str
        The IP address assigned to the socket.

    name : str
        A readable identifier for the socket.

    port_no : int
        The port number the socket uses for communication.

    deployments : list of \
    :class:\
    `~flync.model.flync_4_someip.deployment.SomeIpServiceConsumerDeployment` \
    or \
    :class:\
    `~flync.model.flync_4_someip.deployment.SomeIpServiceProviderDeployment` \
    or \
    :class:`~flync.model.flync_4_vsm.vsm.VsmConfig` or \
    :class:`~flync.model.flync_4_vsm.vsm.PowerDistributor` or \
    :class:`~flync.model.flync_4_vsm.vsm.VsmMaster` or \
    :class:`~flync.model.flync_4_signal.ethernet_npdu.\
    NPduContainerReceiverDeployment` \
    or \
    :class:`~flync.model.flync_4_signal.ethernet_npdu.\
    NPduContainerTransmitterDeployment`
        A list of deployment specifications associated with this socket.
    """

    endpoint_address: str = (
        pydantic.Field()
    )  # Find a way to deal with socket address as None : ExternalDiagnostic
    name: str = pydantic.Field()
    port_no: int = pydantic.Field()
    deployments: List[
        Union[
            SomeIpServiceConsumerDeployment,
            SomeIpServiceProviderDeployment,
            VsmConfig,
            PowerDistributor,
            VsmMaster,
            NPduContainerReceiverDeployment,
            NPduContainerTransmitterDeployment,
        ]
    ] = pydantic.Field(default=[])

    # ------------------------------------------------------------------
    # Validation that removes bad deployments
    # ------------------------------------------------------------------
    @pydantic.validator("deployments", pre=True, each_item=False)
    def _filter_invalid_deployments(
        cls, raw_list: Any, values: dict, **kwargs
    ) -> List[Any]:
        """
        *raw_list* is the list that comes straight from the input data.
        We try to coerce each element into the Union of allowed
        deployment models.  Elements that raise a ValidationError are
        dropped, and a debug‑level log entry is emitted.
        """
        socket_name: str = values.get("name", "<unknown>")
        logger = logging.getLogger(cls.__name__).getChild(
            "filter_invalid_deployments"
        )
        if raw_list is None:
            return []

        # The Union we want to try against – keep it in a variable for reuse.
        AllowedUnion = Union[
            SomeIpServiceConsumerDeployment,
            SomeIpServiceProviderDeployment,
            VsmConfig,
            PowerDistributor,
            VsmMaster,
            NPduContainerReceiverDeployment,
            NPduContainerTransmitterDeployment,
        ]

        filtered: List[Any] = []
        for idx, item in enumerate(raw_list):
            try:
                # ``parse_obj_as`` attempts the Union conversion.
                parsed = parse_obj_as(AllowedUnion, item)
                filtered.append(parsed)
            except ValidationError as e:
                logger.warning(
                    f"{color.ORANGE.value} Warning: "
                    f"Validation error in deployment {idx} of socket "
                    f"{socket_name}. "
                    f"Skipping to the next deployment - {e}"
                    f"{color.RESET.value}"
                )
        return filtered

    @classmethod
    def add_sockets_to_ip(cls, sockets):

        from flync.model.flync_4_ecu.controller import Controller

        controllers = Controller.INSTANCES
        for vlans in sockets:
            for socket in vlans["sockets"]:
                exists_ok = False
                if socket["protocol"] == "tcp":
                    validated_socket = SocketTcp.model_validate(socket)
                else:
                    validated_socket = SocketUdp.model_validate(socket)
                for controller in controllers:
                    for interface in controller.interfaces:
                        for v_int in interface.virtual_interfaces:
                            for ip_addr in v_int.addresses:
                                if (
                                    str(ip_addr.address)
                                    == socket["endpoint_address"]
                                ):
                                    if v_int.name != vlans["vlan_name"]:
                                        raise ValueError(
                                            f"The endpoint address for the "
                                            f"socket is not a part of the "
                                            f"virtual_interace "
                                            f"{vlans['vlan_name']}"
                                        )
                                    ip_addr.sockets.append(validated_socket)
                                    exists_ok = True
                                    break
                if not exists_ok:
                    raise ValueError(
                        f"The IP {socket['endpoint_address']} for socket "
                        f"{validated_socket['name']} does not exist in ecu"
                    )

    @classmethod
    def load_from_folder(cls, socket_files_path) -> List["Socket"]:

        # logger = logging.getLogger(cls.__name__).getChild("load_from_folder")
        sockets = []
        for file in socket_files_path:
            socket = utils.read_yaml(file)
            sockets.append(socket)
        cls.add_sockets_to_ip(sockets)
        return sockets


class TcpOption(FlyncBaseModel):
    """
    TCP options that can be enabled for a connection.

    Parameters
    ----------
    tcp_profile_id : int
        Unique identifier of the TCP profile.

    nagle : strict_bool
        Enable or disable Nagle algorithm.

    keepalive_enabled : bool
        Enable or disable the TCP keep-alive option.

    keepidle : int
        Seconds the connection must stay idle before the first
        keep-alive probe is sent.

    keepcount : int
        Maximum number of keep-alive probes that may be sent before the
        connection is dropped.

    keepintvl : int
        Seconds between successive keep-alive probes.

    user_timeout : int
        Maximum time in seconds that unacknowledged data may remain
        before the connection is closed.

    congestion_avoidance : str
        Congestion-avoidance algorithm to use (e.g., ``Reno``, ``cubic``,
        or ``bbr``).

    tcp_maxseg : int
        Maximum segment size for outgoing TCP packets.

    tcp_quickack : bool
        Enable or disable the “quick-ack” feature.

    tcp_syncnt : int
        Number of SYN retransmissions TCP may perform before aborting
        the connection attempt.
    """

    INSTANCES: typing.ClassVar[typing.Dict[typing.Any, "TcpOption"]] = {}
    tcp_profile_id: int = pydantic.Field()
    nagle: Optional[StrictBool] = pydantic.Field(default=False)
    keepalive_enabled: Optional[StrictBool] = pydantic.Field(default=True)
    keepidle: Optional[int] = pydantic.Field(default=10)
    keepcount: Optional[int] = pydantic.Field(default=10)
    keepintvl: Optional[int] = pydantic.Field(default=2)
    user_timeout: Optional[int] = pydantic.Field(default=28)
    congestion_avoidance: Optional[typing.Literal["reno", "cubic", "bbr"]] = (
        pydantic.Field(default="reno")
    )
    tcp_maxseg: Optional[int] = pydantic.Field(default=1460)
    tcp_quickack: Optional[StrictBool] = pydantic.Field(default=False)
    tcp_syncnt: Optional[int] = pydantic.Field(default=6)

    def model_post_init(self, __context):
        self.INSTANCES[(self.tcp_profile_id)] = self
        return super().model_post_init(__context)

    @classmethod
    def load_from_folder(cls, path_tcp_options_profiles):
        logger = logging.getLogger(cls.__name__).getChild("load_from_folder")
        logger.info(f"Found TCP Profiles: {path_tcp_options_profiles} ")
        tcp_profiles = []
        tcp_options = utils.read_yaml(path_tcp_options_profiles)
        tcp_profiles.extend(tcp_options["tcp_profiles"])
        validated_tcp_profiles = []
        for profile in tcp_profiles:
            try:
                profile = cls.model_validate(profile)
                validated_tcp_profiles.append(profile)
            except (ValueError, ValidationError) as e:
                logger.warning(
                    f"{color.ORANGE.value} "
                    f"Validation error in TCP Profile, "
                    f"not added to the config {e}. "
                    f"{color.RESET.value}"
                )
        logger.info("Successfully loaded TCP profiles")
        return validated_tcp_profiles


class UdpOption(FlyncBaseModel):
    """
    UDP options that can be enabled for a connection.

    Parameters
    ----------
    udp_cork : bool
        Enables buffering of UDP messages before they are sent.
    """

    udp_cork: bool = pydantic.Field(default=False)


class SocketTcp(Socket):
    """
    Represents a TCP socket.

    Parameters
    ----------
    protocol : Literal["tcp"]
        Transport protocol for the socket. Fixed to ``"tcp"``.
    tcp_profile : int
        The unique identifier of the TCP profile whose options
        are applied to the socket.
    """

    protocol: typing.Literal["tcp"] = pydantic.Field(default="tcp")
    tcp_profile: int = pydantic.Field()

    @model_validator(mode="after")
    def check_multicast_endpoint(self):
        for deployment in self.deployments:

            if (
                deployment.deployment_type == "someip"
                and deployment.find_service_multicast is not None
            ):
                raise ValueError(
                    f"TCP Socket cannot have a multicast endpoint. "
                    f"Socket {self.name} "
                )
        return self

    @pydantic.field_validator("tcp_profile", mode="after")
    @classmethod
    def _lookup_tcp_profile_from_id(cls, value):

        tcp_profile_no = value

        tcp = TcpOption.INSTANCES.get((tcp_profile_no))
        assert tcp, (
            f"did not find a TCP profile matching the provided "
            f'key "{value}"'
        )
        return value


class SocketUdp(Socket):
    """
    Represents a UDP socket.

    Parameters
    ----------
    protocol : Literal["udp"]
        Transport protocol for the socket. Fixed to ``"udp"``.
    udp_options : list of :class:`UdpOption`:
        The UDP options that can be configured for this socket.
    """

    protocol: typing.Literal["udp"] = pydantic.Field(default="udp")
    udp_options: UdpOption = pydantic.Field()
