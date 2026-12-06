"""FlexRay protocol models for FLYNC.

The package groups the cluster and frame schedule models of a FlexRay
network. Physical attachment to the cluster is declared by
:class:`~flync.model.flync_4_ecu.flexray_interface.FlexRayInterface` on an ECU controller.
"""

from flync.model.flync_4_flexray.cluster import (
    FLEXRAY_MAX_CYCLE_COUNT,
    FLEXRAY_MAX_FRAME_LENGTH,
    FLEXRAY_MAX_SLOT_ID,
    FLEXRAY_MAX_STATIC_SLOTS,
    FlexRayChannelName,
    FlexRayCluster,
    FlexRayCycleRepetition,
    FlexRayFrame,
    FlexRayFrameChannel,
    FlexRayFrameTiming,
    FlexRayKeySlotUsage,
)

KEY = "FRX"
__all__ = [
    "FLEXRAY_MAX_CYCLE_COUNT",
    "FLEXRAY_MAX_FRAME_LENGTH",
    "FLEXRAY_MAX_SLOT_ID",
    "FLEXRAY_MAX_STATIC_SLOTS",
    "FlexRayChannelName",
    "FlexRayCluster",
    "FlexRayCycleRepetition",
    "FlexRayFrame",
    "FlexRayFrameChannel",
    "FlexRayFrameTiming",
    "FlexRayKeySlotUsage",
]
