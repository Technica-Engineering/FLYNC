import logging
from typing import Any, List, Optional, Union, ClassVar, Dict, Literal

from pydantic import (
    Field,
    StrictBool,
    ValidationError,
    model_validator,
    field_validator,
    RootModel,
)

import flync.core.utils.base_utils as utils
from flync.core.utils.constants import Colors as color
from flync.core.base_models import FLYNCBaseModel
from flync.core.datatypes.ipaddress import IPv4AddressEntry, IPv6AddressEntry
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
        """
        Validate that every socket is bound to the same IPv4
        address as the one defined in the class.

        Raises:
            ValueError: If any socket's ``endpoint_address``
            differs from ``self.address``.
        """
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
        """
        Validate that every socket is bound to the same IPv6
        address as the one defined in the class.

        Raises:
            ValueError: If any socket's ``endpoint_address``
            differs from ``self.address``.
        """
        for socket in self.sockets:
            if str(socket.endpoint_address) != str(self.address):
                raise ValueError(
                    "Sockets can be tied to the same endpoint IPv6 address"
                )
        return self


class DeploymentUnion(RootModel):
    """
    Union type representing a deployment configuration for a socket.
    This model wraps a union of different deployment models and uses the
    ``deployment_type`` field as a discriminator to determine which specific
    deployment model is present.

    Possible types
    --------------
    :class:\
    `~flync.model.flync_4_someip.deployment.SOMEIPServiceConsumerDeployment` \
    or \
    :class:\
    `~flync.model.flync_4_someip.deployment.SOMEIPServiceProviderDeployment` \
    :class:\
    `~flync.model.flync_4_someip.deployment.SOMEIPSDDeployment` \
    or \
    :class:`~flync.model.flync_4_vsm.vsm.VSMConfig` or \
    :class:`~flync.model.flync_4_vsm.vsm.PowerDistributor` or \
    :class:`~flync.model.flync_4_vsm.vsm.VSMMaster` or \
    :class:`~flync.model.flync_4_signal.ethernet_npdu.\
    NPDUContainerTransmitterDeployment` \
    or \
    :class:`~flync.model.flync_4_signal.ethernet_npdu.\
    NPDUContainerReceiverDeployment`
    """

    root: (
        SOMEIPServiceConsumerDeployment
        | SOMEIPSDDeployment
        | SOMEIPServiceProviderDeployment
        | VSMConfig
        | PowerDistributor
        | VSMMaster
        | NPDUContainerReceiverDeployment
        | NPDUContainerTransmitterDeployment
    ) = Field(discriminator="deployment_type")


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

    deployments : list of deployment in the socket.

    """

    endpoint_address: str = Field()
    # Find a way to deal with socket address as None : ExternalDiagnostic
    name: str = Field()
    port_no: int = Field()
    deployments: Optional[List[DeploymentUnion]] = Field(default=[])

    @field_validator("deployments", mode="before")
    def drop_invalid_deployment(cls, deployment):
        """
        Drop invalid deployments from the list of deployments.
        """
        logger = logging.getLogger(cls.__name__).getChild(
            "filter_invalid_deployments"
        )
        valid_deployment = []
        idx = 0
        for dep in deployment:
            try:
                DeploymentUnion.model_validate(dep)
                valid_deployment.append(dep)
            except ValidationError as e:
                logger.warning(
                    f"{color.ORANGE.value} Warning: "
                    f"Validation error in deployment {idx} of socket "
                    f"Skipping to the next deployment - {e}"
                    f"{color.RESET.value}"
                )
            idx = idx + 1
        return valid_deployment

    @classmethod
    def add_sockets_to_ip(cls, sockets):
        """
        Associate the given socket definitions with the match
        ing ECU IP objects.

        Raises:
            ValueError: If a socket’s endpoint address does not belong to any
                virtual interface in the ECU, or if the address is found on a
                virtual interface whose VLAN name differs
                from the one supplied.
        """
        from flync.model.flync_4_ecu.controller import Controller

        controllers = Controller.INSTANCES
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
        """
        Ensure that a socket of type *someip* does not
        specify a multicast endpoint.

        Raises:
            ValueError: If a deployment of type ``someip``
            has ``find_service_multicast``set (TCP sockets
            cannot use multicast endpoints).
        """
        for deployment in self.deployments:

            if (
                deployment.root.deployment_type == "someip_consumer"
                or deployment.root.deployment_type == "someip_provider"
            ) and deployment.root.find_service_multicast is not None:
                raise ValueError(
                    f"TCP Socket cannot have a multicast endpoint. "
                    f"Socket {self.name} "
                )
        return self

    @field_validator("tcp_profile", mode="after")
    @classmethod
    def _lookup_tcp_profile_from_id(cls, value):
        """
        Resolve the integer ``tcp_profile`` identifier to a
        registered ``TcpOption`` instance.

        Raises:
            AssertionError: If the supplied ``value`` does not
            correspond to any existing``TcpOption`` (i.e., the
            profile cannot be found in ``TcpOption.INSTANCES``).
        """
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
