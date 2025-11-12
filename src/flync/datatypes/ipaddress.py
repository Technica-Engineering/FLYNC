import pydantic
from pydantic import model_validator
from flync.base_model import FlyncBaseModel
from flync.flync_4_someip.deployment import (
    SomeIpServiceProviderDeployment,
    SomeIpServiceConsumerDeployment,
)
from flync.flync_4_vsm.vsm import VSMConfig, PowerDistributor
from ipaddress import IPv4Address, IPv6Address
from typing import List, Optional, Union, Dict
import typing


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
    ip: str = pydantic.Field()
    name: str = pydantic.Field()
    port_no: int = pydantic.Field()
    deployments: List[
        Dict[
            str,
            Union[
                SomeIpServiceConsumerDeployment,
                SomeIpServiceConsumerDeployment,
                VSMConfig,
                PowerDistributor,
            ],
        ]
    ] = pydantic.Field(default=[])
    vsm_master: bool = pydantic.Field(default=False)


class TCPOption(FlyncBaseModel):
    """
    TCP options that can be enabled for a connection

    Parameters:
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

    """

    protocol: typing.Literal["tcp"] = pydantic.Field(default="tcp")
    tcp_options: TCPOption = pydantic.Field()

    @model_validator(mode="after")
    def check_multicast_endpoint(self):
        for deployment in self.deployments:
            value = next(iter(deployment.values()))

            if (
                value.deployment_type == "someip"
                and value.multicast_endpoint is not None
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


class Ipv4AddressEntry(FlyncBaseModel):
    """
    Represents an IPv4 address entry for a network interface.

    Parameters:
        - address (:class:`IPv4Address`): The IPv4 address.
        - ipv4netmask (:class:`IPv4Address`): The subnet mask in IPv4 format.
    """

    model_config = {"extra": "forbid"}
    address: IPv4Address = pydantic.Field()
    ipv4netmask: IPv4Address = pydantic.Field()
    sockets: Optional[List[Union["SocketsTCP", "SocketsUDP"]]] = pydantic.Field(
        default=[], exclude=True
    )


class Ipv6AddressEntry(FlyncBaseModel):
    """
    Represents an IPv6 address entry for a network interface.

    Parameters:
        - address (:class:`IPv6Address`): The IPv6 address.
        - ipv6prefix (int): The prefix length (0-128).
    """

    model_config = {"extra": "forbid"}
    address: IPv6Address = pydantic.Field()
    ipv6prefix: int = pydantic.Field(..., ge=0, le=128)
    sockets: Optional[List[Union["SocketsTCP", "SocketsUDP"]]] = pydantic.Field(
        default=[], exclude=True
    )
