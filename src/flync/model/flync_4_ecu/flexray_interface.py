"""FlexRay interface configuration for ECU controllers."""

from typing import Annotated, List, Self

from pydantic import Field, model_validator

from flync.core.annotations import Implied, ImpliedStrategy
from flync.core.base_models import FLYNCBaseModel
from flync.core.utils.exceptions import Category, err_major
from flync.model.flync_4_ecu.controller_interface import ControllerInterface
from flync.model.flync_4_flexray.cluster import (
    FLEXRAY_MAX_SLOT_ID,
    FlexRayChannelName,
    FlexRayKeySlotUsage,
)


class FlexRayFrameRef(FLYNCBaseModel):
    """
    Reference to a FlexRay frame by name.

    The cluster is not part of the reference: it is the ``bus_ref`` of the owning
    :class:`FlexRayInterface`. A FlexRay frame is addressed by name because its slot identifier
    may be reused by a different frame in another communication cycle.

    Parameters
    ----------
    frame_ref : str
        Name of the :class:`~flync.model.flync_4_flexray.cluster.FlexRayFrame` on the interface's cluster.
    """

    frame_ref: str = Field(min_length=1)


class FlexRayInterface(ControllerInterface):
    """
    FlexRay interface of a controller, declaring the node's attachment to a FlexRay cluster.

    The interface names the cluster it is attached to, the physical channel(s) it listens to, its
    role in the startup/synchronization protocol and the frames it sends and receives.

    Parameters
    ----------
    name : str
        Name of the FlexRay interface, implied from the file name on disk.
    bus_ref : str
        Name of the :class:`~flync.model.flync_4_flexray.cluster.FlexRayCluster` this interface connects to.
    channels : list of :class:`~flync.model.flync_4_flexray.cluster.FlexRayChannelName`
        Physical channels this node is connected to. Defaults to ``["A", "B"]``.
    key_slot_id : int, optional
        Key slot identifier of the node. Range 1 to 2047. Required when ``key_slot_usage`` is not ``"none"``.
        Defaults to ``None``.
    key_slot_usage : :class:`~flync.model.flync_4_flexray.cluster.FlexRayKeySlotUsage`
        Role of the key slot: ``"none"`` (not a startup/sync node), ``"startup"`` (coldstart node),
        ``"sync"`` (synchronization node) or ``"startup_and_sync"``. Defaults to ``"none"``.
    key_slot_only_enabled : bool
        Whether the node transmits only in its key slot. Defaults to ``False``.
    wakeup_channel : :class:`~flync.model.flync_4_flexray.cluster.FlexRayChannelName`, optional
        Channel on which the node sends the wake-up pattern, or ``None`` when it cannot wake the cluster.
        Defaults to ``None``.
    sender_frames : list of :class:`FlexRayFrameRef`
        Frames transmitted by this node on the cluster. Defaults to an empty list.
    receiver_frames : list of :class:`FlexRayFrameRef`
        Frames received by this node from the cluster. Defaults to an empty list.
    """

    name: Annotated[str, Implied(strategy=ImpliedStrategy.FILE_NAME)] = Field()
    bus_ref: str = Field(min_length=1)
    channels: List[FlexRayChannelName] = Field(default_factory=lambda: [FlexRayChannelName.A, FlexRayChannelName.B])
    key_slot_id: Annotated[int, Field(ge=1, le=FLEXRAY_MAX_SLOT_ID, strict=True)] | None = Field(default=None)
    key_slot_usage: FlexRayKeySlotUsage = Field(default=FlexRayKeySlotUsage.NONE)
    key_slot_only_enabled: bool = Field(default=False)
    wakeup_channel: FlexRayChannelName | None = Field(default=None)
    sender_frames: List[FlexRayFrameRef] = Field(default_factory=list)
    receiver_frames: List[FlexRayFrameRef] = Field(default_factory=list)

    @model_validator(mode="after")
    def validate_channels(self) -> Self:
        """Require at least one channel and no duplicate channel."""

        if not self.channels:
            raise err_major(
                "FlexRayInterface '{name}' must declare at least one physical channel.",
                name=self.name,
                category=Category.REQUIRED,
                error_number="523",
            )
        if len(set(self.channels)) != len(self.channels):
            raise err_major(
                "FlexRayInterface '{name}' declares duplicate channel(s): {channels}",
                name=self.name,
                channels=[channel.value for channel in self.channels],
                category=Category.UNIQUENESS,
                error_number="524",
            )
        if self.wakeup_channel is not None and self.wakeup_channel not in self.channels:
            raise err_major(
                "FlexRayInterface '{name}' uses wakeup_channel {wakeup} but is not attached to that channel (attached: {channels}).",
                name=self.name,
                wakeup=self.wakeup_channel.value,
                channels=[channel.value for channel in self.channels],
                category=Category.CONSISTENCY,
                error_number="525",
            )
        return self

    @model_validator(mode="after")
    def validate_key_slot(self) -> Self:
        """Require a key slot identifier when the node is a startup or sync node."""

        if self.key_slot_usage is not FlexRayKeySlotUsage.NONE and self.key_slot_id is None:
            raise err_major(
                "FlexRayInterface '{name}': key_slot_usage '{usage}' requires key_slot_id.",
                name=self.name,
                usage=self.key_slot_usage.value,
                category=Category.REQUIRED,
                error_number="526",
            )
        if self.key_slot_only_enabled and self.key_slot_id is None:
            raise err_major(
                "FlexRayInterface '{name}': key_slot_only_enabled requires key_slot_id.",
                name=self.name,
                category=Category.REQUIRED,
                error_number="527",
            )
        return self

    @model_validator(mode="after")
    def validate_frame_references_unique(self) -> Self:
        """Reject duplicate frame references in ``sender_frames`` and ``receiver_frames``."""

        for field_name, frames in (
            ("sender_frames", self.sender_frames),
            ("receiver_frames", self.receiver_frames),
        ):
            names = [ref.frame_ref for ref in frames]
            duplicates = sorted({name for name in names if names.count(name) > 1})
            if duplicates:
                raise err_major(
                    "FlexRayInterface '{name}' has duplicate frame_ref(s) in {field}: {duplicates}",
                    name=self.name,
                    field=field_name,
                    duplicates=duplicates,
                    category=Category.UNIQUENESS,
                    error_number="528",
                )
        return self

    @property
    def is_startup_node(self) -> bool:
        """Whether this node participates in cluster startup (coldstart)."""

        return self.key_slot_usage in (
            FlexRayKeySlotUsage.STARTUP,
            FlexRayKeySlotUsage.STARTUP_AND_SYNC,
        )

    @property
    def is_sync_node(self) -> bool:
        """Whether this node transmits synchronization frames."""

        return self.key_slot_usage in (
            FlexRayKeySlotUsage.SYNC,
            FlexRayKeySlotUsage.STARTUP_AND_SYNC,
        )
