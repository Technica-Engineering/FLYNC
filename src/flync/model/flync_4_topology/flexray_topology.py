"""Runtime-derived FlexRay bus topology.

The topology is derived from the FlexRay cluster definitions under
``communication.channels.flexray_clusters`` and the ``flexray_interfaces`` of every ECU
controller. It is never authored in YAML.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Literal

from pydantic import Field

from flync.core.base_models import FLYNCBaseModel
from flync.core.utils.exceptions import Category, err_major, warn
from flync.model.flync_4_ecu.ecu import ECU
from flync.model.flync_4_ecu.flexray_interface import FlexRayFrameRef, FlexRayInterface
from flync.model.flync_4_flexray.cluster import (
    FlexRayChannelName,
    FlexRayCluster,
    FlexRayFrame,
)

if TYPE_CHECKING:  # pragma: no cover
    from flync.model.flync_model import FLYNCModel


class FlexRayAttachmentPoint(FLYNCBaseModel):
    """
    A single ECU controller interface attached to a FlexRay cluster.

    Parameters
    ----------
    ecu_name : str
        Name of the ECU that owns the attached interface.
    controller_name : str
        Name of the controller that owns the attached interface.
    interface_name : str
        Name of the FlexRay interface attached to the cluster.
    role : Literal["flexray_node"]
        Role the interface plays on the cluster. Always ``"flexray_node"``.
    """

    ecu_name: str = Field(min_length=1)
    controller_name: str = Field(min_length=1)
    interface_name: str = Field(min_length=1)
    role: Literal["flexray_node"] = Field(default="flexray_node")
    _interface: FlexRayInterface | None = None
    _ecu: ECU | None = None


class FlexRayClusterTopology(FLYNCBaseModel):
    """
    Runtime-derived attachment topology of a single FlexRay cluster.

    Parameters
    ----------
    cluster_name : str
        Name of the cluster, matching ``bus_ref`` on the attached interfaces.
    attachments : list of :class:`FlexRayAttachmentPoint`
        ECU controller interfaces attached to this cluster.
    """

    cluster_name: str = Field(min_length=1)
    attachments: list[FlexRayAttachmentPoint] = Field(default_factory=list)
    _cluster: FlexRayCluster | None = None

    @property
    def startup_nodes(self) -> list[FlexRayAttachmentPoint]:
        """All attachments whose interface is a startup (coldstart) node."""

        return [attachment for attachment in self.attachments if _interface(attachment).is_startup_node]

    @property
    def sync_nodes(self) -> list[FlexRayAttachmentPoint]:
        """All attachments whose interface is a synchronization node."""

        return [attachment for attachment in self.attachments if _interface(attachment).is_sync_node]


def _interface(attachment: FlexRayAttachmentPoint) -> FlexRayInterface:
    """Return the FlexRay interface behind *attachment*."""

    iface = attachment._interface
    if iface is None:
        raise err_major(
            "FlexRay attachment '{name}' is not bound to a FlexRay interface.",
            name=attachment.interface_name,
            category=Category.STRUCTURAL,
            error_number="542",
        )
    return iface


def build_flexray_topologies(
    flync_model: FLYNCModel,
) -> tuple[list[FlexRayClusterTopology], dict[str, FlexRayCluster] | None]:
    """Derive the FlexRay attachment topology from cluster definitions and ECU interfaces."""

    channels = flync_model.communication.channels if flync_model.communication else None
    defs = {bus.name: bus for bus in channels.flexray_clusters} if channels and channels.flexray_clusters is not None else None
    by_name: dict[str, FlexRayClusterTopology] = {}
    _collect_attachments(by_name, flync_model.ecus or [])
    if defs is not None:
        for name in defs:
            by_name.setdefault(name, FlexRayClusterTopology(cluster_name=name))
    for name, topology in by_name.items():
        topology._cluster = defs.get(name) if defs is not None else None
    return list(by_name.values()), defs


def _collect_attachments(by_name: dict[str, FlexRayClusterTopology], ecus: list[ECU]) -> None:
    """Create one attachment point per ECU FlexRay interface, grouped by the interface's ``bus_ref``."""

    for ecu in ecus:
        for controller in ecu.controllers or []:
            for iface in controller.flexray_interfaces or []:
                topology = by_name.setdefault(iface.bus_ref, FlexRayClusterTopology(cluster_name=iface.bus_ref))
                attachment = FlexRayAttachmentPoint(
                    ecu_name=ecu.name,
                    controller_name=controller.name,
                    interface_name=iface.name,
                )
                attachment._interface = iface
                attachment._ecu = ecu
                topology.attachments.append(attachment)


def _interface_channels(iface: FlexRayInterface) -> set[FlexRayChannelName]:
    """Return the physical channels an interface is attached to."""

    return set(iface.channels)


def _frame_channels(frame: FlexRayFrame) -> set[FlexRayChannelName]:
    """Return every physical channel a frame is scheduled on."""

    channels: set[FlexRayChannelName] = set()
    for timing in frame.timings:
        channels.update(timing.physical_channels())
    return channels


def _validate_cluster_ref_known(topology: FlexRayClusterTopology, defs: dict[str, FlexRayCluster] | None) -> None:
    """Require every referenced cluster to be declared, or warn when no clusters are loaded."""

    if defs is not None:
        if topology.cluster_name not in defs:
            raise err_major(
                "FlexRay interface(s) reference unknown cluster '{name}'. Defined clusters: {known}",
                name=topology.cluster_name,
                known=sorted(defs),
                category=Category.REFERENCE,
                error_number="221",
            )
    elif topology.attachments:
        warn(
            f"bus_ref '{topology.cluster_name}' referenced by ECU interface(s) cannot be verified: no FlexRay cluster definitions are loaded.",
            category=Category.REFERENCE,
            error_number="545",
        )


def _validate_attachment_count(topology: FlexRayClusterTopology, defs: dict[str, FlexRayCluster] | None) -> None:
    """Warn for a declared cluster with no attached interface or only a single one."""

    if defs is None or topology.cluster_name not in defs:
        return
    count = len(topology.attachments)
    if count == 0:
        warn(
            f"FlexRay cluster '{topology.cluster_name}' is defined but no ECU interface attaches to it.",
            category=Category.CONSISTENCY,
            error_number="546",
        )
    elif count == 1:
        warn(
            f"FlexRay cluster '{topology.cluster_name}' has only a single attached node ({topology.attachments[0].interface_name}).",
            category=Category.CONSISTENCY,
            error_number="547",
        )


def _validate_node_channels(topology: FlexRayClusterTopology) -> None:
    """Require every node to attach only to channels that exist on the cluster."""

    if topology._cluster is None:
        return
    declared = set(topology._cluster.channels)
    for attachment in topology.attachments:
        iface = _interface(attachment)
        missing = _interface_channels(iface) - declared
        if missing:
            raise err_major(
                "FlexRay cluster '{cluster}': node '{node}' is attached to channel(s) {missing} not declared on the "
                "cluster (declared: {declared}).",
                cluster=topology.cluster_name,
                node=attachment.interface_name,
                missing=sorted(channel.value for channel in missing),
                declared=sorted(channel.value for channel in declared),
                category=Category.REFERENCE,
                error_number="534",
            )


def _validate_key_slots(topology: FlexRayClusterTopology) -> None:
    """Require every key slot to lie in the static segment and to be unique per channel."""

    if topology._cluster is None:
        return
    cluster = topology._cluster
    used: dict[tuple[FlexRayChannelName, int], str] = {}
    for attachment in topology.attachments:
        iface = _interface(attachment)
        if iface.key_slot_id is None:
            continue
        if iface.key_slot_id > cluster.static_slot_count:
            raise err_major(
                "FlexRay cluster '{cluster}': node '{node}' uses key slot {slot} outside the static segment (static_slot_count={static}).",
                cluster=topology.cluster_name,
                node=attachment.interface_name,
                slot=iface.key_slot_id,
                static=cluster.static_slot_count,
                category=Category.CONSISTENCY,
                error_number="536",
            )
        for channel in sorted(_interface_channels(iface), key=lambda item: item.value):
            key = (channel, iface.key_slot_id)
            prior = used.get(key)
            if prior is not None:
                raise err_major(
                    "FlexRay cluster '{cluster}': key slot {slot} on channel {channel} is used by both '{first}' "
                    "and '{second}'. A key slot is unique per channel.",
                    cluster=topology.cluster_name,
                    slot=iface.key_slot_id,
                    channel=channel.value,
                    first=prior,
                    second=attachment.interface_name,
                    category=Category.UNIQUENESS,
                    error_number="537",
                )
            used[key] = attachment.interface_name


def _validate_startup_nodes(topology: FlexRayClusterTopology, defs: dict[str, FlexRayCluster] | None) -> None:
    """Warn when a multi-node cluster has no startup node, or only one (no redundancy)."""

    if defs is None or topology.cluster_name not in defs or len(topology.attachments) < 2:
        return
    startup = topology.startup_nodes
    if not startup:
        warn(
            f"FlexRay cluster '{topology.cluster_name}' has no startup (coldstart) node; the cluster cannot be started.",
            category=Category.CONSISTENCY,
            error_number="538",
        )
    elif len(startup) == 1:
        warn(
            f"FlexRay cluster '{topology.cluster_name}' has only one startup (coldstart) node; a second one is required " "for startup redundancy.",
            category=Category.CONSISTENCY,
            error_number="539",
        )


def _validate_frame_references(topology: FlexRayClusterTopology) -> None:
    """Resolve every frame reference and check the node's channels can carry it.

    A sender must be attached to every channel the frame is scheduled on: it transmits the frame,
    so a missing channel would leave one copy of a redundant frame unsent. A receiver only needs to
    reach one of the channels, since one received copy carries the payload.
    """

    if topology._cluster is None:
        return
    frames = {frame.name: frame for frame in topology._cluster.frames}
    for attachment in topology.attachments:
        iface = _interface(attachment)
        channels = _interface_channels(iface)
        for field_name, refs in (
            ("sender_frames", iface.sender_frames),
            ("receiver_frames", iface.receiver_frames),
        ):
            for ref in refs:
                _check_frame_reference(topology, attachment, field_name, ref, frames, channels)


def _check_frame_reference(
    topology: FlexRayClusterTopology,
    attachment: FlexRayAttachmentPoint,
    field_name: str,
    ref: FlexRayFrameRef,
    frames: dict[str, FlexRayFrame],
    channels: set[FlexRayChannelName],
) -> None:
    """Resolve one frame reference and verify the attachment reaches the frame's channels."""

    frame = frames.get(ref.frame_ref)
    if frame is None:
        raise err_major(
            "FlexRay cluster '{cluster}': {field} of node '{node}' references unknown frame '{frame}'. Defined frames: {frames}",
            cluster=topology.cluster_name,
            field=field_name,
            node=attachment.interface_name,
            frame=ref.frame_ref,
            frames=sorted(frames),
            category=Category.REFERENCE,
            error_number="540",
        )
    frame_channels = _frame_channels(frame)
    reachable = frame_channels <= channels if field_name == "sender_frames" else bool(frame_channels & channels)
    if not reachable:
        raise err_major(
            "FlexRay cluster '{cluster}': {field} of node '{node}' references frame '{frame}', but the frame is "
            "scheduled on channel(s) {frame_channels} and the node is attached to {node_channels}.",
            cluster=topology.cluster_name,
            field=field_name,
            node=attachment.interface_name,
            frame=frame.name,
            frame_channels=sorted(channel.value for channel in frame_channels),
            node_channels=sorted(channel.value for channel in channels),
            category=Category.CONSISTENCY,
            error_number="541",
        )


def validate_flexray_topologies(topologies: list[FlexRayClusterTopology], defs: dict[str, FlexRayCluster] | None) -> None:
    """Run the system-wide FlexRay consistency checks."""

    for topology in topologies:
        _validate_cluster_ref_known(topology, defs)
        _validate_attachment_count(topology, defs)
        _validate_node_channels(topology)
        _validate_key_slots(topology)
        _validate_startup_nodes(topology, defs)
        _validate_frame_references(topology)
