"""Top-level package for flync-4-bus."""

from flync.model.flync_4_bus.can_bus import (
    CANBus,
)
from flync.model.flync_4_bus.flexray_cluster import (
    FLEXRAY_DEFAULT_CYCLE,
    FLEXRAY_DEFAULT_MACROTICK,
    FLEXRAY_MAX_CYCLE_COUNT,
    FLEXRAY_MAX_FRAME_LENGTH,
    FLEXRAY_MAX_MINISLOTS,
    FLEXRAY_MAX_SLOT_ID,
    FLEXRAY_MAX_STATIC_SLOTS,
    FlexRayChannelName,
    FlexRayCluster,
    FlexRayClusterTiming,
    FlexRayCycleRepetition,
    FlexRayDynamicSegmentTiming,
    FlexRayFrame,
    FlexRayFrameChannel,
    FlexRayFrameTiming,
    FlexRayKeySlotUsage,
    FlexRayPlacementKey,
    FlexRaySlotSchedule,
    FlexRayStaticSegmentTiming,
)
from flync.model.flync_4_bus.lin_bus import (
    LINBus,
    LINScheduleEntry,
    LINScheduleTable,
)

KEY = "BUS"
__all__ = [
    # CAN
    "CANBus",
    # LIN
    "LINScheduleEntry",
    "LINScheduleTable",
    "LINBus",
    # FlexRay
    "FLEXRAY_DEFAULT_CYCLE",
    "FLEXRAY_DEFAULT_MACROTICK",
    "FLEXRAY_MAX_CYCLE_COUNT",
    "FLEXRAY_MAX_FRAME_LENGTH",
    "FLEXRAY_MAX_MINISLOTS",
    "FLEXRAY_MAX_SLOT_ID",
    "FLEXRAY_MAX_STATIC_SLOTS",
    "FlexRayChannelName",
    "FlexRayCluster",
    "FlexRayClusterTiming",
    "FlexRayCycleRepetition",
    "FlexRayDynamicSegmentTiming",
    "FlexRayFrame",
    "FlexRayFrameChannel",
    "FlexRayFrameTiming",
    "FlexRayKeySlotUsage",
    "FlexRayPlacementKey",
    "FlexRaySlotSchedule",
    "FlexRayStaticSegmentTiming",
]
