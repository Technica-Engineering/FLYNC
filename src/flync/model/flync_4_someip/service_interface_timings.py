"""Timing profile models for SOME/IP service elements."""

from typing import Annotated, List, Literal, Union

from pydantic import Field

from flync.core.base_models import FLYNCBaseModel


class SOMEIPFieldTimings(FLYNCBaseModel):
    """
    Timings for field.

    Parameters
    ----------

    profile_id : str
        Name of the timing profile.

    type : Literal["field"]
        Type of this timing.

    getter_req_debounce : int
        Minimum time in milliseconds between 2 request messages for same getter method/service.
        Defaults to 0.

    getter_req_max_retention : int
        Maximum time in milliseconds indicating how long a getter request may be withheld.
        Defaults to 0.

    getter_res_max_retention: int
        Maximum time in milliseconds indicating how long a getter response may be withheld.
        Defaults to 0.

    setter_req_debounce: int
        Minimum time in milliseconds between 2 request messages for same setter method/service.
        Defaults to 0.

    setter_req_max_retention: int
        Maximum time in milliseconds indicating how long a setter request may be withheld.
        Defaults to 0.

    setter_res_max_retention: int
        Maximum time in milliseconds indicating how long a setter response may be withheld.
        Defaults to 0.

    notifier_debounce: int
        Minimum time in milliseconds between 2 notification messages for same service.
        Defaults to 0.

    notifier_max_retention: int
        Maximum time in milliseconds indicating how long a notification may be withheld.
        Defaults to 0.
    """

    profile_id: str = Field(description="Timing profile for fields.")
    type: Literal["field"] = Field(default="field")
    getter_req_debounce: int = Field(
        description="Minimum time in milliseconds between 2 request messages for same getter method/service.",
        default=0,
    )
    getter_req_max_retention: int = Field(
        description="Maximum time in milliseconds indicating how long a getter request may be withheld.",
        default=0,
    )
    getter_res_max_retention: int = Field(
        description="Maximum time in milliseconds indicating how long a getter response may be withheld.",
        default=0,
    )

    setter_req_debounce: int = Field(
        description="Minimum time in milliseconds between 2 request messages for same setter method/service.",
        default=0,
    )
    setter_req_max_retention: int = Field(
        description="Maximum time in milliseconds indicating how long a setter request may be withheld.",
        default=0,
    )
    setter_res_max_retention: int = Field(
        description="Maximum time in milliseconds indicating how long a setter response may be withheld.",
        default=0,
    )

    notifier_debounce: int = Field(
        description="Minimum time in milliseconds between 2 notification messages for same service.",
        default=0,
    )
    notifier_max_retention: int = Field(
        description="Maximum time in milliseconds indicating how long a notification may be withheld.",
        default=0,
    )


class SOMEIPEventTimings(FLYNCBaseModel):
    """
    Timings for event.

    Parameters
    ----------

    profile_id : str
        Name of the timing profile.

    type : Literal["event"]
        Type of this timing.

    debounce: int
        Minimum time in milliseconds between 2 event messages for same service.
        Defaults to 0.

    max_retention: int
        Maximum time in milliseconds indicating how long an event may be withheld.
        Defaults to 0.
    """

    profile_id: str = Field(description="Timing profile for events.")
    type: Literal["event"] = Field(default="event")
    debounce: int = Field(
        description="Minimum time in milliseconds between 2 event messages for same service.",
        default=0,
    )
    max_retention: int = Field(
        description="Maximum time in milliseconds indicating how long an event may be withheld.",
        default=0,
    )


class SOMEIPMethodTimings(FLYNCBaseModel):
    """
    Timings for method invocation.

    Parameters
    ----------

    profile_id : str
        Name of the timing profile.

    type : Literal["method"]
        Type of this timing.

    req_debounce : int
        Minimum time in milliseconds between 2 request messages for same method/service.
        Defaults to 0.

    req_max_retention : int
        Maximum time in milliseconds indicating how long a request may be withheld.
        Defaults to 0.

    res_max_retention: int
        Maximum time in milliseconds indicating how long a response may be withheld.
        Defaults to 0.
    """

    profile_id: str = Field(description="Timing profile for methods.")
    type: Literal["method"] = Field(default="method")
    req_debounce: int = Field(
        description="Minimum time in milliseconds between 2 request messages for same method/service.",
        default=0,
    )
    req_max_retention: int = Field(
        description="Maximum time in milliseconds indicating how long a request may be withheld.",
        default=0,
    )
    res_max_retention: int = Field(
        description="Maximum time in milliseconds indicating how long a response may be withheld.",
        default=0,
    )


SOMEIPEvenTimingsProfilesUnion = Annotated[Union[SOMEIPEventTimings | SOMEIPFieldTimings | SOMEIPMethodTimings], Field(discriminator="type")]


class SOMEIPTimingProfile(FLYNCBaseModel):
    """
    Timings for field.

    Parameters
    ----------

    profiles : List[ :class:`~SOMEIPEventTimings` | :class:`~SOMEIPFieldTimings` | :class:`~SOMEIPMethodTimings` ]
        List of timing profiles for SOME/IP.

    defaults : List[ :class:`~SOMEIPEventTimings` | :class:`~SOMEIPFieldTimings` | :class:`~SOMEIPMethodTimings` ]
        List of default timing profiles for SOME/IP.
    """

    profiles: Annotated[
        List[SOMEIPEvenTimingsProfilesUnion],
        Field(description="List of timing profiles for SOME/IP"),
    ] = Field(default_factory=list)

    defaults: Annotated[
        List[SOMEIPEvenTimingsProfilesUnion],
        Field(description="List of default timing profiles for SOME/IP"),
    ] = Field(default_factory=list)
