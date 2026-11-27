"""Endpoint information returned by ECU SOME/IP service queries."""

from dataclasses import dataclass
from typing import Literal

from .deployment import SOMEIPServiceConsumer, SOMEIPServiceProvider
from .service_interface import SOMEIPServiceInterface


@dataclass(frozen=True)
class SOMEIPServiceConsumerInfo:
    """A SOME/IP consumer deployment and its associated network endpoint.

    ``service`` is the resolved SOME/IP service interface definition.
    It is ``None`` when the deployment's service reference could not be resolved.
    """

    service: SOMEIPServiceInterface | None
    deployment: SOMEIPServiceConsumer
    ecu_name: str
    controller_name: str
    interface_name: str
    protocol: Literal["tcp", "udp"]
    endpoint_type: Literal["multicast", "unicast"] | None
    vlan_id: int | None
    ip_address: str
    port: int


@dataclass(frozen=True)
class SOMEIPServiceProviderInfo:
    """A SOME/IP provider deployment and its associated network endpoint.

    ``service`` is the resolved SOME/IP service interface definition.
    It is ``None`` when the deployment's service reference could not be resolved.
    """

    service: SOMEIPServiceInterface | None
    deployment: SOMEIPServiceProvider
    ecu_name: str
    controller_name: str
    interface_name: str
    protocol: Literal["tcp", "udp"]
    endpoint_type: Literal["multicast", "unicast"] | None
    vlan_id: int | None
    ip_address: str
    port: int
