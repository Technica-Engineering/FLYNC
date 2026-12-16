"""FlexRay cluster and frame model.

A FlexRay network is described by one :class:`FlexRayCluster` (the cluster) and the
:class:`FlexRayFrame` objects it schedules. A frame is located by the slot it occupies
in the communication cycle and by the cycle(s) in which that slot repeats. The minimal
configuration is the segment structure of the cluster and the slot schedule of each frame.
A node attaches through :class:`~flync.model.flync_4_ecu.flexray_port.FlexRayPort` objects of its ECU,
which the system topology (``topology/flexray_topology.flync.yaml``) puts on the cluster, and a
:class:`~flync.model.flync_4_ecu.flexray_interface.FlexRayInterface` of a controller running on those ports.
The protocol durations live in the optional :class:`FlexRayClusterTiming` container; they are
checked when supplied, and a warning names every part that is missing.

Parameter names and ranges follow the FlexRay Protocol Specification 3.0.1, Appendix B
(``g...`` global cluster parameters).
"""

import math
from collections import defaultdict
from enum import StrEnum
from typing import Annotated, List, Literal, Optional, Self

from pydantic import Field, model_validator

from flync.core.base_models import FLYNCBaseModel
from flync.core.utils.exceptions import Category, err_major, err_minor, warn
from flync.core.validators.generic import validate_list_items_unique
from flync.model.flync_4_signal.frame import Frame

#: Largest FlexRay frame payload, in bytes (``cPayloadLengthMax`` = 127 two-byte words).
FLEXRAY_MAX_FRAME_LENGTH = 254

#: Largest slot identifier defined by the FlexRay protocol (``cSlotIDMax``).
FLEXRAY_MAX_SLOT_ID = 2047

#: Largest static slot count defined by the FlexRay protocol (``cStaticSlotIDMax``).
FLEXRAY_MAX_STATIC_SLOTS = 1023

#: Largest number of minislots in the dynamic segment (``gNumberOfMinislots``).
FLEXRAY_MAX_MINISLOTS = 7988

#: Largest communication cycle counter defined by the FlexRay protocol (``cCycleCountMax``).
FLEXRAY_MAX_CYCLE_COUNT = 63

#: Longest communication cycle, in seconds (``cdCycleMax`` = 16000 µs).
FLEXRAY_MAX_CYCLE = 0.016

#: Communication cycle assumed when the cluster timing does not set one, in seconds (5 ms).
FLEXRAY_DEFAULT_CYCLE = 0.005

#: Macrotick duration assumed when the cluster timing does not set one, in seconds (1 µs).
FLEXRAY_DEFAULT_MACROTICK = 1e-6

#: Relative tolerance used when checking that the cycle is a whole number of macroticks.
_MACROTICK_TOLERANCE = 1e-6


class FlexRayChannelName(StrEnum):
    """Physical FlexRay channel name."""

    A = "A"
    B = "B"


class FlexRayFrameChannel(StrEnum):
    """Channel a frame timing is transmitted on.

    ``A`` and ``B`` select one physical channel; ``AB`` transmits the frame on both
    (redundant) channels in the same slot.
    """

    A = "A"
    B = "B"
    AB = "AB"


class FlexRayKeySlotUsage(StrEnum):
    """
    Role a node plays in the FlexRay startup and clock synchronization protocol.

    Mirrors FIBEX ``KEY-SLOT-USAGE``: a node sends a sync frame, a startup and sync frame, or neither.
    A startup frame is always a sync frame (``pKeySlotUsedForStartup`` implies ``pKeySlotUsedForSync``).
    """

    NONE = "none"
    SYNC = "sync"
    STARTUP_AND_SYNC = "startup_and_sync"


FlexRayCycleRepetition = Literal[1, 2, 4, 5, 8, 10, 16, 20, 32, 40, 50, 64]
"""Cycle repetition factors allowed by FlexRay 3.0."""


FlexRayPlacementKey = tuple[int, int, int, FlexRayFrameChannel]
"""``(slot_id, base_cycle, cycle_repetition, channel)``: identifies one placement in the schedule of a FlexRay cluster."""


class FlexRaySlotSchedule(FLYNCBaseModel):
    """
    Placement in the FlexRay communication schedule: a slot, the cycles it repeats in, and the channel.

    Shared by :class:`FlexRayFrameTiming`, which puts a frame into the schedule, and by
    :class:`~flync.model.flync_4_ecu.flexray_interface.FlexRayFrameRef`, which points a node at one such placement.
    The schedule is active in every cycle ``c`` with ``c mod cycle_repetition == base_cycle``.

    Parameters
    ----------
    slot_id : int
        Slot of the placement. Range 1 to 2047. A slot at or below the cluster's ``static_slot_count``
        lies in the static segment, above it in the dynamic segment.
    base_cycle : int
        First communication cycle in which the placement is active. Range 0 to 63, and less than
        ``cycle_repetition``. Defaults to ``0``.
    cycle_repetition : int
        Number of cycles between two occurrences. One of 1, 2, 4, 5, 8, 10, 16, 20, 32, 40, 50, or 64.
        Defaults to ``1``.
    channel : :class:`FlexRayFrameChannel`
        Channel of the placement: ``"A"``, ``"B"``, or ``"AB"`` (both). Defaults to ``"AB"``.
    """

    slot_id: Annotated[int, Field(ge=1, le=FLEXRAY_MAX_SLOT_ID, strict=True)] = Field()
    base_cycle: Annotated[int, Field(ge=0, le=FLEXRAY_MAX_CYCLE_COUNT, strict=True)] = Field(default=0)
    cycle_repetition: FlexRayCycleRepetition = Field(default=1)
    channel: FlexRayFrameChannel = Field(default=FlexRayFrameChannel.AB)

    @model_validator(mode="after")
    def validate_base_cycle_below_repetition(self) -> Self:
        """Require ``base_cycle < cycle_repetition`` (FlexRay 3.0 §9.3.2.2)."""

        if self.base_cycle >= self.cycle_repetition:
            raise err_major(
                "FlexRay schedule of slot {slot}: base_cycle {base} must be less than cycle_repetition {repetition}.",
                slot=self.slot_id,
                base=self.base_cycle,
                repetition=self.cycle_repetition,
                category=Category.VALUE_RANGE,
                error_number="551",
            )
        return self

    def transmission_cycles(self, cycle_count_max: int = FLEXRAY_MAX_CYCLE_COUNT) -> List[int]:
        """Return the communication cycle numbers (0 to ``cycle_count_max``) this timing transmits in."""

        return list(range(self.base_cycle, cycle_count_max + 1, self.cycle_repetition))

    def physical_channels(self) -> frozenset[FlexRayChannelName]:
        """Return the physical channels this timing occupies."""

        if self.channel is FlexRayFrameChannel.AB:
            return frozenset((FlexRayChannelName.A, FlexRayChannelName.B))
        return frozenset((FlexRayChannelName(self.channel.value),))

    @property
    def key(self) -> FlexRayPlacementKey:
        """``(slot_id, base_cycle, cycle_repetition, channel)`` of this placement."""

        return (self.slot_id, self.base_cycle, self.cycle_repetition, self.channel)

    def label(self) -> str:
        """Human-readable description of this placement for messages."""

        return f"slot {self.slot_id}, base_cycle {self.base_cycle}, cycle_repetition {self.cycle_repetition}, channel {self.channel.value}"


class FlexRayFrameTiming(FlexRaySlotSchedule):
    """
    Absolutely scheduled transmission timing of one FlexRay frame.

    A frame carries a list of timings: several entries express cycle multiplexing
    (different ``base_cycle`` / ``cycle_repetition``) or in-cycle repetition (different ``slot_id``).
    Each timing is one placement of the frame in the schedule, and a node references the placements
    it sends or receives, not the frame.

    Parameters
    ----------
    slot_id : int
        Slot in which the frame is transmitted. Range 1 to 2047. A slot at or below the
        cluster's ``static_slot_count`` lies in the static segment, above it in the dynamic segment.
    base_cycle : int
        First communication cycle in which the timing is active. Range 0 to 63, and less than
        ``cycle_repetition``. Defaults to ``0``.
    cycle_repetition : int
        Number of cycles between two transmissions. One of 1, 2, 4, 5, 8, 10, 16, 20, 32, 40, 50, or 64.
        Defaults to ``1``.
    channel : :class:`FlexRayFrameChannel`
        Channel the frame is transmitted on: ``"A"``, ``"B"``, or ``"AB"`` (both). Defaults to ``"AB"``.
    """


class FlexRayFrame(Frame):
    """
    Frame transmitted on a FlexRay cluster.

    A FlexRay frame is identified by its name and located by the ``timings`` that place it
    in the communication schedule. The payload is packed from the same
    :class:`~flync.model.flync_4_signal.pdu.PDUInstance` objects as every other FLYNC frame.

    Parameters
    ----------
    name : str
        Unique name of the frame on its cluster.
    length : int
        Used payload length in bytes. Range 0 to 254. For a static frame it may be shorter than the
        cluster's ``static_payload_length``; the rest of the static payload is padding.
    frame_usage : Literal[str], optional
        Tag identifying special usage of the frame. One of:
        ``"application"``, ``"bap"``, ``"diag_request"``, ``"diag_response"``, ``"diag_state"``,
        ``"network_management"``, ``"other"``, ``"service"``, ``"tpl"``, ``"xcp_pre_configured"``,
        ``"xcp_runtime_configured"``.
    description : str, optional
        Optional human-readable description.
    timings : list of :class:`FlexRayFrameTiming`
        Absolutely scheduled timings of this frame. At least one entry is required.
    message_id : int, optional
        Optional 16-bit message identifier used by receivers to filter dynamic-segment frames.
        Range 0 to 65535. Only allowed for a frame scheduled in the dynamic segment.
    allow_dynamic_length : bool
        Whether the L-PDU length may be reduced at runtime. Defaults to ``False``.
    """

    type: Literal["flexray"] = Field(default="flexray")
    length: Annotated[int, Field(ge=0, le=FLEXRAY_MAX_FRAME_LENGTH)] = Field()
    timings: Annotated[List[FlexRayFrameTiming], Field(min_length=1)] = Field()
    message_id: Annotated[int, Field(ge=0, le=0xFFFF, strict=True)] | None = Field(default=None)
    allow_dynamic_length: bool = Field(default=False)

    @model_validator(mode="after")
    def validate_unique_timings(self) -> Self:
        """Reject two timings that occupy the same slot on the same physical channel in the same cycle.

        Two identical timings are the extreme case of an overlap, so this single check also
        rejects a duplicated timing entry. ``A`` and ``AB`` overlap on channel A.
        """

        occupied: dict[tuple[int, FlexRayChannelName], set[int]] = defaultdict(set)
        for timing in self.timings:
            cycles = set(timing.transmission_cycles())
            for channel in sorted(timing.physical_channels()):
                key = (timing.slot_id, channel)
                overlap = occupied[key] & cycles
                if overlap:
                    raise err_minor(
                        "FlexRayFrame '{name}' schedules slot {slot} on channel {channel} in overlapping cycle(s) "
                        "{cycles} via more than one timing entry.",
                        name=self.name,
                        slot=timing.slot_id,
                        channel=channel.value,
                        cycles=sorted(overlap),
                        category=Category.CONSISTENCY,
                        error_number="548",
                    )
                occupied[key].update(cycles)
        return self

    def physical_channels(self) -> frozenset[FlexRayChannelName]:
        """Return every physical channel this frame is scheduled on."""

        return frozenset(channel for timing in self.timings for channel in timing.physical_channels())


class FlexRayStaticSegmentTiming(FLYNCBaseModel):
    """
    Timing of the static segment of a FlexRay cluster.

    Every field is optional: an unset value is left to the FlexRay driver and skips the checks that need it.

    Parameters
    ----------
    slot_duration : int, optional
        Duration of one static slot in macroticks (``gdStaticSlot``). Range 3 to 664. Defaults to ``None``.
    action_point_offset : int, optional
        Offset of the action point in a static slot, in macroticks (``gdActionPointOffset``). Range 1 to 63, less than
        ``slot_duration``. Defaults to ``None``.
    """

    slot_duration: Annotated[int, Field(ge=3, le=664, strict=True)] | None = Field(default=None)
    action_point_offset: Annotated[int, Field(ge=1, le=63, strict=True)] | None = Field(default=None)

    @model_validator(mode="after")
    def validate_action_point_inside_slot(self) -> Self:
        """Require the action point to lie inside the static slot when both are given."""

        if self.action_point_offset is not None and self.slot_duration is not None and self.action_point_offset >= self.slot_duration:
            raise err_major(
                "FlexRay static segment: action_point_offset {offset} MT must be less than slot_duration {slot} MT.",
                offset=self.action_point_offset,
                slot=self.slot_duration,
                category=Category.CONSISTENCY,
                error_number="554",
            )
        return self


class FlexRayDynamicSegmentTiming(FLYNCBaseModel):
    """
    Timing of the dynamic segment of a FlexRay cluster.

    Every field is optional: an unset value is left to the FlexRay driver and skips the checks that need it.

    Parameters
    ----------
    minislot_duration : int, optional
        Duration of one minislot in macroticks (``gdMinislot``). Range 2 to 63. Defaults to ``None``.
    action_point_offset : int, optional
        Offset of the action point in a minislot, in macroticks (``gdMinislotActionPointOffset``). Range 1 to 31, less
        than ``minislot_duration``. Defaults to ``None``.
    """

    minislot_duration: Annotated[int, Field(ge=2, le=63, strict=True)] | None = Field(default=None)
    action_point_offset: Annotated[int, Field(ge=1, le=31, strict=True)] | None = Field(default=None)

    @model_validator(mode="after")
    def validate_action_point_inside_minislot(self) -> Self:
        """Require the action point to lie inside the minislot when both are given."""

        if self.action_point_offset is not None and self.minislot_duration is not None and self.action_point_offset >= self.minislot_duration:
            raise err_major(
                "FlexRay dynamic segment: action_point_offset {offset} MT must be less than minislot_duration {slot} MT.",
                offset=self.action_point_offset,
                slot=self.minislot_duration,
                category=Category.CONSISTENCY,
                error_number="555",
            )
        return self


class FlexRayClusterTiming(FLYNCBaseModel):
    """
    Protocol timing of a FlexRay cluster, grouped by segment.

    Every field is optional. ``cycle`` and ``macrotick_duration`` default to the common values of 5 ms and 1 µs; the
    segment durations, network idle time, and symbol window have no sensible default and are left to the FlexRay driver
    when unset. Ranges follow FlexRay 3.0.1, Appendix B.

    Parameters
    ----------
    cycle : float, optional
        Duration of one communication cycle in seconds (``gdCycle``). Greater than 0, at most 0.016. Defaults to ``0.005``.
    macrotick_duration : float, optional
        Duration of one macrotick in seconds (``gdMacrotick``). Range 1 µs to 6 µs. ``cycle`` must be a whole number of
        macroticks. Defaults to ``1e-6``.
    static_segment : :class:`FlexRayStaticSegmentTiming`, optional
        Timing of the static segment. Defaults to ``None``.
    dynamic_segment : :class:`FlexRayDynamicSegmentTiming`, optional
        Timing of the dynamic segment. Defaults to ``None``.
    network_idle_time : int, optional
        Duration of the network idle time in macroticks (``gdNIT``). Range 2 to 15978. Defaults to ``None``.
    symbol_window : int, optional
        Duration of the symbol window in macroticks (``gdSymbolWindow``). Range 0 to 162. Defaults to ``None``.
    """

    cycle: Annotated[float, Field(gt=0, le=FLEXRAY_MAX_CYCLE)] = Field(default=FLEXRAY_DEFAULT_CYCLE)
    macrotick_duration: Annotated[float, Field(ge=1e-6, le=6e-6)] = Field(default=FLEXRAY_DEFAULT_MACROTICK)
    static_segment: FlexRayStaticSegmentTiming | None = Field(default=None)
    dynamic_segment: FlexRayDynamicSegmentTiming | None = Field(default=None)
    network_idle_time: Annotated[int, Field(ge=2, le=15978, strict=True)] | None = Field(default=None)
    symbol_window: Annotated[int, Field(ge=0, le=162, strict=True)] | None = Field(default=None)

    @model_validator(mode="after")
    def validate_cycle_is_whole_macroticks(self) -> Self:
        """Require the cycle to be a whole number of macroticks (``gMacroPerCycle``)."""

        ratio = self.cycle / self.macrotick_duration
        if not math.isclose(ratio, round(ratio), rel_tol=_MACROTICK_TOLERANCE):
            raise err_minor(
                "FlexRay timing: cycle {cycle} s is not an integer multiple of macrotick_duration {macrotick} s ({ratio} macroticks).",
                cycle=self.cycle,
                macrotick=self.macrotick_duration,
                ratio=ratio,
                category=Category.CONSISTENCY,
                error_number="535",
            )
        return self

    @property
    def macro_per_cycle(self) -> int:
        """Return the number of macroticks in one communication cycle (``gMacroPerCycle``)."""

        return round(self.cycle / self.macrotick_duration)

    @property
    def static_slot_duration(self) -> Optional[int]:
        """``gdStaticSlot`` in macroticks, or ``None`` when unset."""

        return self.static_segment.slot_duration if self.static_segment else None

    @property
    def minislot_duration(self) -> Optional[int]:
        """``gdMinislot`` in macroticks, or ``None`` when unset."""

        return self.dynamic_segment.minislot_duration if self.dynamic_segment else None

    @property
    def static_action_point_offset(self) -> Optional[int]:
        """``gdActionPointOffset`` in macroticks, or ``None`` when unset."""

        return self.static_segment.action_point_offset if self.static_segment else None

    @property
    def minislot_action_point_offset(self) -> Optional[int]:
        """``gdMinislotActionPointOffset`` in macroticks, or ``None`` when unset."""

        return self.dynamic_segment.action_point_offset if self.dynamic_segment else None


class FlexRayCluster(FLYNCBaseModel):
    """
    FlexRay cluster configuration.

    The minimal description of a FlexRay network needs the static segment size and payload length and the frames with
    their slot schedule. The protocol durations are grouped in the optional ``timing`` container: they are checked for
    consistency when supplied and otherwise left to the FlexRay driver, and a warning names every missing part.
    Ranges follow FlexRay 3.0.1, Appendix B.

    Parameters
    ----------
    name : str
        Unique name of the cluster.
    description : str, optional
        Optional human-readable description.
    version : str, optional
        Version string (maximum length 128). Defaults to ``""``.
    baud_rate : int
        Bit rate in bits/s: 2 500 000, 5 000 000, or 10 000 000 (``gdBit`` 0.4, 0.2, or 0.1 µs). Defaults to 10 000 000.
    static_slot_count : int
        Number of static slots in the communication cycle (``gNumberOfStaticSlots``). Range 2 to 1023.
    static_payload_length : int
        Payload length of every static frame in bytes (``gPayloadLengthStatic`` × 2). Even, range 0 to 254.
        Others (e.g., FIBEX) give this value in two-byte words: divide by two.
    minislot_count : int
        Number of minislots in the dynamic segment (``gNumberOfMinislots``). Range 0 to 7988. Defaults to ``0``
        (no dynamic segment).
    cycle_count_max : int
        Highest communication cycle number (``gCycleCountMax``), so the cluster has ``cycle_count_max + 1`` cycles.
        Odd, range 7 to 63. Defaults to ``63``.
    channels : list of :class:`FlexRayChannelName`
        Physical channels present on the cluster (``gChannels``). Defaults to ``["A", "B"]``.
    timing : :class:`FlexRayClusterTiming`, optional
        Protocol durations of the cluster. Defaults to a :class:`FlexRayClusterTiming` with a 5 ms cycle and a 1 µs
        macrotick; leaving it out is reported as a warning.
    frames : list of :class:`FlexRayFrame`
        Frames scheduled on this cluster. Defaults to an empty list.
    """

    name: str = Field(min_length=1)
    description: str | None = Field(default=None)
    version: str = Field(default="", max_length=128, pattern=r'^[^"\r\n]*$')
    baud_rate: Literal[2_500_000, 5_000_000, 10_000_000] = Field(default=10_000_000)
    static_slot_count: Annotated[int, Field(ge=2, le=FLEXRAY_MAX_STATIC_SLOTS, strict=True)] = Field()
    static_payload_length: Annotated[int, Field(ge=0, le=FLEXRAY_MAX_FRAME_LENGTH, multiple_of=2, strict=True)] = Field()
    minislot_count: Annotated[int, Field(ge=0, le=FLEXRAY_MAX_MINISLOTS, strict=True)] = Field(default=0)
    cycle_count_max: Annotated[int, Field(ge=7, le=FLEXRAY_MAX_CYCLE_COUNT, strict=True)] = Field(default=FLEXRAY_MAX_CYCLE_COUNT)
    channels: List[FlexRayChannelName] = Field(default_factory=lambda: [FlexRayChannelName.A, FlexRayChannelName.B])
    timing: FlexRayClusterTiming = Field(default_factory=FlexRayClusterTiming)
    frames: List[FlexRayFrame] = Field(default_factory=list)

    @model_validator(mode="after")
    def validate_channels(self) -> Self:
        """Require at least one channel and no duplicate channel."""

        if not self.channels:
            raise err_major(
                "FlexRayCluster '{name}' must declare at least one physical channel.",
                name=self.name,
                category=Category.REQUIRED,
                error_number="526",
            )
        validate_list_items_unique(
            [channel.value for channel in self.channels],
            f"FlexRayCluster '{self.name}' channels",
        )
        return self

    @model_validator(mode="after")
    def validate_cycle_count_max_odd(self) -> Self:
        """Require an odd ``cycle_count_max`` (``gCycleCountMax``), so the cluster has an even number of cycles."""

        if self.cycle_count_max % 2 == 0:
            raise err_major(
                "FlexRayCluster '{name}': cycle_count_max {value} must be odd (7, 9, ..., 63).",
                name=self.name,
                value=self.cycle_count_max,
                category=Category.VALUE_RANGE,
                error_number="552",
            )
        return self

    @model_validator(mode="after")
    def validate_frame_names(self) -> Self:
        """Require frame names to be unique on the cluster."""

        validate_list_items_unique(
            [frame.name for frame in self.frames],
            f"FlexRayCluster '{self.name}' frame names",
        )
        return self

    @model_validator(mode="after")
    def validate_frame_channels(self) -> Self:
        """Require every frame timing to use a channel that exists on the cluster."""

        declared = set(self.channels)
        for frame in self.frames:
            missing = frame.physical_channels() - declared
            if missing:
                raise err_major(
                    "FlexRayCluster '{cluster}' frame '{frame}' uses channel(s) {missing} not declared on the cluster (declared: {declared}).",
                    cluster=self.name,
                    frame=frame.name,
                    missing=sorted(channel.value for channel in missing),
                    declared=sorted(channel.value for channel in self.channels),
                    category=Category.REFERENCE,
                    error_number="527",
                )
        return self

    @model_validator(mode="after")
    def validate_cycle_schedule(self) -> Self:
        """Require every timing to fit the cluster's cycle counter."""

        for frame in self.frames:
            for timing in frame.timings:
                if timing.base_cycle > self.cycle_count_max:
                    raise err_major(
                        "FlexRayCluster '{cluster}' frame '{frame}' has base_cycle {cycle} above the cluster cycle_count_max {maximum}.",
                        cluster=self.name,
                        frame=frame.name,
                        cycle=timing.base_cycle,
                        maximum=self.cycle_count_max,
                        category=Category.VALUE_RANGE,
                        error_number="528",
                    )
                if timing.cycle_repetition > self.cycle_count_max + 1:
                    raise err_minor(
                        "FlexRayCluster '{cluster}' frame '{frame}': cycle_repetition {repetition} exceeds the "
                        "cycle_count_max {maximum} of the cluster; the timing transmits only in base_cycle.",
                        cluster=self.name,
                        frame=frame.name,
                        repetition=timing.cycle_repetition,
                        maximum=self.cycle_count_max,
                        category=Category.VALUE_RANGE,
                        error_number="529",
                    )
        return self

    @model_validator(mode="after")
    def validate_segment_placement(self) -> Self:
        """Check frame lengths and slot placement against the static/dynamic segment split."""

        for frame in self.frames:
            self._check_frame_segment(frame)
        return self

    def _check_frame_segment(self, frame: FlexRayFrame) -> None:
        """Require a frame to sit in exactly one segment, then check it against that segment."""

        if len({self.is_static_slot(timing.slot_id) for timing in frame.timings}) > 1:
            raise err_major(
                "FlexRayCluster '{cluster}' frame '{frame}' is scheduled both in the static and the dynamic "
                "segment. A FlexRay frame belongs to exactly one segment.",
                cluster=self.name,
                frame=frame.name,
                category=Category.CONSISTENCY,
                error_number="530",
            )
        if self.is_static_slot(frame.timings[0].slot_id):
            self._check_static_segment(frame)
        else:
            self._check_dynamic_segment(frame)

    def _check_static_segment(self, frame: FlexRayFrame) -> None:
        """Check a static frame's length and message_id against the static segment."""

        if frame.length > self.static_payload_length:
            raise err_major(
                "FlexRayCluster '{cluster}' static frame '{frame}' is {length} bytes, longer than the cluster "
                "static_payload_length of {maximum} bytes.",
                cluster=self.name,
                frame=frame.name,
                length=frame.length,
                maximum=self.static_payload_length,
                category=Category.VALUE_RANGE,
                error_number="531",
            )
        if frame.message_id is not None:
            raise err_minor(
                "FlexRayCluster '{cluster}' frame '{frame}' is static but declares message_id; the message "
                "identifier is a dynamic-segment feature.",
                cluster=self.name,
                frame=frame.name,
                category=Category.CONSISTENCY,
                error_number="533",
            )

    def _check_dynamic_segment(self, frame: FlexRayFrame) -> None:
        """Require a dynamic segment to exist and to reach every slot the frame uses."""

        if self.minislot_count == 0:
            raise err_major(
                "FlexRayCluster '{cluster}' frame '{frame}' is scheduled in the dynamic segment (slot {slot}), "
                "but the cluster declares no minislots.",
                cluster=self.name,
                frame=frame.name,
                slot=frame.timings[0].slot_id,
                category=Category.CONSISTENCY,
                error_number="532",
            )
        last_dynamic_slot = min(self.static_slot_count + self.minislot_count, FLEXRAY_MAX_SLOT_ID)
        for timing in frame.timings:
            if timing.slot_id > last_dynamic_slot:
                raise err_major(
                    "FlexRayCluster '{cluster}' dynamic frame '{frame}' uses slot {slot}, beyond the last "
                    "dynamic slot {last} (static_slot_count + minislot_count).",
                    cluster=self.name,
                    frame=frame.name,
                    slot=timing.slot_id,
                    last=last_dynamic_slot,
                    category=Category.VALUE_RANGE,
                    error_number="549",
                )
            if timing.channel is FlexRayFrameChannel.AB:
                warn(
                    f"FlexRayCluster '{self.name}' dynamic frame '{frame.name}' is scheduled on both channels in slot {timing.slot_id}. "
                    "FlexRay 3.0 only requires controllers to support dynamic frames on channel A or B, so this may not be portable.",
                    category=Category.COMPATIBILITY,
                    error_number="556",
                )

    @model_validator(mode="after")
    def validate_slot_collisions(self) -> Self:
        """Require two frames never to share a slot/channel at the same communication cycle."""

        occupied: dict[tuple[FlexRayChannelName, int, int], str] = {}
        for frame in self.frames:
            for timing in frame.timings:
                for channel in sorted(timing.physical_channels()):
                    self._occupy_slot(occupied, frame.name, timing, channel)
        return self

    def _occupy_slot(
        self,
        occupied: dict[tuple[FlexRayChannelName, int, int], str],
        frame_name: str,
        timing: FlexRayFrameTiming,
        channel: FlexRayChannelName,
    ) -> None:
        """Record *frame_name* in every cycle *timing* transmits in on *channel*, raising on a collision."""

        for cycle in timing.transmission_cycles(self.cycle_count_max):
            key = (channel, timing.slot_id, cycle)
            prior = occupied.get(key)
            if prior is not None and prior != frame_name:
                raise err_major(
                    "FlexRayCluster '{cluster}' has a scheduling collision: slot {slot} on channel "
                    "{channel} in cycle {cycle} is used by both '{first}' and '{second}'.",
                    cluster=self.name,
                    slot=timing.slot_id,
                    channel=channel.value,
                    cycle=cycle,
                    first=prior,
                    second=frame_name,
                    category=Category.UNIQUENESS,
                    error_number="534",
                )
            occupied[key] = frame_name

    @model_validator(mode="after")
    def validate_timing_consistency(self) -> Self:
        """
        Check the segment durations against the cycle when the static slot duration is given.

        The segments must fit in the cycle; when the network idle time is given too, they must fill it exactly (FlexRay 3.0
        Constraint 25). A dynamic segment then needs its minislot duration, or the budget would be wrong.
        """

        timing = self.timing
        if timing.static_slot_duration is None:
            return self
        if self.minislot_count > 0 and timing.minislot_duration is None:
            raise err_major(
                "FlexRayCluster '{name}' declares {count} minislots but no timing.dynamic_segment.minislot_duration, "
                "so the segment durations cannot be checked against the cycle.",
                name=self.name,
                count=self.minislot_count,
                category=Category.REQUIRED,
                error_number="553",
            )
        used = self.segment_macroticks()
        available = timing.macro_per_cycle
        if used > available or (timing.network_idle_time is not None and used != available):
            raise err_major(
                "FlexRayCluster '{name}': the configured segment durations need {used} macroticks, but one cycle has "
                "{available} macroticks. With network_idle_time given they must be equal (FlexRay Constraint 25).",
                name=self.name,
                used=used,
                available=available,
                category=Category.VALUE_RANGE,
                error_number="536",
            )
        return self

    @model_validator(mode="after")
    def warn_incomplete_timing(self) -> Self:
        """Warn when the timing is left out or incomplete, naming the defaults assumed and the checks skipped."""

        if "timing" not in self.model_fields_set:
            warn(
                f"FlexRayCluster '{self.name}' has no timing; assuming a cycle of {FLEXRAY_DEFAULT_CYCLE} s and a macrotick of "
                f"{FLEXRAY_DEFAULT_MACROTICK} s. The segment durations are not checked against the cycle.",
                category=Category.REQUIRED,
                error_number="563",
            )
            return self
        timing = self.timing
        defaulted = [field for field in ("cycle", "macrotick_duration") if field not in timing.model_fields_set]
        if defaulted:
            warn(
                f"FlexRayCluster '{self.name}': timing does not set {', '.join(defaulted)}; assuming "
                f"cycle {timing.cycle} s and macrotick_duration {timing.macrotick_duration} s.",
                category=Category.REQUIRED,
                error_number="564",
            )
        missing = self._missing_timing_parts()
        if missing:
            warn(
                f"FlexRayCluster '{self.name}': timing is incomplete, so some checks are skipped or count the value as 0: {'; '.join(missing)}.",
                category=Category.REQUIRED,
                error_number="565",
            )
        if timing.dynamic_segment is not None and self.minislot_count == 0:
            warn(
                f"FlexRayCluster '{self.name}' configures timing.dynamic_segment but declares no minislots; "
                "the dynamic segment timing is unused.",
                category=Category.CONSISTENCY,
                error_number="566",
            )
        return self

    def _missing_timing_parts(self) -> List[str]:
        """Return a description of every unset timing value that disables or weakens a check."""

        timing = self.timing
        has_dynamic = self.minislot_count > 0
        missing = []
        if timing.static_slot_duration is None:
            missing.append("static_segment.slot_duration (segment budget not checked)")
        if timing.static_action_point_offset is None:
            missing.append("static_segment.action_point_offset")
        if has_dynamic and timing.minislot_duration is None:
            missing.append("dynamic_segment.minislot_duration")
        if has_dynamic and timing.minislot_action_point_offset is None:
            missing.append("dynamic_segment.action_point_offset")
        if timing.network_idle_time is None:
            missing.append("network_idle_time (segments only checked to fit, not to fill the cycle)")
        if timing.symbol_window is None:
            missing.append("symbol_window")
        return missing

    def segment_macroticks(self) -> int:
        """
        Return the macroticks the configured segments take (FlexRay 3.0 Constraint 25).

        ``gdStaticSlot * gNumberOfStaticSlots + adActionPointDifference + gdMinislot * gNumberOfMinislots + gdSymbolWindow + gdNIT``,
        with every unset optional duration counted as 0.
        """

        timing = self.timing
        static = (timing.static_slot_duration or 0) * self.static_slot_count
        dynamic = (timing.minislot_duration or 0) * self.minislot_count
        return static + self.action_point_difference + dynamic + (timing.symbol_window or 0) + (timing.network_idle_time or 0)

    @property
    def action_point_difference(self) -> int:
        """``adActionPointDifference`` (FlexRay 3.0 equation [25]); 0 while either action point offset is unset."""

        static_offset = self.timing.static_action_point_offset
        minislot_offset = self.timing.minislot_action_point_offset
        if static_offset is None or minislot_offset is None or self.minislot_count == 0:
            return 0
        return max(static_offset - minislot_offset, 0)

    @property
    def macro_per_cycle(self) -> int:
        """Return the number of macroticks in one communication cycle (``gMacroPerCycle``)."""

        return self.timing.macro_per_cycle

    def is_static_slot(self, slot_id: int) -> bool:
        """Whether *slot_id* lies in the static segment."""

        return slot_id <= self.static_slot_count

    @property
    def static_frames(self) -> List[FlexRayFrame]:
        """Return the frames scheduled in the static segment."""

        return [frame for frame in self.frames if self.is_static_slot(frame.timings[0].slot_id)]

    @property
    def dynamic_frames(self) -> List[FlexRayFrame]:
        """Return the frames scheduled in the dynamic segment."""

        return [frame for frame in self.frames if not self.is_static_slot(frame.timings[0].slot_id)]

    def get_frame(self, name: str) -> Optional[FlexRayFrame]:
        """Return the frame called *name*, or ``None``."""

        return next((frame for frame in self.frames if frame.name == name), None)

    def find_placement(self, key: FlexRayPlacementKey) -> Optional[tuple[FlexRayFrame, FlexRayFrameTiming]]:
        """Return the frame and its timing scheduled at *key* ``(slot_id, base_cycle, cycle_repetition, channel)``, or ``None``."""

        return next(((frame, timing) for frame in self.frames for timing in frame.timings if timing.key == key), None)

    def placements_in_slot(self, slot_id: int) -> List[tuple[FlexRayFrame, FlexRayFrameTiming]]:
        """Return every frame and timing scheduled in *slot_id*."""

        return [(frame, timing) for frame in self.frames for timing in frame.timings if timing.slot_id == slot_id]
