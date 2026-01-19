"""Main module."""

import abc
import ipaddress
import logging
import typing
import warnings
from pathlib import Path

import pydantic
import yaml
from pydantic import ValidationError

from flync.datatypes import AllTypes
from utils.constants import Colors as color
from flync.flync_4_metadata.metadata import SomeIpServiceMetadata
import utils.base_utils as utils

from .base import FlyncDocument


class Field(FlyncDocument):
    """
    base datastructure to design a SOME/IP Field
    """

    model_config = pydantic.ConfigDict(extra="forbid", frozen=True)
    name: str = pydantic.Field(description="name of the field")
    parameters: list[AllTypes]  # type: ignore
    description: typing.Optional[str] = pydantic.Field(default="")

    field_notifier_id: typing.Annotated[
        int, pydantic.Field(gt=0, strict=True)] = (
        pydantic.Field(description="identifies the field notifier", default=1)
    )
    field_setter_id: typing.Optional[
        typing.Annotated[int, pydantic.Field(gt=0, strict=True)]
    ] = pydantic.Field(description="identifies the field setter", default=None)
    field_getter_id: typing.Optional[
        typing.Annotated[int, pydantic.Field(gt=0, strict=True)]
    ] = pydantic.Field(description="identifies the field getter", default=None)

    @property
    def event_id(self):
        return self.field_notifier_id


class Event(FlyncDocument):
    """Class to create a SOME/IP event definition

    Usage
    ^^^^^

    .. code-block:: python

        service = Event(name="test-event",
                        event_id=0x123,
                        parameters=flync.flync_4_someip.UInt8())
    """

    INSTANCES_BY_NAME: typing.ClassVar[typing.Dict[str, "Event"]] = {}
    model_config = pydantic.ConfigDict(extra="forbid", frozen=True)
    name: str = pydantic.Field(description="name of the event")
    description: typing.Optional[str] = pydantic.Field(default="")
    event_id: typing.Annotated[
        int, pydantic.Field(gt=0, strict=True)] = pydantic.Field(
        description="identifies the event"
    )
    parameters: list[AllTypes] = pydantic.Field()  # type: ignore

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.INSTANCES_BY_NAME[self.name] = self


def events_unique(events: typing.List[typing.Union[Event, Field]]):
    """
    makes sure that there are no duplicate event-/field-notifier-ids
    """
    unique_events: typing.Dict[
        typing.Tuple[int], typing.List[typing.Union[Event, Field]]
    ] = {}
    [unique_events.setdefault((getattr(e, "event_id")), []).append(e) for e in
     events]  # type: ignore
    duplicates = [(k, len(v)) for k, v in unique_events.items() if len(v) > 1]
    assert (
        len(duplicates) == 0
    ), f'detected duplicates: {", ".join([f"ID: 0x{d[0]: 02X} appeared {d[1]} times" for d in duplicates])}'
    return events


class Eventgroup(FlyncDocument):
    """
    main datastructure to model a SOME/IP Eventgroup
    """

    model_config = pydantic.ConfigDict(extra="forbid", frozen=True)
    name: str = pydantic.Field(description="name of the eventgroup")
    description: typing.Optional[str] = pydantic.Field(default="")
    eventgroup_id: typing.Annotated[int, pydantic.Field(gt=0, strict=True)] = (
        pydantic.Field(description="identifies the eventgroup")
    )

    events: typing.Annotated[
        typing.List[Event | Field | str],
        pydantic.conset(item_type=Event | Field, min_length=1),
        pydantic.AfterValidator(events_unique),
    ] = pydantic.Field(description="the events this eventgroup contains")

    @classmethod
    def __lookup_event_by_name(cls, value: Event | Field | str):
        """looks up a single event if just the name was provided"""
        if type(value) is not str:
            return value
        lookup_event: typing.Optional[Event] = Event.INSTANCES_BY_NAME.get(
            value)
        if not lookup_event:
            logging.info(f"!!!!did not find event by name {value}")
        return lookup_event

    @pydantic.field_validator("events", mode="before")
    @classmethod
    def _lookup_events_by_name(cls, value: typing.List[Event | Field | str]):
        """_lookup_events_by_name Look up events by name .

        [extended_summary]

        :param value: [description]
        :type value: typing.List[Event | Field | Str]
        """
        new_value = list(map(cls.__lookup_event_by_name, value))
        return new_value

    @property
    def fields(self) -> typing.List[Field]:
        """fields Returns the list of fields that this eventgroup contains .

        [extended_summary]

        :return: [description]
        :rtype: typing.List[Field]
        """
        return [e for e in self.events if isinstance(e, Field)]


class Method(FlyncDocument):
    """
    datastructure to model SOME/IP methods
    """

    model_config = pydantic.ConfigDict(extra="forbid", frozen=True)
    name: str = pydantic.Field(description="name of the method")
    description: typing.Optional[str] = pydantic.Field(
        description="a short description on what this method does", default=""
    )
    type: str
    method_id: typing.Annotated[
        int,
        pydantic.BeforeValidator(
            lambda v: int(v, 16) if isinstance(v, str) else v),
        pydantic.PlainSerializer(hex, return_type=str),
    ] = pydantic.Field(
        gt=0,
        strict=True,
        description="method identifier unique for the service interface",
    )
    input_parameters: list[AllTypes] = pydantic.Field(default=[])

    @abc.abstractmethod
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)


class RequestResponseMethod(Method):
    """
    allows to model SOME/IP methods which will return a response
    """

    type: typing.Literal["request_response"] = "request_response"
    output_parameters: list[AllTypes] = pydantic.Field(
        description="Describe the datatype of the response", default=[]
    )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)


class FireAndForgetMethod(Method):
    """
    allows to model SOME/IP methods which will not return a response
    """

    type: typing.Literal["fire_and_forget"] = "fire_and_forget"

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)


class ServiceInterface(FlyncDocument):
    """Class to create a SOME/IP service interface definition

    Usage
    ^^^^^

    .. code-block:: python

        service = Service(name="test", service_id=0x123, major_version=1)
    """

    INSTANCES: typing.ClassVar[
        typing.Dict[typing.Any, "ServiceInterface"]] = {}
    model_config = pydantic.ConfigDict(extra="forbid", frozen=True)
    name: str = pydantic.Field(description="name of the service")
    description: typing.Optional[str] = pydantic.Field(default="")
    service_id: typing.Annotated[
        int,
        pydantic.BeforeValidator(
            lambda v: int(v, 16) if isinstance(v, str) else v),
        pydantic.Field(gt=0, strict=True),
        pydantic.PlainSerializer(hex, return_type=str),
    ] = pydantic.Field(description="identifies the service")
    major_version: typing.Annotated[int, pydantic.Field(ge=0, strict=True)] = (
        pydantic.Field(
            description="the major version of this service interface",
            default=0
        )
    )
    fields: typing.List[Field] = pydantic.Field(
        default=[], description="fields of the service"
    )
    events: typing.List[Event] = pydantic.Field(
        default=[], description="events of the service"
    )
    eventgroups: typing.List[Eventgroup] = pydantic.Field(
        default=[], description="eventgroups of the service"
    )
    methods: typing.List[
        typing.Union[FireAndForgetMethod, RequestResponseMethod]] = (
        pydantic.Field(default=[], description="methods of the service")
    )
    meta: SomeIpServiceMetadata = pydantic.Field()

    def model_post_init(self, __context):
        self.INSTANCES[(self.service_id)] = self
        return super().model_post_init(__context)

    @pydantic.model_validator(mode="after")
    def check_for_fields_without_eventgroup(self):
        all_fields_in_eg = []
        for eg in self.eventgroups:
            all_fields_in_eg.extend(eg.fields)
        for field in self.fields:
            if field not in all_fields_in_eg:
                warnings.warn(
                    f"Field '{field.name}' is not assigned to an eventgroup")
        return self

    @classmethod
    def load_from_folder(cls,
                         service_interface_path: Path) -> "ServiceInterface":
        """Load ECU data from its folder."""
        # logger = logging.getLogger(cls.__name__).getChild("load_from_folder")
        # if service_interface_path.exists():
        #     with open(service_interface_path, "r", encoding="utf-8") as file:
        data = utils.read_yaml(service_interface_path)
        service_interface = cls.model_validate(data)
        return service_interface


def is_multicast(v):
    """returns True if a provided ip address is multicast"""
    if not ipaddress.ip_address(v).is_multicast:
        raise ValueError("provided ip is not a multicast address")
    return v


class SDTimings(FlyncDocument):
    """
    SOME/IP-SD timings configuration
    """

    initial_delay: int = pydantic.Field(
        ge=0,
        le=10,
        description="Initial delay in milliseconds: "
                    "This parameter keeps back service offers to "
                    "pack more entries together.",
        default=10,
    )
    repetitions_base_delay: int = pydantic.Field(
        ge=0,
        le=30,
        description="Repetitions Base delay in milliseconds: "
                    "This parameter helps in fast startup and to make startup "
                    "more robust. "
                    "Loss of the first offer results in this delay.",
        default=30,
    )
    repetitions_max: int = pydantic.Field(
        ge=0, le=3, description="Number of repetitions while doubling delay",
        default=3
    )
    offer_cyclic_delay: int = pydantic.Field(
        ge=0,
        le=1000,
        description="Offer cyclic delay in milliseconds: "
                    "This parameter keeps system alive with cyclic offer.",
        default=1000,
    )
    ttl: int = pydantic.Field(
        ge=0,
        le=3000,
        description="Time to live in milliseconds: "
                    "This parameter determines how fast to age out state.",
        default=3000,
    )
    request_response_delay: int = pydantic.Field(
        ge=0,
        le=10,
        description="Request response delay in milliseconds: "
                    "This parameter keeps back subscribes to pack "
                    "more entries together.",
        default=10,
    )


class SomeIPTimings(FlyncDocument):
    """
    SOME/IP timings configuration
    """

    INSTANCES: typing.ClassVar[typing.Dict[typing.Any, "SomeIPTimings"]] = {}
    time_domain: int = pydantic.Field(
        ge=0,
        description="A unique ID for the SOMEIP/timings domain so that "
                    "it can be imported in the services easily",
    )
    debounce_time: int = pydantic.Field(
        ge=0,
        description="Debounce time in milliseconds: "
                    "This time is applicable for all SOME/IP Messages like "
                    "events, field notifiers, Method Request/Response, etc. ",
        default=0,
    )
    max_occupancy_time: int = pydantic.Field(
        ge=0,
        description="Maximum occupancy time in milliseconds: "
                    "This time is applicable for aggregation all "
                    "SOME/IP Messages like events, field notifiers, "
                    "Method Request/Response, etc.",
        default=0,
    )
    request_response_delay: typing.Optional[int] = pydantic.Field(
        ge=0,
        le=10,
        description="Request response delay in milliseconds: "
                    "This parameter defines the minimum and "
                    "maximum allowed timing to answer a request.",
        default=10,
    )
    sd_timings: SDTimings = pydantic.Field(
        description="SOME/IP-SD timings configuration"
    )

    @classmethod
    def load_from_folder(cls, someip_time_files):
        logger = logging.getLogger(cls.__name__).getChild("load_from_folder")
        logger.info("Loading SOME/IP timings profile")
        timings = []
        with open(someip_time_files, "r", encoding="utf-8") as file:
            someip_times = yaml.load(file, yaml.SafeLoader)
            timings.extend(someip_times["someip_timings_profiles"])
        logger.info("Successfully loaded SOME/IP timings")
        return timings

    def model_post_init(self, __context):
        self.INSTANCES[(self.time_domain)] = self
        return super().model_post_init(__context)


class SDConfig(FlyncDocument):
    """allows to configure the SOME/IP Service-Discovery."""

    ip_address: typing.Annotated[
        pydantic.IPvAnyAddress, pydantic.BeforeValidator(is_multicast)
    ] = pydantic.Field(
        description="IP on which the service discovery operates")
    port: typing.Annotated[
        int, pydantic.Field(gt=0, lt=65535)] = pydantic.Field(
        default=30490,
        description="port which the service discovery operates on"
    )


class SomeIPConfig(FlyncDocument):
    """Basic document used to define the SOME/IP configuration of a
        target system"""

    version: typing.Literal["1.0"] = pydantic.Field(
        default="1.0", description="the version of this config"
    )
    services: typing.List[ServiceInterface] = pydantic.Field(
        description="list of services"
    )
    sd_config: SDConfig = pydantic.Field(
        description="configuration of the service discovery"
    )
    someip_timings_profiles: typing.List[SomeIPTimings] = pydantic.Field(
        default=[],
        description="List of SOME/IP timings that can be imported for "
                    "deployment in ecu",
    )

    @classmethod
    def load_from_folder(cls, path_someip_config) -> "SomeIPConfig":
        logger = logging.getLogger(cls.__name__).getChild("load_from_folder")
        logger.info("Loading SOME/IP Config")
        someip_config = None
        someip_timings_profiles = []
        if path_someip_config:
            yaml_files = list(path_someip_config.glob("*.yaml")) + list(
                path_someip_config.glob("*.yml")
            )
            if yaml_files:
                for f in yaml_files:
                    someip_timings_profiles.extend(
                        SomeIPTimings.load_from_folder(f))

        interface_dir = path_someip_config / "services"
        service_interfaces = []

        for service_interface_path in interface_dir.iterdir():

            try:
                service_interface = ServiceInterface.load_from_folder(
                    service_interface_path
                )
                service_interfaces.append(service_interface)
                logger.info(
                    f"Successfully loaded service interface "
                    f"{service_interface.name}"
                )

            except (ValueError, ValidationError) as e:
                logger.warning(
                    f"{color.ORANGE.value} "
                    f"Validation error in service interface: "
                    f"{service_interface_path.name}. "
                    f"Not added to  {e} {color.RESET.value}"
                )
        someipdiscovery = SDConfig(ip_address="224.224.224.255")
        someip_config = cls.model_validate(
            dict(
                someip_timings_profiles=someip_timings_profiles,
                services=service_interfaces,
                sd_config=someipdiscovery,
            )
        )
        return someip_config
