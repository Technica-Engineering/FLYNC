"""
this module contains the neccessary datastructures
to model a SOME/IP deployment.
"""

import abc
from typing import Annotated, Optional, Literal
from pydantic import Field, IPvAnyAddress, field_validator, field_serializer
from flync.core.utils.base_utils import is_ip_multicast
from flync.core.base_models import FlyncBaseModel
from flync.model.flync_4_someip.service_interface import (
    ServiceInterface,
    SDTimings,
)


class Layer4Endpoint(FlyncBaseModel):
    """Layer4Endpoint Class method for Layer4 endpoint .

    [extended_summary]

    :param pydantic: [description
    :type pydantic: [type]
    """

    protocol: Literal["UDP", "TCP"] = "UDP"
    port: Annotated[int, Field(gt=0, le=65535)] = Field(
        description="the l4-port"
    )


class BaseUDPDeployment(Layer4Endpoint):
    """base class for deploying a SOME/IP service onto a UDP-endpoint"""

    protocol: Literal["UDP"] = "UDP"


class MulticastEndpoint(BaseUDPDeployment):
    """MulticastEndpoint A class method to create a multicast endpoint .

    [extended_summary]

    :param Layer4Endpoint: [description]
    :type Layer4Endpoint: [type]
    """

    ip_address: Annotated[IPvAnyAddress, is_ip_multicast] = Field(
        description="the ip_address"
    )


class UDPDeployment(BaseUDPDeployment):
    """Allows deploying a SOME/IP service onto
    a UDP-endpoint (including multicast)"""

    multicast: Optional["MulticastEndpoint"] = Field(
        description="multicast configuration for this endpoint", default=None
    )


class TCPDeployment(Layer4Endpoint):
    """base class for deploying a SOME/IP service onto a TCP-endpoint"""

    protocol: Literal["TCP"] = "TCP"


class SomeIpServiceDeployment(FlyncBaseModel):
    """SomeIpServiceDeployment Create a service deployment
    that will be used for provided service.

    [extended_summary]

    :param pydantic: [description]
    :type pydantic: [type]
    :raises NotImplementedError: [description]
    :return: [description]
    :rtype: [type]
    """

    deployment_type: Literal["someip"] = Field(default="someip")
    type: Literal["provider"] | Literal["consumer"] = Field()
    service: Annotated[int, Field(gt=0, strict=True)] = Field(
        description="identifies the service"
    )
    major_version: Annotated[int, Field(ge=0, strict=True)] = Field(
        description="the major version of this service interface", default=0
    )
    instance_id: Annotated[int, Field(gt=0, lt=0xFFFF)] = Field(
        description="The id of the service instance"
    )
    find_service_multicast: Optional[MulticastEndpoint] = Field(
        description="a multicast endpoint", default=None
    )
    someip_sd_timings_profile: str = Field(
        description="The SOME/IP timings profile ussed for the deployment."
    )

    @abc.abstractmethod
    def model_post_init(self, __context):
        return super().model_post_init(__context)

    @field_validator("service", mode="after")
    @classmethod
    def _lookup_service_from_id(cls, value):

        id = value

        service = ServiceInterface.INSTANCES.get((id))
        assert (
            service
        ), f'did not find a service definition matching \
            the provided key "{value}"'
        return service

    @field_validator("someip_sd_timings_profile", mode="after")
    @classmethod
    def _lookup_some_ip_sd_timing_profile_from_id(cls, value):

        profile_id = value
        profile_found = SDTimings.INSTANCES.get((profile_id))
        assert (
            profile_found
        ), f'did not find a Some/IP SD timings profile \
            with the provided key "{value}"'
        return value

    @field_serializer("service")
    def _serialize_field_as_service(self, service: "ServiceInterface"):
        return service.id


class SomeIpServiceConsumerDeployment(SomeIpServiceDeployment):
    """Defines the consumer of a SOME/IP service instance
    (like subscribing & calling methods).

    Args:
        SomeIpServiceDeployment ([type]): [description]
    """

    type: Literal["consumer"] = "consumer"
    deployment_type: Literal["someip"] = "someip"
    # consumed_eventgroups: List[str] = Field()

    # TODO validate consumed_eventgroups are actual valid eg

    def model_post_init(self, __context):
        return super().model_post_init(__context)


class SomeIpServiceProviderDeployment(SomeIpServiceDeployment):
    """Defines the provider of a SOME/IP service instance
    (like offering & sending responses, events).

    Args:
        SomeIpServiceDeployment ([type]): [description]
    """

    type: Literal["provider"] = "provider"
    deployment_type: Literal["someip"] = "someip"

    def model_post_init(self, __context):
        return super().model_post_init(__context)
