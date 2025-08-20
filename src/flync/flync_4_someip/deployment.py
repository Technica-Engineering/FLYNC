"""
this module contains the neccessary datastructures to model a SOME/IP deployment.
"""
import re
import abc
import typing
import pydantic
from .service_interface import ServiceInterface,SomeIPTimings
from .base import FlyncDocument
if typing.TYPE_CHECKING:
    from flync.flync_model import Ecu

SERVICE_OBJ_OR_TUPLE = ServiceInterface | typing.Annotated[str, pydantic.Field(pattern=r'__anchor__!!!service_0x\d+_\d+')]

# TODO: move this to a more generic flync-extension later
class _Layer4Endpoint(pydantic.BaseModel, abc.ABC):
    """Layer4Endpoint Class method for Layer4 endpoint .

    [extended_summary]

    :param pydantic: [description]
    :type pydantic: [type]
    """ 
    model_config = {
        "extra": "forbid" 
    }
    protocol: typing.Literal['UDP', 'TCP'] = 'UDP'
    port: typing.Annotated[int, pydantic.Field(gt=0, le=65535)] = \
        pydantic.Field(description='the l4-port')

class BaseUDPDeployment(_Layer4Endpoint):
    """base class for deploying a SOME/IP service onto a UDP-endpoint"""
    protocol: typing.Literal['UDP'] = 'UDP'

class UDPDeployment(BaseUDPDeployment):
    """Allows deploying a SOME/IP service onto a UDP-endpoint (including multicast)"""
    multicast: typing.Optional['MulticastEndpoint'] = \
        pydantic.Field(
            description='multicast configuration for this endpoint',
            default=None
        )

class TCPDeployment(_Layer4Endpoint):
    """base class for deploying a SOME/IP service onto a TCP-endpoint"""
    protocol: typing.Literal['TCP'] = 'TCP'

# TODO: move this to a more generic flync-extension later
class MulticastEndpoint(BaseUDPDeployment):
    """MulticastEndpoint A class method to create a multicast endpoint .

    [extended_summary]

    :param Layer4Endpoint: [description]
    :type Layer4Endpoint: [type]
    """
    model_config = {
        "extra": "forbid" 
    }
    ip_address: pydantic.IPvAnyAddress = \
        pydantic.Field(description='the ip_address')

    @pydantic.field_validator('ip_address', mode='after')
    @classmethod
    def _is_multicast(cls, value: pydantic.IPvAnyAddress):
        assert value.is_multicast, 'provided IP-address is not multicast'
        return value

class SomeIpServiceDeployment(FlyncDocument, metaclass=abc.ABCMeta):
    """SomeIpServiceDeployment Create a service deployment that will be used for provided service.

    [extended_summary]

    :param pydantic: [description]
    :type pydantic: [type]
    :raises NotImplementedError: [description]
    :return: [description]
    :rtype: [type]
    """
    type: str
    service: SERVICE_OBJ_OR_TUPLE =\
        pydantic.Field(
            description='The service to deploy'
        )
    instance_id: typing.Annotated[int, pydantic.Field(gt=0, lt=0xffff)] =\
        pydantic.Field(
            description='The id of the service instance'
        )
    ip_address: pydantic.IPvAnyAddress = \
        pydantic.Field('the ip_address')
    multicast_endpoint: typing.Optional[MulticastEndpoint] = \
        pydantic.Field(description='a multicast endpoint', default=None)
    udp_endpoint: typing.Optional[UDPDeployment] = \
        pydantic.Field(description='the UDP endpoint information', default=None)
    tcp_endpoint: typing.Optional[TCPDeployment] = \
        pydantic.Field(description='the TCP endpoint information', default=None)
    someip_timings: SomeIPTimings = pydantic.Field(description="SOME/IP configuration for consumer service deployment")
    
    @abc.abstractmethod
    def model_post_init(self, __context):
        return super().model_post_init(__context)

    @pydantic.model_validator(mode="before")
    @staticmethod
    def either_udp_or_tcp_endpoint(val: typing.Dict[str, typing.Any]):
        assert val.get("udp_endpoint") or val.get("tcp_endpoint"), 'must at least define one endpoint type'
        return val

    @pydantic.field_validator('service', mode='after')
    @classmethod
    def _lookup_service_from_name_or_tuple(cls, value: SERVICE_OBJ_OR_TUPLE):
        if isinstance(value, ServiceInterface):
            return value
        # we have to lookup the service by tuple
        match = re.search(r'__anchor__!!!service_(0x[0-9a-fA-F]+|\d+)_(\d+)', value)
        assert match, f'invalid anchor {value} provided'
        service_id_str, major_version_str = match.groups()
        service_id = int(service_id_str, 16)
        major_version = int(major_version_str)
        service = ServiceInterface.INSTANCES.get((service_id, major_version))
        assert service, f'did not find a service definition matching the provided key "{value}"'
        return service
    
    @pydantic.field_serializer('service')
    def _serialize_field_as_service(self, service: ServiceInterface):
        return service.name
    
    def __str__(self) -> str:
        _str = f'\n{self.type.capitalize()}: {self.service.name}[0x{self.service.service_id:02x}:{self.service.major_version}]'
        if self.udp_endpoint:
            _str+= f'\n\t@udp://{self.ip_address}:{self.udp_endpoint.port}'
        if self.udp_endpoint.multicast:
            _str+= f'\n\t@multicast://{self.udp_endpoint.multicast.ip_address}:{self.udp_endpoint.multicast.port}'
        if self.tcp_endpoint:
            _str+= f'\n\t@tcp://{self.ip_address}:{self.tcp_endpoint.port}'
        return _str

class SomeIpServiceConsumerDeployment(SomeIpServiceDeployment):
    """Defines the consumer of a SOME/IP service instance (like subscribing & calling methods).

    Args:
        SomeIpServiceDeployment ([type]): [description]
    """
    
    model_config = {
        "extra": "forbid" 
    }
    type: typing.Literal['consumer'] = 'consumer'
    someip_timings: SomeIPTimings = pydantic.Field(description="SOME/IP configuration for consumer service deployment")

    def model_post_init(self, __context):
        return super().model_post_init(__context)

    def validate(self, ecu: 'Ecu'):
        pass

class SomeIpServiceProviderDeployment(SomeIpServiceDeployment):
    """Defines the provider of a SOME/IP service instance (like offering & sending responses, events).

    Args:
        SomeIpServiceDeployment ([type]): [description]
    """
    model_config = {
        "extra": "forbid" 
    }
    type: typing.Literal['provider'] = 'provider'
    someip_timings: SomeIPTimings = pydantic.Field(description="SOME/IP configuration for provider service deployment")

    def model_post_init(self, __context):
        return super().model_post_init(__context)

    def validate(self, ecu: 'Ecu'):
        pass

__all__ = [
    'SomeIpServiceDeployment',
    'SomeIpServiceConsumerDeployment',
    'SomeIpServiceProviderDeployment',
    'UDPDeployment',
    'TCPDeployment',
    'MulticastEndpoint'
]