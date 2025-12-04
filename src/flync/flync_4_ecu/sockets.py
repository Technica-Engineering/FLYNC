import pydantic
from pydantic import model_validator, ValidationError, parse_obj_as
from flync.base_model import FlyncBaseModel
from flync.flync_4_someip.deployment import (
    SomeIpServiceProviderDeployment,
    SomeIpServiceConsumerDeployment,
)
from flync.flync_4_fdn.fdn import nPDU_Ethernet
import logging
from flync.flync_4_vsm.vsm import VSMConfig, PowerDistributor, VSMMaster
from typing import List, Optional, Union, Any
from ipaddress import IPv4Address, IPv6Address
from flync.datatypes.ipaddress import Ipv4AddressEntry, Ipv6AddressEntry
from pydantic import model_validator,StrictBool


import yaml
import typing

RED = "\033[91m"  # bright red ( validation error in one of the system level directory while loading the model)
YELLOW = "\033[93m"  # bright yellow( Details about the validation error in any of the component. For e.g. ecu or controloller)
GREEN = "\033[92m"  # bright green
ORANGE = "\033[38;5;208m"  # orange (256‑color mode) (Validation error that are warnings and skip the parsing of that component and skips to the next without actually breaking the model)
RESET = "\033[0m"  # reset to default terminal colour


class Ipv4AddressEndpoint(Ipv4AddressEntry):
    """
    Represents an IPv4 address entry for a network interface.

    Parameters:
        - sockets(SocketsTCP, SocketUDP): List of TCP and UDP sockets that are part of the IPV4 address
    """

    sockets: Optional[List[Union["SocketTCP", "SocketUDP"]]] = pydantic.Field(
        default=[], exclude=True
    )
    @model_validator(mode="after")
    def check_if_sockets_have_the_same_ip(self):
        for socket in self.sockets:
            if str(socket.endpoint_address) != str(self.address):
                raise ValueError("Sockets can be tied to the same endpoint IpV4 address")        

        return self


class Ipv6AddressEndpoint(Ipv6AddressEntry):
    """
    Represents an IPv6 address entry for a network interface.

    Parameters:
        - sockets(SocketTCP, SocketUDP): List of TCP and UDP sockets that are part of the IPV6 address
    """

    sockets: Optional[List[Union["SocketTCP", "SocketUDP"]]] = pydantic.Field(
        default=[], exclude=True
    )
    @model_validator(mode="after")
    def check_if_sockets_have_the_same_ip(self):
        for socket in self.sockets:
            if str(socket.endpoint_address) != str(self.address):
                raise ValueError("Sockets can be tied to the same endpoint Ipv6 address")        
        return self


class Socket(FlyncBaseModel):
    """
    Defines a socket for a IP address in virtual interface.

    Parameters:
        - ip (str): The IP address that the socket is tied to.
        - name (str): The name of the socket.
        - port_no (int): The port no. that the socket uses to communicate.
        - deployments (List[Dict[str,Union[SomeIpServiceConsumerDeployment,SomeIpServiceConsumerDeployment,VSMConfig,PowerDistributor]]]): The list of all the deployments for that particular socket.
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
            VSMConfig,
            PowerDistributor,
            VSMMaster,
            nPDU_Ethernet,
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
        logger = logging.getLogger(cls.__name__).getChild("filter_invalid_deployments")
        if raw_list is None:
            return []

        # The Union we want to try against – keep it in a variable for reuse.
        AllowedUnion = Union[
            SomeIpServiceConsumerDeployment,
            SomeIpServiceProviderDeployment,
            VSMConfig,
            PowerDistributor,
            VSMMaster,
            nPDU_Ethernet,
        ]

        filtered: List[Any] = []
        for idx, item in enumerate(raw_list):
            try:
                # ``parse_obj_as`` attempts the Union conversion.
                parsed = parse_obj_as(AllowedUnion, item)
                filtered.append(parsed)
            except ValidationError as e:
                logger.warning(
                    f"{ORANGE} Warning :  Validation error in deployment {idx} of socket {socket_name}. Skipping to the next deployment - {e} {RESET}"
                )
        return filtered

    @classmethod
    def add_sockets_to_ip(cls, sockets):

        from flync.flync_4_ecu.controller import Controller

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
                                if str(ip_addr.address) == socket["endpoint_address"]:
                                    if v_int.name != vlans["vlan_name"]:
                                        raise ValueError(
                                            f"The endpoint address for the socket is not a part of the virtual_interace {vlans['vlan_name']}"
                                        )
                                    ip_addr.sockets.append(validated_socket)
                                    exists_ok = True
                                    break
                if not exists_ok:
                    raise ValueError(
                        f"The IP {socket['endpoint_address']} for socket {validated_socket['name']} does not exist in ecu"
                    )

    @classmethod
    def load_from_folder(cls, socket_files_path) -> List["Sockets"]:

        logger = logging.getLogger(cls.__name__).getChild("load_from_folder")
        sockets = []
        logger.info(f"Found Socket files: {[f.name for f in socket_files_path]}")
        for file in socket_files_path:

            with open(file, "r", encoding="utf-8") as f:
                socket = yaml.load(f, yaml.SafeLoader)
                logger.info(f"Parsed socket file: {file.name}")
                sockets.append(socket)

        cls.add_sockets_to_ip(sockets)
        return sockets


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
    INSTANCES: typing.ClassVar[typing.Dict[typing.Any, "TCPOption"]] = {}
    tcp_profile_id: int = pydantic.Field()
    no_delay: Optional[StrictBool] = pydantic.Field(default=True)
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
        with open(path_tcp_options_profiles, "r", encoding="utf-8") as file:
            tcp_options = yaml.load(file, yaml.SafeLoader)
            tcp_profiles.extend(tcp_options["tcp_profiles"])
        validated_tcp_profiles = []
        for profile in tcp_profiles:
            try:
                profile = cls.model_validate(profile)
                validated_tcp_profiles.append(profile)
            except (ValueError, ValidationError) as e:
                logger.warning(
                    f"{ORANGE} Validation error in TCP Profile, not added to the config {e}. {RESET}"
                )
        logger.info("Successfully loaded TCP profiles")
        return validated_tcp_profiles


class UDPOption(FlyncBaseModel):
    """UDP options that can be enabled for a connection

    Args:
        UDP_CORK (bool): Enables buffering of UDP message before sending.

    """

    # To add more parameters in the future.
    udp_cork: bool = pydantic.Field(default=False)


class SocketTCP(Socket):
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
    @pydantic.field_validator("tcp_profile", mode="after")
    @classmethod
    def _lookup_tcp_profile_from_id(cls, value):

        tcp_profile_no = value

        tcp = TCPOption.INSTANCES.get((tcp_profile_no))
        assert tcp, f'did not find a TCP profile matching the provided key "{value}"'
        return value

class SocketUDP(Socket):
    """
    Represent a UDP socket

    Args:
        udp_options [UDPOption] : Represent the UDP options that can be set.

    """

    protocol: typing.Literal["udp"] = pydantic.Field(default="udp")
    udp_options: UDPOption = pydantic.Field()
