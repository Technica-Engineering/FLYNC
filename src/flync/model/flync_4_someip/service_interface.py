"""Main module."""

import abc
import logging
import warnings
from pathlib import Path
from typing import (
    Annotated,
    Any,
    Callable,
    ClassVar,
    Dict,
    Iterable,
    List,
    Literal,
    Optional,
    Union,
)

from pydantic import AfterValidator, ConfigDict
from pydantic import Field as PydField
from pydantic import (
    IPvAnyAddress,
    ValidationError,
    conset,
    field_validator,
    model_validator,
)

import flync.core.utils.base_utils as utils
import flync.core.utils.common_validators as common_validators
from flync.core.annotations.external import External, OutputStrategy
from flync.core.base_models import FLYNCBaseModel
from flync.core.datatypes import AllTypes
from flync.core.utils.constants import Colors as color
from flync.model.flync_4_metadata.metadata import SOMEIPServiceMetadata


class Field(FLYNCBaseModel):
    """
    base datastructure to design a SOME/IP Field
    """

    model_config = ConfigDict(extra="forbid", frozen=True)
    name: str = PydField(description="name of the field")
    parameters: list["AllTypes"]  # type: ignore
    description: Optional[str] = PydField(default="")

    notifier_id: Annotated[int, PydField(gt=0, strict=True)] = PydField(
        description="identifies the field notifier", default=1
    )

    setter_id: Optional[Annotated[int, PydField(gt=0, strict=True)]] = (
        PydField(description="identifies the field setter", default=None)
    )
    getter_id: Optional[Annotated[int, PydField(gt=0, strict=True)]] = (
        PydField(description="identifies the field getter", default=None)
    )

    @property
    def id(self):
        return self.notifier_id


class Parameters(FLYNCBaseModel):
    name: str = PydField(description="identifies the parameter")
    type: Annotated[
        "AllTypes", PydField(description="datatype of the parameter")
    ]

    @field_validator("type", mode="before")
    def wrap_type(cls, v):
        if isinstance(v, str):
            return {"type": v}
        return v


class Event(FLYNCBaseModel):
    """
    Defines a SOME/IP event definition.

    This model is used to describe a SOME/IP event, including its identifier,
    reliability settings, optional E2E protection configuration, and the list
    of parameters that the event transports.

    Parameters:
        - name (str): Name of the event.
        - description (str, optional): Human-readable description of the event.
        - id (int): Unique identifier of the event (must be > 0).
        - reliable (bool): Indicates whether the event is transmitted reliably.
        - e2e (E2EConfig, optional): End-to-end protection configuration.
        - parameters (List[Parameters]): List of parameters.
    """

    INSTANCES_BY_NAME: ClassVar[Dict[str, "Event"]] = {}
    model_config = ConfigDict(extra="forbid", frozen=True)
    name: str = PydField(description="name of the event")
    description: Optional[str] = PydField(default="")
    id: Annotated[int, PydField(gt=0, strict=True)] = PydField(
        description="identifies the event"
    )
    reliable: bool = PydField(default=False)
    # e2e: Optional[E2EConfig]
    parameters: Annotated[
        List["Parameters"], PydField(description="name of the event")
    ]

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.INSTANCES_BY_NAME[self.name] = self


def events_unique_id(events: list[Event | Field]) -> list[Event | Field]:
    ensure_unique(
        events, key=lambda e: e.id, label="id", fmt=lambda x: f"0x{x:04X}"
    )
    return events


def events_unique_e2e_data_id(
    events: list[Event | Field],
) -> list[Event | Field]:
    only_events = [
        e
        for e in events
        if hasattr(e, "e2e") and getattr(e, "e2e") is not None
    ]
    ensure_unique(
        only_events,
        key=lambda e: int(e.e2e.data_id),
        label="e2e.data_id",
        fmt=lambda x: f"0x{x:08X}",
    )
    return events


def ensure_unique(
    items: Iterable[Any],
    key: Callable[[Any], Any],
    label: str = "key",
    fmt: Callable[[Any], str] | None = None,
) -> None:
    """
    Check, if key(item) is unique for all items.
    - label: Name of the field in error messages (e.g. 'data_id' or 'id').
    - fmt: optional formatter (e.g. hex format for numbers).
    Raises ValueError on duplicates.
    """
    from collections import defaultdict

    buckets = defaultdict(list)
    for it in items:
        k = key(it)
        buckets[k].append(it)

    dups = {k: v for k, v in buckets.items() if len(v) > 1}
    if dups:
        lines = []
        for k, vs in dups.items():
            k_str = fmt(k) if fmt else str(k)
            names = []
            for it in vs:
                nm = (
                    getattr(it, "name", None)
                    if hasattr(it, "name")
                    else (it.get("name") if isinstance(it, dict) else None)
                )
                names.append(nm or "<unnamed>")
            lines.append(
                f"{label}={k_str} appears {len(vs)} times: {', '.join(names)}"
            )
        raise ValueError("Duplicates found:\n  " + "\n  ".join(lines))


class Eventgroup(FLYNCBaseModel):
    """
    main datastructure to model a SOME/IP Eventgroup
    """

    model_config = ConfigDict(extra="forbid", frozen=True)
    name: str = PydField(description="name of the eventgroup")
    description: Optional[str] = PydField(default="")
    id: Annotated[int, PydField(gt=0, strict=True)] = PydField(
        description="identifies the eventgroup"
    )
    multicast_threshold: Optional[int] = PydField(
        default=0,
        gt=0,
        strict=True,
        description="identifies the multicast threshold",
    )
    events: Annotated[
        List[Event | Field],
        conset(item_type=Event | Field, min_length=1),
        AfterValidator(events_unique_id),
        AfterValidator(events_unique_e2e_data_id),
    ] = PydField(description="the events this eventgroup contains")

    @classmethod
    def __lookup_event_by_name(cls, value: Event | Field):
        """looks up a single event if just the name was provided"""
        if type(value) is not str:
            return value
        lookup_event: Optional[Event] = Event.INSTANCES_BY_NAME.get(value)
        if not lookup_event:
            logging.info(f"!!!!did not find event by name {value}")
        return lookup_event

    @field_validator("events", mode="before")
    @classmethod
    def _lookup_events_by_name(cls, value: List[Event | Field]):
        """_lookup_events_by_name Look up events by name .

        [extended_summary]

        :param value: [description]
        :type value: List[Event | Field | Str]
        """
        new_value = list(map(cls.__lookup_event_by_name, value))
        return new_value

    @property
    def fields(self) -> List[Field]:
        """fields Returns the list of fields that this eventgroup contains .

        [extended_summary]

        :return: [description]
        :rtype: List[Field]
        """
        return [e for e in self.events if isinstance(e, Field)]


class SOMEIPTP(FLYNCBaseModel):
    enabled: bool = PydField(default=False)
    max_segment_length: int = PydField(
        default=0, description="maximum segment length"
    )


class Method(FLYNCBaseModel):
    """
    datastructure to model SOME/IP methods
    """

    model_config = ConfigDict(extra="forbid", frozen=True)
    name: str = PydField(description="name of the method")
    description: Optional[str] = PydField(
        description="a short description on what this method does", default=""
    )
    type: Literal["request_response", "fire_and_forget"]
    id: Annotated[int, PydField(gt=0, strict=True)] = PydField(
        gt=0,
        strict=True,
        description="method identifier unique for the service interface",
    )
    reliable: bool = PydField(default=False)
    # e2e: Optional[E2EConfig] = PydField(
    #     description="E2E configuration for this event", default=None
    # )
    someip_tp: Optional[SOMEIPTP] = PydField(
        description="SOME/IP Transport Protocol configuration for this method",
        default=None,
    )

    input_parameters: list["AllTypes"] = PydField(default=[])

    @abc.abstractmethod
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)


class RequestResponseMethod(Method):
    """
    allows to model SOME/IP methods which will return a response
    """

    type: Literal["request_response"] = "request_response"
    output_parameters: list["AllTypes"] = PydField(
        description="Describe the datatype of the response", default=[]
    )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)


class FireAndForgetMethod(Method):
    """
    allows to model SOME/IP methods which will not return a response
    """

    type: Literal["fire_and_forget"] = "fire_and_forget"

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)


class ServiceInterface(FLYNCBaseModel):
    """Class to create a SOME/IP service interface definition

    Usage
    ^^^^^

    .. code-block:: python

        service = Service(name="test", service_id=0x123, major_version=1)
    """

    INSTANCES: ClassVar[Dict[Any, "ServiceInterface"]] = {}
    model_config = ConfigDict(extra="forbid", frozen=True)
    name: str = PydField(description="name of the service")
    description: Optional[str] = PydField(default="")
    id: Annotated[int, PydField(gt=0, strict=True)] = PydField(
        description="identifies the service"
    )

    major_version: Annotated[int, PydField(ge=0, strict=True)] = PydField(
        description="the major version of this service interface", default=0
    )
    minor_version: Annotated[int, PydField(ge=0, strict=True)] = PydField(
        description="the minor version of this service interface", default=0
    )
    fields: List[Field] = PydField(
        default=[], description="fields of the service"
    )
    events: List[Event] = PydField(
        default=[], description="events of the service"
    )
    eventgroups: List[Eventgroup] = PydField(
        default=[], description="eventgroups of the service"
    )
    methods: List[Union[FireAndForgetMethod, RequestResponseMethod]] = (
        PydField(default=[], description="methods of the service")
    )
    meta: SOMEIPServiceMetadata = PydField()

    def model_post_init(self, __context):
        self.INSTANCES[(self.id)] = self
        return super().model_post_init(__context)

    @model_validator(mode="after")
    def check_for_fields_without_eventgroup(self):
        all_fields_in_eg = []
        for eg in self.eventgroups:
            all_fields_in_eg.extend(eg.fields)
        for field in self.fields:
            if field not in all_fields_in_eg:
                warnings.warn(
                    f"Field '{field.name}' is not assigned to an eventgroup"
                )
        return self

    @classmethod
    def load_from_folder(
        cls, service_interface_path: Path
    ) -> "ServiceInterface":
        """Load ECU data from its folder."""
        data = utils.read_yaml(service_interface_path)
        service_interface = cls.model_validate(data)
        return service_interface


class SDTimings(FLYNCBaseModel):
    """
    SOME/IP-SD timings configuration
    """

    INSTANCES: ClassVar[Dict[Any, "SDTimings"]] = {}
    profile_id: str = PydField(
        description="A unique ID for the SOME/IP-SD timings profile"
    )

    initial_delay_min: float = PydField(
        ge=0,
        le=10,
        description="Initial delay in milliseconds: This parameter keeps \
            back service offers to pack more entries together.",
        default=10,
    )

    initial_delay_max: float = PydField(
        ge=0,
        le=10,
        description="Initial delay in milliseconds: This parameter keeps \
            back service offers to pack more entries together.",
        default=10,
    )

    repetitions_base_delay: float = PydField(
        ge=0,
        le=30,
        description="Repetitions Base delay in milliseconds: This \
            parameter helps in fast startup and to make startup more \
                robust.Loss of the first offer results in this delay.",
        default=30,
    )
    repetitions_max: float = PydField(
        ge=0,
        le=3,
        description="Number of repetitions while doubling delay",
        default=3,
    )

    request_response_delay_min: float = PydField(
        ge=0,
        le=10,
        description="Request response delay in milliseconds: This \
            parameter keeps back subscribes to pack more entries together.",
        default=10.0,
    )

    request_response_delay_max: float = PydField(
        ge=0,
        le=10,
        description="Request response delay in milliseconds: This \
            parameter keeps back subscribes to pack more entries together.",
        default=10,
    )

    offer_cyclic_delay: Optional[float] = PydField(
        ge=0,
        le=1000,
        description="Offer cyclic delay in milliseconds: This parameter \
            keeps system alive with cyclic offer.",
        default=1000,
    )

    offer_ttl: Optional[float] = PydField(
        ge=0,
        le=3000,
        description="Time to live in milliseconds: This parameter \
            determines how fast to age out state.",
        default=3,
    )

    find_ttl: Optional[float] = PydField(
        ge=0,
        le=1000,
        description="Offer cyclic delay in milliseconds: This parameter \
            keeps system alive with cyclic offer.",
        default=1000,
    )

    subscribe_ttl: Optional[float] = PydField(
        ge=0,
        le=3000,
        description="Time to live in milliseconds: This parameter \
            determines how fast to age out state.",
        default=3,
    )

    @classmethod
    def load_from_folder(cls, someip_sd_time_files):
        logger = logging.getLogger(cls.__name__).getChild("load_from_folder")
        logger.info("Loading SOME/IP SD timings profile")
        data = utils.read_yaml(someip_sd_time_files)
        timings = data.get("someip_sd_timings_profiles", [])
        timings = [cls.model_validate(t) for t in timings]
        return timings

    def model_post_init(self, __context):
        self.INSTANCES[(self.profile_id)] = self
        return super().model_post_init(__context)


# class SOMEIPTimings(FLYNCBaseModel):
#     """
#     SOME/IP timings configuration
#     """

#     INSTANCES: ClassVar[Dict[Any, "SOMEIPTimings"]] = {}
#     time_domain: int = PydField(
#         ge=0,
#         description="A unique ID for the SOMEIP/timings domain so that it \
#             can be imported in the services easily",
#     )
#     debounce_time: int = PydField(
#         ge=0,
#         description="Debounce time in milliseconds: This time is applicable \
#             for all SOME/IP Messages like events, field notifiers, Method \
#                 Request/Response, etc. ",
#         default=0,
#     )
#     max_occupancy_time: int = PydField(
#         ge=0,
#         description="Maximum occupancy time in milliseconds: This time is \
#             applicable for aggregation all SOME/IP Messages like events, \
#                 field notifiers, Method Request/Response, etc.",
#         default=0,
#     )
#     request_response_delay: Optional[int] = PydField(
#         ge=0,
#         le=10,
#         description="Request response delay in milliseconds: \
#             This parameter defines the minimum and maximum allowed \
#                 timing to answer a request.",
#         default=10,
#     )

#     @classmethod
#     def load_from_folder(cls, someip_time_files):
#         logger = logging.getLogger(cls.__name__).getChild("load_from_folder")
#         logger.info("Loading SOME/IP timings profile")
#         timings = []
#         with open(someip_time_files, "r", encoding="utf-8") as file:
#             someip_times = yaml.load(file, yaml.SafeLoader)
#             timings.extend(someip_times["someip_sd_timings_profiles"])
#         logger.info("Successfully loaded SOME/IP timings")
#         return timings

#     def model_post_init(self, __context):
#         self.INSTANCES[(self.time_domain)] = self
#         return super().model_post_init(__context)


class SDConfig(FLYNCBaseModel):
    """allows to configure the SOME/IP Service-Discovery.
    Represent from the Chapter SD, the Endpoint and SD Endpoint
    """

    ip_address: Annotated[
        IPvAnyAddress, AfterValidator(common_validators.validate_ip_multicast)
    ] = PydField(description="IP on which the service discovery operates")
    port: Annotated[int, PydField(gt=0, lt=65535)] = PydField(
        default=30490,
        description="port which the service discovery operates on",
    )
    sd_timings: List[SDTimings] = PydField()


class SOMEIPConfig(FLYNCBaseModel):
    """Basic document used to define the SOME/IP
    configuration of a target system"""

    version: Literal["1.0"] = PydField(
        default="1.0", description="the version of this config"
    )
    services: Annotated[List[ServiceInterface], External()] = PydField(
        description="list of services"
    )
    sd_config: Annotated[
        SDConfig,
        External(
            output_structure=OutputStrategy.SINGLE_FILE
            | OutputStrategy.OMMIT_ROOT
        ),
    ] = PydField(description="configuration of the service discovery")

    @classmethod
    def load_from_folder(cls, path_someip_config: Path) -> "SOMEIPConfig":
        logger = logging.getLogger(cls.__name__).getChild("load_from_folder")
        logger.info("Loading SOME/IP Config")
        someip_config = None
        # if path_someip_config:
        #     yaml_files = [
        #         p
        #         for p in path_someip_config.iterdir()
        #         if p.name.endswith((".yml", ".yaml"))
        #     ]

        interface_dir = Path(path_someip_config, "services")
        service_interfaces = []

        for service_interface_path in interface_dir.iterdir():

            try:
                service_interface = ServiceInterface.load_from_folder(
                    service_interface_path
                )
                service_interfaces.append(service_interface)
                logger.info(
                    f"Successfully loaded service \
                        interface {service_interface.name}"
                )

            except (ValueError, ValidationError) as e:
                logger.warning(
                    f"{color.ORANGE.value} Validation error in service \
                        interface: {service_interface_path.name}. Not \
                            added to  {e} {color.RESET.value}"
                )

        sd_timings_path = Path(path_someip_config, "sd_timings.flync.yaml")
        sd_timings = SDTimings.load_from_folder(sd_timings_path)
        sd_config = SDConfig(
            ip_address="224.224.224.255", sd_timings=sd_timings
        )
        someip_config = cls.model_validate(
            dict(
                services=service_interfaces,
                sd_config=sd_config,
            )
        )
        return someip_config
