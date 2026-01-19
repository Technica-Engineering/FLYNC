"""
this module contains the neccessary datastructures to model a
SOME/IP deployment.
"""

import abc
import typing
import pydantic
from .service_interface import ServiceInterface, SomeIPTimings
from .base import FlyncDocument

if typing.TYPE_CHECKING:
    from flync.flync_model import Ecu


# TODO: move this to a more generic flync-extension later
class _Layer4Endpoint(FlyncDocument):
    """Layer4Endpoint Class method for Layer4 endpoint .

    [extended_summary]

    :param pydantic: [description]
    :type pydantic: [type]
    """

    protocol: typing.Literal["UDP", "TCP"] = "UDP"
    port: typing.Annotated[
        int, pydantic.Field(gt=0, le=65535)] = pydantic.Field(
        description="the l4-port"
    )


class BaseUDPDeployment(_Layer4Endpoint):
    """base class for deploying a SOME/IP service onto a UDP-endpoint"""

    protocol: typing.Literal["UDP"] = "UDP"


class UDPDeployment(BaseUDPDeployment):
    """Allows deploying a SOME/IP service onto a UDP-endpoint
        (including multicast)"""

    multicast: typing.Optional["MulticastEndpoint"] = pydantic.Field(
        description="multicast configuration for this endpoint", default=None
    )


class TCPDeployment(_Layer4Endpoint):
    """base class for deploying a SOME/IP service onto a TCP-endpoint"""

    protocol: typing.Literal["TCP"] = "TCP"


# TODO: move this to a more generic flync-extension later
class MulticastEndpoint(BaseUDPDeployment):
    """MulticastEndpoint A class method to create a multicast endpoint .

    [extended_summary]

    :param Layer4Endpoint: [description]
    :type Layer4Endpoint: [type]
    """

    ip_address: pydantic.IPvAnyAddress = pydantic.Field(
        description="the ip_address")

    @pydantic.field_validator("ip_address", mode="after")
    @classmethod
    def _is_multicast(cls, value: pydantic.IPvAnyAddress):
        assert value.is_multicast, "provided IP-address is not multicast"
        return value


class SomeIpServiceDeployment(FlyncDocument):
    """SomeIpServiceDeployment Create a service deployment that will be used
        for provided service.

    [extended_summary]

    :param pydantic: [description]
    :type pydantic: [type]
    :raises NotImplementedError: [description]
    :return: [description]
    :rtype: [type]
    """

    service: typing.Annotated[
        int,
        pydantic.BeforeValidator(
            lambda v: int(v, 16) if isinstance(v, str) else v),
        pydantic.Field(gt=0, strict=True),
        pydantic.PlainSerializer(hex, return_type=int),
    ] = pydantic.Field(description="identifies the service")
    instance_id: typing.Annotated[int, pydantic.Field(gt=0, lt=0xFFFF)] = (
        pydantic.Field(description="The id of the service instance")
    )
    find_service_multicast: typing.Optional[
        MulticastEndpoint] = pydantic.Field(
        description="a multicast endpoint", default=None
    )
    someip_timings_profile: int = pydantic.Field(
        description="The SOME/IP timings profile ussed for the deployment."
    )

    @abc.abstractmethod
    def model_post_init(self, __context):
        return super().model_post_init(__context)

    # @pydantic.model_validator(mode="before")
    # @staticmethod
    # def either_udp_or_tcp_endpoint(val: typing.Dict[str, typing.Any]):
    #     assert val.get("udp_endpoint") or val.get("tcp_endpoint"),
    #     'must at least define one endpoint type'
    #     return val

    @pydantic.field_validator("service", mode="after")
    @classmethod
    def _lookup_service_from_id(cls, value):
        service_id = value

        service = ServiceInterface.INSTANCES.get((service_id))
        assert (
            service
        ), ('did not find a service definition matching the provided '
            f'key "{value}"')
        return service

    @pydantic.field_validator("someip_timings_profile", mode="after")
    @classmethod
    def _lookup_some_ip_timing_profile_from_id(cls, value):
        profile_id = value
        time_domain = SomeIPTimings.INSTANCES.get((profile_id))
        assert (
            time_domain
        ), ('did not find a Some/IP timings profile with the provided '
            f'key "{value}"')
        return value

    @pydantic.field_serializer("service")
    def _serialize_field_as_service(self, service: ServiceInterface):
        return service.service_id


class SomeIpServiceConsumerDeployment(SomeIpServiceDeployment):
    """Defines the consumer of a SOME/IP service instance
        (like subscribing & calling methods).

    Args:
        SomeIpServiceDeployment ([type]): [description]
    """

    type: typing.Literal["consumer"] = "consumer"
    deployment_type: typing.Literal["someip"] = "someip"

    def model_post_init(self, __context):
        return super().model_post_init(__context)

    def validate(self, ecu: "Ecu"):
        pass


class SomeIpServiceProviderDeployment(SomeIpServiceDeployment):
    """Defines the provider of a SOME/IP service instance
        (like offering & sending responses, events).

    Args:
        SomeIpServiceDeployment ([type]): [description]
    """

    type: typing.Literal["provider"] = "provider"

    deployment_type: typing.Literal["someip"] = "someip"

    def model_post_init(self, __context):
        return super().model_post_init(__context)

    def validate(self, ecu: "Ecu"):
        pass


__all__ = [
    "SomeIpServiceDeployment",
    "SomeIpServiceConsumerDeployment",
    "SomeIpServiceProviderDeployment",
    "UDPDeployment",
    "TCPDeployment",
    "MulticastEndpoint",
]
