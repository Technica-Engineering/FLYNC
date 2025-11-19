import pydantic
from pydantic import model_validator
from flync.base_model import FlyncBaseModel
from flync.flync_4_someip.deployment import (
    SomeIpServiceProviderDeployment,
    SomeIpServiceConsumerDeployment,
)
from flync.flync_4_vsm.vsm import VSMConfig, PowerDistributor, VSMMaster
from typing import List, Optional, Union, Dict
from ipaddress import IPv4Address, IPv6Address
from flync.datatypes.ipaddress import Ipv4AddressEntry, Ipv6AddressEntry
import yaml
import typing


class Ipv4AddressEndpoint(Ipv4AddressEntry):
    """
    Represents an IPv4 address entry for a network interface.

    Parameters:
        - sockets(SocketsTCP, socketsUDP): List of TCP and UDP sockets that are part of the IPV4 address
    """
    sockets: Optional[List[Union["SocketsTCP", "SocketsUDP"]]] = pydantic.Field(
        default=[], exclude=True
    )


class Ipv6AddressEndpoint(Ipv6AddressEntry):
    """
    Represents an IPv6 address entry for a network interface.

    Parameters:
        - sockets(SocketsTCP, socketsUDP): List of TCP and UDP sockets that are part of the IPV6 address
    """
    sockets: Optional[List[Union["SocketsTCP", "SocketsUDP"]]] = pydantic.Field(
        default=[], exclude=True
    )

class Sockets(FlyncBaseModel):
    """
    Defines a socket for a IP address in virtual interface.

    Parameters:
        - ip (str): The IP address that the socket is tied to.
        - name (str): The name of the socket.
        - port_no (int): The port no. that the socket uses to communicate.
        - deployments (List[Dict[str,Union[SomeIpServiceConsumerDeployment,SomeIpServiceConsumerDeployment,VSMConfig,PowerDistributor]]]): The list of all the deployments for that particular socket.
    """

    model_config = {"extra": "forbid"}
    endpoint_address: str = (
        pydantic.Field()
    )  # Find a way to deal with socket address as None : ExternalDiagnostic
    name: str = pydantic.Field()
    port_no: int = pydantic.Field()
    deployments: List[
        Union[
            SomeIpServiceConsumerDeployment,
            SomeIpServiceProviderDeployment,
            VSMConfig,
            PowerDistributor,
            VSMMaster,
        ]
    ] = pydantic.Field(default=[])


class TCPOption(FlyncBaseModel):
    """
    TCP options that can be enabled for a connection

    Parameters:
        - tcp_profile_id (int): The unique ID identifying the TCP profile.
        - no_delay (bool): Enable or disable the NAGEL algorithm.
        - keepalive_enabed (bool): Enable or disable the keepalive option.
        - keepidle (int): The time (in seconds) the connection needs to remain idle before TCP starts sending keepalive probes
        - keepcount (int): The maximum number of keepalive probes TCP should send before dropping the connection.
        - keepintvl (int): The time (in seconds) between individual keepalive probes.
        - user_timeout (int): The maximum time (in seconds) that a data can remain unacknowledged before closing a connection.
        - congestion_avoidance (str): the congestion avoidance algorithm that is to be used by the TCP stack. Reno, cubic or bbr.
        - tcp_maxseg (int): The maximum segment size for outgoing TCP packets.
        - tcp_quickack (bool): Enable / disable the quick ack.
        - tcp_syncnt (int): Set the number of SYN retransmits that TCP should send before aborting the attempt to connect.

    """

    tcp_profile_id: int = pydantic.Field()
    no_delay: Optional[bool] = pydantic.Field(default=True)
    keepalive_enabled: Optional[bool] = pydantic.Field(default=True)
    keepidle: Optional[int] = pydantic.Field(default=10)
    keepcount: Optional[int] = pydantic.Field(default=10)
    keepintvl: Optional[int] = pydantic.Field(default=2)
    user_timeout: Optional[int] = pydantic.Field(default=28)
    congestion_avoidance: Optional[typing.Literal["reno", "cubic", "bbr"]] = (
        pydantic.Field(default="reno")
    )
    tcp_maxseg: Optional[int] = pydantic.Field(default=1460)
    tcp_quickack: Optional[bool] = pydantic.Field(default=False)
    tcp_syncnt: Optional[int] = pydantic.Field(default=6)

    def load_from_folder(base_dir):
        path_yaml = base_dir / "general" / "tcp_profiles.yml"
        if not path_yaml.exists():
            path_yaml = base_dir / "general" / "tcp_profiles.yaml"
            if not path_yaml.exists():
                return []
        tcp_profiles = []
        with open(path_yaml, "r", encoding="utf-8") as file:
            someip_times = yaml.load(file, yaml.SafeLoader)
            tcp_profiles.extend(someip_times["tcp_profiles"])
        return tcp_profiles


class UDPOption(FlyncBaseModel):
    """UDP options that can be enabled for a connection

    Args:
        UDP_CORK (bool): Enables buffering of UDP message before sending.

    """

    # To add more parameters in the future.
    udp_cork: bool = pydantic.Field(default=False)


class SocketsTCP(Sockets):
    """
    Represent a TCP socket

    Args:
        tcp_options [TCPOption] : Represent the TCP options that can be set.
        tcp_profie (int): The unique id identifying the TCP profile used for the TCP options.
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
                    f"TCP Socket cannot have a multicast endpoint. Socket {self.name} "
                )
        return self


class SocketsUDP(Sockets):
    """
    Represent a UDP socket

    Args:
        udp_options [UDPOption] : Represent the UDP options that can be set.

    """

    protocol: typing.Literal["udp"] = pydantic.Field(default="udp")
    udp_options: UDPOption = pydantic.Field()
