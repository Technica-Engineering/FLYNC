import logging
from typing import Any, List, Optional, Union, ClassVar, Dict, Literal

from pydantic import (
    Field,
    StrictBool,
    ValidationError,
    model_validator,
    parse_obj_as,
    validator,
    field_validator,
)

import flync.core.utils.base_utils as utils
from flync.core.utils.constants import Colors as color
from flync.core.base_models import FLYNCBaseModel
from flync.model.datatypes.ipaddress import IPv4AddressEntry, IPv6AddressEntry
from flync.model.flync_4_signal import (
    NPDUContainerReceiverDeployment,
    NPDUContainerTransmitterDeployment,
)
from flync.model.flync_4_someip import (
    SOMEIPSDDeployment,
    SOMEIPServiceConsumerDeployment,
    SOMEIPServiceProviderDeployment,
)
from flync.model.flync_4_vsm import PowerDistributor, VSMConfig, VSMMaster


class IPv4AddressEndpoint(IPv4AddressEntry):
    """
    Represents an IPv4 address endpoint for a network interface.

    Parameters
    ----------
    sockets : list of :class:`~flync.model.flync_4_ecu.sockets.SocketTCP` or \
    :class:`~flync.model.flync_4_ecu.sockets.SocketUDP`
        TCP and UDP sockets that are part of this IPv4 address endpoint.
    """

    sockets: Optional[List[Union["SocketTCP", "SocketUDP"]]] = Field(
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


class IPv6AddressEndpoint(IPv6AddressEntry):
    """
    Represents an IPv6 address endpoint for a network interface.

    Parameters
    ----------
    sockets : list of :class:`~flync.model.flync_4_ecu.sockets.SocketTCP` or \
    :class:`~flync.model.flync_4_ecu.sockets.SocketUDP`
        TCP and UDP sockets that are part of this IPv6 address endpoint.
    """

    sockets: Optional[List[Union["SocketTCP", "SocketUDP"]]] = Field(
        default=[], exclude=True
    )

    @model_validator(mode="after")
    def check_if_sockets_have_the_same_ip(self):
        for socket in self.sockets:
            if str(socket.endpoint_address) != str(self.address):
                raise ValueError(
                    "Sockets can be tied to the same endpoint IPv6 address"
                )
        return self


class Socket(FLYNCBaseModel):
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
    `~flync.model.flync_4_someip.deployment.SOMEIPServiceConsumerDeployment` \
    or \
    :class:\
    `~flync.model.flync_4_someip.deployment.SOMEIPServiceProviderDeployment` \
    or \
    :class:`~flync.model.flync_4_vsm.vsm.VSMConfig` or \
    :class:`~flync.model.flync_4_vsm.vsm.PowerDistributor` or \
    :class:`~flync.model.flync_4_vsm.vsm.VSMMaster` or \
    :class:`~flync.model.flync_4_signal.ethernet_npdu.\
    NPDUContainerReceiverDeployment` \
    or \
    :class:`~flync.model.flync_4_signal.ethernet_npdu.\
    NPDUContainerTransmitterDeployment`
        A list of deployment specifications associated with this socket.
    """

    endpoint_address: str = Field()
    # Find a way to deal with socket address as None : ExternalDiagnostic
    name: str = Field()
    port_no: int = Field()
    deployments: Optional[
        List[
            Union[
                SOMEIPSDDeployment,
                SOMEIPServiceConsumerDeployment,
                SOMEIPServiceProviderDeployment,
                VSMConfig,
                PowerDistributor,
                VSMMaster,
                NPDUContainerReceiverDeployment,
                NPDUContainerTransmitterDeployment,
            ]
        ]
    ] = Field(default=[])

    # ------------------------------------------------------------------
    # Validation that removes bad deployments
    # ------------------------------------------------------------------
    @validator("deployments", pre=True, each_item=False)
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
        allowed_deployments = (
            SOMEIPSDDeployment
            | SOMEIPServiceConsumerDeployment
            | SOMEIPServiceProviderDeployment
            | VSMConfig
            | PowerDistributor
            | VSMMaster
            | NPDUContainerReceiverDeployment
            | NPDUContainerTransmitterDeployment
        )

        filtered: List[Any] = []
        for idx, item in enumerate(raw_list):
            try:
                # ``parse_obj_as`` attempts the Union conversion.
                parsed = parse_obj_as(allowed_deployments, item)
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

        controllers = Controller._INSTANCES
        for vlans in sockets:
            for socket in vlans["sockets"]:
                exists_ok = False
                if socket["protocol"] == "tcp":
                    validated_socket = SocketTCP.model_validate(socket)
                else:
                    validated_socket = SocketUDP.model_validate(socket)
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


class TCPOption(FLYNCBaseModel):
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

    INSTANCES: ClassVar[Dict[Any, "TCPOption"]] = {}
    tcp_profile_id: int = Field()
    nagle: Optional[StrictBool] = Field(default=False)
    keepalive_enabled: Optional[StrictBool] = Field(default=True)
    keepidle: Optional[int] = Field(default=10)
    keepcount: Optional[int] = Field(default=10)
    keepintvl: Optional[int] = Field(default=2)
    user_timeout: Optional[int] = Field(default=28)
    congestion_avoidance: Optional[Literal["reno", "cubic", "bbr"]] = Field(
        default="reno"
    )
    tcp_maxseg: Optional[int] = Field(default=1460)
    tcp_quickack: Optional[StrictBool] = Field(default=False)
    tcp_syncnt: Optional[int] = Field(default=6)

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


class UDPOption(FLYNCBaseModel):
    """
    UDP options that can be enabled for a connection.

    Parameters
    ----------
    udp_cork : bool
        Enables buffering of UDP messages before they are sent.
    """

    udp_cork: Optional[StrictBool] = Field(default=False)


class SocketTCP(Socket):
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

    protocol: Literal["tcp"] = Field(default="tcp")
    tcp_profile: int = Field()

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

    @field_validator("tcp_profile", mode="after")
    @classmethod
    def _lookup_tcp_profile_from_id(cls, value):

        tcp_profile_no = value

        tcp = TCPOption.INSTANCES.get((tcp_profile_no))
        assert tcp, (
            f"did not find a TCP profile matching the provided "
            f'key "{value}"'
        )
        return value


class SocketUDP(Socket):
    """
    Represents a UDP socket.

    Parameters
    ----------
    protocol : Literal["udp"]
        Transport protocol for the socket. Fixed to ``"udp"``.
    udp_options : list of :class:`UDPOption`:
        The UDP options that can be configured for this socket.
    """

    protocol: Literal["udp"] = Field(default="udp")
    udp_options: Optional[UDPOption] = Field(default=UDPOption(udp_cork=False))
