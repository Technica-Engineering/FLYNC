"""FlexRay interface configuration for ECU controllers."""

from typing import Annotated, List, Self

from pydantic import Field, model_validator

from flync.core.annotations import Implied, ImpliedStrategy
from flync.core.base_models import FLYNCBaseModel
from flync.core.utils.exceptions import Category, err_major
from flync.model.flync_4_bus.flexray_cluster import (
    FLEXRAY_MAX_STATIC_SLOTS,
    FlexRayChannelName,
    FlexRayKeySlotUsage,
)
from flync.model.flync_4_ecu.controller_interface import BusInterfaceMixin, ControllerInterface
from flync.model.flync_4_ecu.flexray_port import FlexRayPort


class FlexRayFrameRef(FLYNCBaseModel):
    """
    Reference to a FlexRay frame by name.

    The cluster is not part of the reference: it is the cluster the owning :class:`FlexRayInterface` is wired to. A FlexRay frame is
    addressed by name because its slot identifier may be reused by a different frame in another communication cycle.

    Parameters
    ----------
    frame_ref : str
        Name of the :class:`~flync.model.flync_4_bus.flexray_cluster.FlexRayFrame` on the interface's cluster.
    """

    frame_ref: str = Field(min_length=1)


class FlexRayInterface(BusInterfaceMixin, ControllerInterface):
    """
    FlexRay interface of a controller: the node's role in startup and clock synchronization and the frames it sends and receives.

    The interface runs on one :class:`~flync.model.flync_4_ecu.flexray_port.FlexRayPort` per channel it is attached to, joined by
    ``ecu_port_to_controller_interface`` connections in the ECU's internal topology. Its cluster (``bus_ref``) and its channels follow
    from those ports and the system topology; neither is written in the interface file.

    Parameters
    ----------
    name : str
        Name of the FlexRay interface, implied from the file name on disk.
    key_slot_id : int, optional
        Key slot identifier of the node (``pKeySlotID``). Range 1 to 1023; must lie in the static segment of the cluster. Required when
        ``key_slot_usage`` is not ``"none"`` or ``key_slot_only_enabled`` is set. Defaults to ``None``.
    key_slot_usage : :class:`~flync.model.flync_4_bus.flexray_cluster.FlexRayKeySlotUsage`
        Role of the key slot: ``"none"``, ``"sync"`` (sync node) or ``"startup_and_sync"`` (coldstart node). Defaults to ``"none"``.
    key_slot_only_enabled : bool
        Whether the node enters key slot only mode after startup (``pKeySlotOnlyEnabled``). Defaults to ``False``.
    wakeup_channel : :class:`~flync.model.flync_4_bus.flexray_cluster.FlexRayChannelName`, optional
        Channel on which the node sends the wake-up pattern (``pWakeupChannel``), or ``None`` when it cannot wake the cluster. Must be a
        channel one of the interface's ports is on. Defaults to ``None``.
    sender_frames : list of :class:`FlexRayFrameRef`
        Frames transmitted by this node on the cluster. Defaults to an empty list.
    receiver_frames : list of :class:`FlexRayFrameRef`
        Frames received by this node from the cluster. Defaults to an empty list.

    Private Attributes
    ------------------
    _ports :
        The FlexRay ports this interface runs on, at most one per channel, found through the ``ecu_port_to_controller_interface``
        connections that name the interface in the ECU's internal topology. Every FlexRay interface needs at least one. Set when the ECU
        is built.
    _bus_ref :
        Name of the :class:`~flync.model.flync_4_bus.flexray_cluster.FlexRayCluster` this interface is on, read through ``bus_ref``. Set when
        the system is validated, from the ``flexray_cluster`` connection of the system topology that wires the interface's ports.
    """

    name: Annotated[str, Implied(strategy=ImpliedStrategy.FILE_NAME)] = Field()
    key_slot_id: Annotated[int, Field(ge=1, le=FLEXRAY_MAX_STATIC_SLOTS, strict=True)] | None = Field(default=None)
    key_slot_usage: FlexRayKeySlotUsage = Field(default=FlexRayKeySlotUsage.NONE)
    key_slot_only_enabled: bool = Field(default=False)
    wakeup_channel: FlexRayChannelName | None = Field(default=None)
    sender_frames: List[FlexRayFrameRef] = Field(default_factory=list)
    receiver_frames: List[FlexRayFrameRef] = Field(default_factory=list)
    _ports: List[FlexRayPort] = []
    _bus_ref: str | None = None

    @model_validator(mode="after")
    def validate_key_slot(self) -> Self:
        """Require a key slot identifier when the node is a startup or sync node, or uses key slot only mode."""

        if self.key_slot_usage is not FlexRayKeySlotUsage.NONE and self.key_slot_id is None:
            raise err_major(
                "FlexRayInterface '{name}': key_slot_usage '{usage}' requires key_slot_id.",
                name=self.name,
                usage=self.key_slot_usage.value,
                category=Category.REQUIRED,
                error_number="538",
            )
        if self.key_slot_only_enabled and self.key_slot_id is None:
            raise err_major(
                "FlexRayInterface '{name}': key_slot_only_enabled requires key_slot_id.",
                name=self.name,
                category=Category.REQUIRED,
                error_number="539",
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
                    error_number="540",
                )
        return self

    @property
    def ports(self) -> List[FlexRayPort]:
        """The FlexRay ports this interface runs on; empty until the ECU is built."""

        return list(self._ports)

    @property
    def channels(self) -> List[FlexRayChannelName]:
        """The channels this node is attached to (``pChannels``), from its ports; empty until the ECU is built."""

        return sorted({port.channel for port in self._ports})

    @property
    def is_startup_node(self) -> bool:
        """Whether this node participates in cluster startup (coldstart node)."""

        return self.key_slot_usage is FlexRayKeySlotUsage.STARTUP_AND_SYNC

    @property
    def is_sync_node(self) -> bool:
        """Whether this node transmits sync frames (every startup node does)."""

        return self.key_slot_usage is not FlexRayKeySlotUsage.NONE
