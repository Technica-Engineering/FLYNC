"""
The FlexRay branch of the system topology: which FlexRay ports sit on which FlexRay cluster, stored in ``topology/flexray_topology.flync.yaml``.

A FlexRay cluster is wired like a CAN or LIN bus: one connection per cluster, listing the ECU ports on it. Each port is on the channel it
declares (``A`` or ``B``), so a node on both channels lists two ports. The interface running on the ports takes the cluster as its
``bus_ref``. The wiring shared with CAN and LIN (binding, unwired ports, unused buses) is in
:mod:`~flync.model.flync_4_topology.bus_topology`; this module adds the FlexRay checks: channels and bit rate of the ports, key slots and
sync frames, startup nodes, and the schedule placements the nodes send and receive. A node references a placement (slot, cycles, and
channel), not a frame, just as a CAN or LIN node references a frame identifier; the frame follows from the cluster schedule.
"""

from collections.abc import Mapping, Sequence
from typing import ClassVar, Dict, List, Literal, Optional

from pydantic import Field

from flync.core.base_models import FLYNCBaseModel
from flync.core.utils.exceptions import Category, err_major, warn
from flync.model.flync_4_bus.flexray_cluster import FlexRayChannelName, FlexRayCluster, FlexRayFrame, FlexRayFrameTiming, FlexRayPlacementKey
from flync.model.flync_4_ecu.flexray_interface import FlexRayFrameRef, FlexRayInterface
from flync.model.flync_4_ecu.flexray_port import FlexRayPort
from flync.model.flync_4_ecu.port import ECUPort
from flync.model.flync_4_topology.bus_topology import BusConnection, BusNode, _warn_bus_unverifiable, _warn_unused_buses


class FlexRayClusterNode(BusNode):
    """
    One FlexRay port on a FlexRay cluster, on the channel the port declares.

    Parameters
    ----------
    ecu_port_name : str
        Name of the FlexRay port on the cluster (alias: ``ecu_port``).
    """

    _ecu_port: Optional[FlexRayPort] = None

    @property
    def ecu_port(self) -> Optional[FlexRayPort]:
        """The port this node names, available once the connection has been bound."""

        return self._ecu_port

    @property
    def channel(self) -> Optional[FlexRayChannelName]:
        """The channel this node is on, from its port; ``None`` while unbound."""

        return self._ecu_port.channel if self._ecu_port is not None else None


class FlexRayClusterConnection(BusConnection):
    """
    The FlexRay ports on one FlexRay cluster.

    Parameters
    ----------
    type : Literal["flexray_cluster"]
        The type of the connection. Defaults to ``"flexray_cluster"``.
    id : str
        Name of the FlexRay cluster, as declared under ``communication/channels/flexray/``.
    nodes : list of :class:`FlexRayClusterNode`
        The FlexRay ports on the cluster, one per node and channel.
    """

    KIND: ClassVar[str] = "FlexRay"

    type: Literal["flexray_cluster"] = Field(default="flexray_cluster")
    nodes: List[FlexRayClusterNode] = Field()

    _bus: Optional[FlexRayCluster] = None

    def bind(self, ports_by_name: Mapping[str, ECUPort]) -> None:
        """Resolve every node's ``ecu_port`` against the ports of all ECUs, and point each port back at this connection."""

        for node in self.nodes:
            port = self._find_port(node, ports_by_name)
            if not isinstance(port, FlexRayPort):
                raise self._wrong_kind(port)
            node._ecu_port = port
            port._bus_connection = self

    @property
    def interfaces(self) -> List[FlexRayInterface]:
        """The FlexRay interfaces running on the ports of this cluster, each once, in node order."""

        seen: Dict[int, FlexRayInterface] = {}
        for node in self.nodes:
            iface = node.interface
            if isinstance(iface, FlexRayInterface):
                seen.setdefault(id(iface), iface)
        return list(seen.values())

    @property
    def startup_nodes(self) -> List[FlexRayInterface]:
        """The interfaces on this cluster that are startup (coldstart) nodes."""

        return [iface for iface in self.interfaces if iface.is_startup_node]

    @property
    def sync_nodes(self) -> List[FlexRayInterface]:
        """The interfaces on this cluster that send sync frames."""

        return [iface for iface in self.interfaces if iface.is_sync_node]


class FlexRayTopology(FLYNCBaseModel):
    """
    The system-wide FlexRay wiring: which FlexRay ports sit on which FlexRay cluster.

    Stored in ``topology/flexray_topology.flync.yaml``.

    Parameters
    ----------
    connections : list of :class:`FlexRayClusterConnection`
        One connection per FlexRay cluster.
    """

    connections: List[FlexRayClusterConnection] = Field(default_factory=list)


# ---------------------------------------------------------------------------
# System-wide checks of the clusters, run on the bound wiring
# ---------------------------------------------------------------------------


def validate_flexray_connections(topology: Optional[FlexRayTopology], defs: Optional[Mapping[str, FlexRayCluster]]) -> None:
    """
    Run the system-wide FlexRay checks on the bound wiring of the system topology.

    Parameters
    ----------
    topology : :class:`FlexRayTopology`, optional
        The FlexRay wiring, already bound to the ports of the ECUs; ``None`` when the workspace has none.
    defs : mapping or None
        ``{cluster_name: cluster}`` of the clusters declared under ``communication/channels/flexray/``, or ``None`` when none are declared.
    """

    connections = list(topology.connections) if topology is not None else []
    _validate_interface_on_one_cluster(connections)
    for conn in connections:
        _warn_bus_unverifiable(conn, defs)
        _validate_attachment_count(conn)
        if conn._bus is None:
            continue
        _validate_port_channels(conn, conn._bus)
        _validate_port_speeds(conn, conn._bus)
        _validate_key_slots(conn, conn._bus)
        _validate_startup_nodes(conn, conn._bus)
        _validate_frame_references(conn, conn._bus)
        _validate_sync_frames(conn, conn._bus)
        _validate_frame_senders(conn, conn._bus)
    _warn_unused_buses(connections, defs, "FlexRay")


def _node_label(iface: FlexRayInterface) -> str:
    """``ecu/interface`` of a FlexRay interface for messages, the interface name alone while it has no port."""

    port = iface._ports[0] if iface._ports else None
    ecu = port._ecu if port is not None else None
    return f"{ecu.name}/{iface.name}" if ecu is not None else iface.name


def _validate_interface_on_one_cluster(connections: Sequence[FlexRayClusterConnection]) -> None:
    """Require all ports of one FlexRay interface to sit on the same cluster: a FlexRay controller belongs to one cluster."""

    cluster_of: Dict[int, str] = {}
    for conn in connections:
        for iface in conn.interfaces:
            prior = cluster_of.setdefault(id(iface), conn.id)
            if prior != conn.id:
                raise err_major(
                    "FlexRay interface '{node}' has ports on cluster '{first}' and on cluster '{second}'. All ports of a FlexRay interface "
                    "sit on the same cluster.",
                    node=_node_label(iface),
                    first=prior,
                    second=conn.id,
                    category=Category.CONSISTENCY,
                    error_number="559",
                )


def _validate_attachment_count(conn: FlexRayClusterConnection) -> None:
    """Warn when a wired cluster has only a single attached node; the zero case is reported as an unused cluster."""

    interfaces = conn.interfaces
    if len(interfaces) == 1:
        warn(
            f"FlexRay cluster '{conn.id}' has only a single attached node ({_node_label(interfaces[0])}).",
            category=Category.CONSISTENCY,
            error_number="550",
        )


def _validate_port_channels(conn: FlexRayClusterConnection, cluster: FlexRayCluster) -> None:
    """Require every wired port to be on a channel the cluster declares."""

    declared = set(cluster.channels)
    for node in conn.nodes:
        port = node.ecu_port
        if port is not None and port.channel not in declared:
            raise err_major(
                "FlexRay port '{port}' of ECU '{ecu}' is on channel {channel}, which FlexRay cluster '{cluster}' does not declare "
                "(declared: {declared}).",
                port=port.name,
                ecu=node.ecu_name,
                channel=port.channel.value,
                cluster=conn.id,
                declared=sorted(channel.value for channel in declared),
                category=Category.REFERENCE,
                error_number="541",
            )


def _validate_port_speeds(conn: FlexRayClusterConnection, cluster: FlexRayCluster) -> None:
    """Require the bus driver of every wired port to support the cluster's bit rate."""

    for node in conn.nodes:
        port = node.ecu_port
        if port is not None and port.transceiver.max_baud_rate < cluster.baud_rate:
            raise err_major(
                "FlexRay port '{port}' of ECU '{ecu}' supports at most {max_rate} bit/s but FlexRay cluster '{cluster}' runs at {rate} bit/s.",
                port=port.name,
                ecu=node.ecu_name,
                max_rate=port.transceiver.max_baud_rate,
                cluster=conn.id,
                rate=cluster.baud_rate,
                category=Category.COMPATIBILITY,
                error_number="558",
            )


def _validate_key_slots(conn: FlexRayClusterConnection, cluster: FlexRayCluster) -> None:
    """Require every key slot to lie in the static segment (FlexRay Constraint 54) and to be unique per channel (FIBEX rule 0080)."""

    used: Dict[tuple[FlexRayChannelName, int], str] = {}
    for iface in conn.interfaces:
        if iface.key_slot_id is None:
            continue
        if not cluster.is_static_slot(iface.key_slot_id):
            raise err_major(
                "FlexRay cluster '{cluster}': node '{node}' uses key slot {slot} outside the static segment (static_slot_count={static}).",
                cluster=conn.id,
                node=_node_label(iface),
                slot=iface.key_slot_id,
                static=cluster.static_slot_count,
                category=Category.CONSISTENCY,
                error_number="542",
            )
        for channel in iface.channels:
            key = (channel, iface.key_slot_id)
            prior = used.get(key)
            if prior is not None:
                raise err_major(
                    "FlexRay cluster '{cluster}': key slot {slot} on channel {channel} is used by both '{first}' "
                    "and '{second}'. A key slot is unique per channel.",
                    cluster=conn.id,
                    slot=iface.key_slot_id,
                    channel=channel.value,
                    first=prior,
                    second=_node_label(iface),
                    category=Category.UNIQUENESS,
                    error_number="543",
                )
            used[key] = _node_label(iface)


def _validate_startup_nodes(conn: FlexRayClusterConnection, cluster: FlexRayCluster) -> None:
    """Warn for every channel of a multi-node cluster with fewer than two startup nodes (FIBEX rule 0097)."""

    if len(conn.interfaces) < 2:
        return
    for channel in cluster.channels:
        startup = [iface for iface in conn.startup_nodes if channel in iface.channels]
        if not startup:
            warn(
                f"FlexRay cluster '{conn.id}' has no startup (coldstart) node on channel {channel.value}; the cluster cannot be started.",
                category=Category.CONSISTENCY,
                error_number="544",
            )
        elif len(startup) == 1:
            warn(
                f"FlexRay cluster '{conn.id}' has only one startup (coldstart) node on channel {channel.value} ({_node_label(startup[0])}); "
                "a FlexRay cluster needs at least two to start up.",
                category=Category.CONSISTENCY,
                error_number="545",
            )


def _validate_frame_references(conn: FlexRayClusterConnection, cluster: FlexRayCluster) -> None:
    """
    Resolve every placement reference and check the node's channels can carry it.

    A sender must be attached to every channel of the placement: it transmits the frame, so a missing channel would leave one copy of a
    redundant frame unsent. A receiver only needs to reach one of the channels, since one received copy carries the payload.
    """

    for iface in conn.interfaces:
        for field_name, refs in (("sender_frames", iface.sender_frames), ("receiver_frames", iface.receiver_frames)):
            for ref in refs:
                _validate_frame_reference(conn, cluster, iface, field_name, ref)


def _validate_frame_reference(
    conn: FlexRayClusterConnection, cluster: FlexRayCluster, iface: FlexRayInterface, field_name: str, ref: FlexRayFrameRef
) -> None:
    """Require the placement ``ref`` names to be scheduled on the cluster and the node's channels to carry it."""

    placement = cluster.find_placement(ref.key)
    if placement is None:
        raise err_major(
            "FlexRay cluster '{cluster}': {field} of node '{node}' references {placement}, where no frame is scheduled. "
            "Placements in slot {slot}: {available}",
            cluster=conn.id,
            field=field_name,
            node=_node_label(iface),
            placement=ref.label(),
            slot=ref.slot_id,
            available=[f"{timing.label()} ({frame.name})" for frame, timing in cluster.placements_in_slot(ref.slot_id)] or "none",
            category=Category.REFERENCE,
            error_number="546",
        )
    frame, timing = placement
    channels = set(iface.channels)
    timing_channels = timing.physical_channels()
    reachable = timing_channels <= channels if field_name == "sender_frames" else bool(timing_channels & channels)
    if not reachable:
        raise err_major(
            "FlexRay cluster '{cluster}': {field} of node '{node}' references {placement} (frame '{frame}'), but the node is attached "
            "to channel(s) {node_channels}.",
            cluster=conn.id,
            field=field_name,
            node=_node_label(iface),
            placement=timing.label(),
            frame=frame.name,
            node_channels=sorted(channel.value for channel in channels),
            category=Category.CONSISTENCY,
            error_number="547",
        )


def _sent_placements(iface: FlexRayInterface, cluster: FlexRayCluster) -> List[tuple[FlexRayFrame, FlexRayFrameTiming]]:
    """The placements of *cluster* that *iface* sends; unknown references are skipped (reported by :func:`_validate_frame_references`)."""

    placements = (cluster.find_placement(ref.key) for ref in iface.sender_frames)
    return [placement for placement in placements if placement is not None]


def _validate_sync_frames(conn: FlexRayClusterConnection, cluster: FlexRayCluster) -> None:
    """
    Require every sync node to send its own frame in its key slot on every channel it is on, in every cycle.

    FlexRay 3.0 §9.3.2.2.3 assigns a key slot to its node on all connected channels in all cycles, and the node sends its sync (and
    startup) frame there. Since two frames never share a slot, channel, and cycle, this also keeps every other node out of the key slot
    (FIBEX rule 0147).
    """

    for iface in conn.sync_nodes:
        if iface.key_slot_id is None:
            continue
        covered: set[tuple[FlexRayChannelName, int]] = set()
        for _, timing in _sent_placements(iface, cluster):
            if timing.slot_id == iface.key_slot_id:
                covered.update(
                    (channel, cycle) for channel in timing.physical_channels() for cycle in timing.transmission_cycles(cluster.cycle_count_max)
                )
        missing = sorted(
            {channel.value for channel in iface.channels for cycle in range(cluster.cycle_count_max + 1) if (channel, cycle) not in covered}
        )
        if missing:
            raise err_major(
                "FlexRay cluster '{cluster}': {usage} node '{node}' does not send a frame in its key slot {slot} in every cycle on "
                "channel(s) {channels}. Reference the placement of its sync frame in sender_frames: slot {slot} with base_cycle 0 and "
                "cycle_repetition 1 on all its channels.",
                cluster=conn.id,
                usage=iface.key_slot_usage.value,
                node=_node_label(iface),
                slot=iface.key_slot_id,
                channels=missing,
                category=Category.CONSISTENCY,
                error_number="560",
            )


def _validate_frame_senders(conn: FlexRayClusterConnection, cluster: FlexRayCluster) -> None:
    """Require every placement to have at most one sending node, and warn for a received placement no node on the cluster sends."""

    sender_of: Dict[FlexRayPlacementKey, str] = {}
    for iface in conn.interfaces:
        for frame, timing in _sent_placements(iface, cluster):
            prior = sender_of.setdefault(timing.key, _node_label(iface))
            if prior != _node_label(iface):
                raise err_major(
                    "FlexRay cluster '{cluster}': {placement} (frame '{frame}') is sent by both '{first}' and '{second}'. "
                    "A placement has one sender.",
                    cluster=conn.id,
                    placement=timing.label(),
                    frame=frame.name,
                    first=prior,
                    second=_node_label(iface),
                    category=Category.UNIQUENESS,
                    error_number="561",
                )
    for iface in conn.interfaces:
        for ref in iface.receiver_frames:
            placement = cluster.find_placement(ref.key)
            if placement is not None and ref.key not in sender_of:
                warn(
                    f"FlexRay cluster '{conn.id}': node '{_node_label(iface)}' receives {ref.label()} (frame '{placement[0].name}'), "
                    "which no node on the cluster sends.",
                    category=Category.CONSISTENCY,
                    error_number="562",
                )
