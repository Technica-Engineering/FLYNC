"""
The CAN, LIN, and FlexRay buses of the system topology: the authored wiring, and the system-wide checks that read it.

A CAN or LIN bus, or a FlexRay cluster, is a shared medium, so it is wired the way an Ethernet multidrop segment is: one connection per
bus, listing the ECU ports on it. The connection's ``id`` is the name of the bus declared under ``communication/channels/``. The interface
running on each port takes that bus as its ``bus_ref``; through the port, a node also knows its interface, controller, and ECU.

This module holds the base classes of the wiring, the binding of the connections to the ECU ports, and the checks of the CAN and LIN buses:
LIN master cardinality, LIN schedule table presence and frame coverage, unused and singly-attached buses, and the speed of the transceivers
of the wired ports. The kinds themselves are in :mod:`~flync.model.flync_4_topology.can_topology`,
:mod:`~flync.model.flync_4_topology.lin_topology` and :mod:`~flync.model.flync_4_topology.flexray_topology`, which also holds the FlexRay
checks.
"""

from collections.abc import Mapping
from typing import TYPE_CHECKING, Annotated, ClassVar, Dict, List, Optional, Sequence

from pydantic import Field, model_serializer
from pydantic_core import PydanticCustomError

from flync.core.annotations.reference import Reference
from flync.core.base_models import FLYNCBaseModel
from flync.core.utils.exceptions import Category, err_major, warn
from flync.model.flync_4_bus.can_bus import CANBus
from flync.model.flync_4_bus.flexray_cluster import FlexRayCluster
from flync.model.flync_4_bus.lin_bus import LINBus
from flync.model.flync_4_ecu.can_interface import CANInterface
from flync.model.flync_4_ecu.can_port import CANPort
from flync.model.flync_4_ecu.controller import Controller
from flync.model.flync_4_ecu.ecu import ECU
from flync.model.flync_4_ecu.flexray_interface import FlexRayInterface
from flync.model.flync_4_ecu.flexray_port import FlexRayPort
from flync.model.flync_4_ecu.lin_interface import LINMasterInterface, LINSlaveInterface
from flync.model.flync_4_ecu.lin_port import LINPort
from flync.model.flync_4_ecu.port import ECUPort

if TYPE_CHECKING:
    # The CAN and LIN connections derive from the classes of this module, so they can only be named for the type checker.
    from flync.model.flync_4_topology.can_topology import CANBusConnection, CANTopology
    from flync.model.flync_4_topology.lin_topology import LINBusConnection, LINTopology


class BusNode(FLYNCBaseModel):
    """
    One ECU port on a CAN or LIN bus; the base of :class:`~flync.model.flync_4_topology.can_topology.CANBusNode` and
    :class:`~flync.model.flync_4_topology.lin_topology.LINBusNode`.

    Parameters
    ----------
    ecu_port_name : str
        Name of the ECU port on the bus (alias: ``ecu_port``).
    """

    ecu_port_name: Annotated[str, Reference(source="_ecu_port")] = Field(alias="ecu_port")

    _ecu_port: Optional[CANPort | LINPort | FlexRayPort] = None

    @property
    def ecu_port(self) -> Optional[CANPort | LINPort | FlexRayPort]:
        """The port this node names, available once the connection has been bound."""

        return self._ecu_port

    @property
    def ecu_name(self) -> Optional[str]:
        """Name of the ECU owning this port, available once the connection has been bound."""

        ecu = self._ecu_port._ecu if self._ecu_port is not None else None
        return ecu.name if ecu is not None else None

    @property
    def interface(self) -> Optional[CANInterface | LINMasterInterface | LINSlaveInterface | FlexRayInterface]:
        """The CAN, LIN, or FlexRay interface running on this node's port, once the connection has been bound; ``None`` while the port has none."""

        return self._ecu_port._interface if self._ecu_port is not None else None

    @property
    def controller_name(self) -> Optional[str]:
        """Name of the controller that owns the interface running on this node's port; ``None`` while unbound or without an interface."""

        port = self._ecu_port
        if port is None or port._interface is None or port._ecu is None:
            return None
        for controller in port._ecu.controllers:
            if any(iface is port._interface for iface in _bus_interfaces(controller)):
                return controller.name
        return None

    @property
    def label(self) -> str:
        """How this node is named in a message: ``ECU/port`` once bound, the port name before that."""

        ecu = self.ecu_name
        return f"{ecu}/{self.ecu_port_name}" if ecu else self.ecu_port_name

    @model_serializer
    def serialize(self) -> dict[str, object]:
        return {"ecu_port": self.ecu_port_name}


class BusConnection(FLYNCBaseModel):
    """
    The ECU ports on one CAN or LIN bus; the base of :class:`~flync.model.flync_4_topology.can_topology.CANBusConnection` and
    :class:`~flync.model.flync_4_topology.lin_topology.LINBusConnection`.

    Parameters
    ----------
    id : str
        Name of the bus, as declared under ``communication/channels/``.
    nodes : sequence of :class:`BusNode`
        The ports on the bus. Each kind narrows it to its own node class.
    """

    KIND: ClassVar[str] = ""
    """``"CAN"`` or ``"LIN"``, for messages."""

    id: str = Field(min_length=1)
    nodes: Sequence[BusNode] = Field()

    _bus: Optional[CANBus | LINBus | FlexRayCluster] = None

    @property
    def bus_name(self) -> str:
        """Name of the bus this connection wires, which is its ``id``."""

        return self.id

    def bind(self, ports_by_name: Mapping[str, ECUPort]) -> None:
        """Resolve every node's ``ecu_port`` against the ports of all ECUs, and point each port back at this connection."""

        raise NotImplementedError

    def _find_port(self, node: BusNode, ports_by_name: Mapping[str, ECUPort]) -> ECUPort:
        """The port *node* names, raising when no ECU has one of that name."""

        port = ports_by_name.get(node.ecu_port_name)
        if port is None:
            raise err_major(
                "ECU port '{port}' in {kind} bus connection '{connection}' of the system topology does not exist.",
                port=node.ecu_port_name,
                kind=self.KIND,
                connection=self.id,
                category=Category.REFERENCE,
                error_number="491",
            )
        return port

    def _wrong_kind(self, port: ECUPort) -> PydanticCustomError:
        """The error for a port of another kind than this connection's."""

        return err_major(
            "Port '{port}' of ECU '{ecu}' is a {actual} port and cannot sit on {kind} bus '{connection}'. Only a {kind} port can.",
            port=port.name,
            ecu=port._ecu.name if port._ecu is not None else "?",
            actual=type(port).__name__.removesuffix("Port"),
            kind=self.KIND,
            connection=self.id,
            category=Category.COMPATIBILITY,
            error_number="492",
        )

    @model_serializer
    def serialize(self) -> dict[str, object]:
        return {"type": getattr(self, "type", None), "id": self.id, "nodes": [node.serialize() for node in self.nodes]}


def bind_bus_connections(
    connections: Sequence[BusConnection],
    ecus: Sequence[ECU],
    bus_defs: Optional[Mapping[str, CANBus | LINBus | FlexRayCluster]],
) -> None:
    """
    Resolve the ports of every CAN, LIN, or FlexRay bus connection, then check the wiring against the buses and the interfaces.

    Call :func:`reset_bus_port_wiring` first, so a port an earlier validation bound does not stay bound.

    Parameters
    ----------
    connections : sequence of :class:`BusConnection`
        The connections of one topology, all of one kind.
    ecus : sequence of :class:`~flync.model.flync_4_ecu.ecu.ECU`
        Every ECU of the system.
    bus_defs : mapping or None
        ``{bus_name: bus}`` of the buses of that kind under ``communication/channels/``, or ``None`` when none are declared.
    """

    ports_by_name: Dict[str, ECUPort] = {port.name: port for ecu in ecus for port in ecu.get_all_ecu_ports()}
    _validate_one_connection_per_bus(connections)
    _validate_port_on_one_bus(connections)
    for conn in connections:
        conn.bind(ports_by_name)
        _link_bus_definition(conn, bus_defs)
        _apply_bus_to_interfaces(conn)


def reset_bus_port_wiring(ecus: Sequence[ECU]) -> None:
    """
    Forget which connection each CAN, LIN, and FlexRay port was bound to, and the bus each interface got from it, before the topology binds them
    again.

    An incremental reload revalidates the root model around the unchanged ECUs, whose ports and interfaces still hold the previous wiring.
    """

    for port in _bus_ports(ecus):
        port._bus_connection = None
    for ecu in ecus:
        for controller in ecu.controllers:
            for interface in _bus_interfaces(controller):
                interface._bus_ref = None


def _bus_ports(ecus: Sequence[ECU]) -> List[CANPort | LINPort | FlexRayPort]:
    """Every CAN, LIN, and FlexRay port of *ecus*."""

    ports: List[CANPort | LINPort | FlexRayPort] = []
    for ecu in ecus:
        ports.extend(ecu.can_ports or [])
        ports.extend(ecu.lin_ports or [])
        ports.extend(ecu.flexray_ports or [])
    return ports


def _bus_interfaces(controller: Controller) -> List[CANInterface | LINMasterInterface | LINSlaveInterface | FlexRayInterface]:
    """Every CAN, LIN, and FlexRay interface of *controller*."""

    return [*(controller.can_interfaces or []), *(controller.lin_interfaces or []), *(controller.flexray_interfaces or [])]


def _validate_one_connection_per_bus(connections: Sequence[BusConnection]) -> None:
    """A bus is wired by one connection; a second one under the same ``id`` would split its ports."""

    seen: set[str] = set()
    for conn in connections:
        if conn.id in seen:
            raise err_major(
                "{kind} bus '{bus}' is wired by more than one connection in the system topology. List all its ports in one connection.",
                kind=conn.KIND,
                bus=conn.id,
                category=Category.UNIQUENESS,
                error_number="494",
            )
        seen.add(conn.id)


def _validate_port_on_one_bus(connections: Sequence[BusConnection]) -> None:
    """A port has one transceiver and so sits on one bus, and appears on it once."""

    seen: Dict[str, str] = {}
    for conn in connections:
        for node in conn.nodes:
            if node.ecu_port_name in seen:
                raise err_major(
                    "Port '{port}' is wired to {kind} bus '{first}' and again to '{second}'. A port sits on one bus, once.",
                    port=node.ecu_port_name,
                    kind=conn.KIND,
                    first=seen[node.ecu_port_name],
                    second=conn.id,
                    category=Category.UNIQUENESS,
                    error_number="493",
                )
            seen[node.ecu_port_name] = conn.id


def _link_bus_definition(conn: BusConnection, bus_defs: Optional[Mapping[str, CANBus | LINBus | FlexRayCluster]]) -> None:
    """Point the connection at the bus it names, raising when buses are declared but none has that name."""

    if bus_defs is None:
        conn._bus = None
        return
    bus = bus_defs.get(conn.id)
    if bus is None:
        raise err_major(
            "{kind} bus connection '{bus}' of the system topology names no {kind} bus. Declared buses: {known}",
            kind=conn.KIND,
            bus=conn.id,
            known=sorted(bus_defs),
            category=Category.REFERENCE,
            error_number="495",
        )
    conn._bus = bus


def _apply_bus_to_interfaces(conn: BusConnection) -> None:
    """Give the interface running on each wired port the bus the port is wired to, as its ``bus_ref``."""

    for node in conn.nodes:
        port = node.ecu_port
        interface = port._interface if port is not None else None
        if interface is not None:
            interface._bus_ref = conn.id


def warn_unwired_bus_ports(ecus: Sequence[ECU]) -> None:
    """
    Warn for every CAN, LIN, or FlexRay port that no connection of the system topology puts on a bus.

    The interface running on such a port is on no bus: its ``bus_ref`` stays ``None`` and the checks that need a bus skip it.

    Runs after :func:`bind_bus_connections`, and also when the workspace has no CAN or LIN topology at all, so a port that was never
    wired is reported either way.
    """

    unwired: Dict[str, List[str]] = {}
    for port in _bus_ports(ecus):
        if port._bus_connection is None:
            unwired.setdefault(port._ecu.name if port._ecu is not None else "?", []).append(port.name)
    if unwired:
        lines = [f"  {ecu}: {', '.join(repr(p) for p in ports)}" for ecu, ports in unwired.items()]
        # Built in full, like the unconnected Ethernet port warning: a warning's message is shown as written, not filled from its ctx.
        warn(
            "The following CAN/LIN/FlexRay ports are not wired to a bus in the system topology (topology/can_topology.flync.yaml, "
            "topology/lin_topology.flync.yaml, topology/flexray_topology.flync.yaml). An interface running on such a port is on no bus, "
            "so its frames are not checked:\n" + "\n".join(lines),
            category=Category.STRUCTURAL,
            error_number="497",
        )


# ---------------------------------------------------------------------------
# System-wide checks of the buses, run on the bound wiring
# ---------------------------------------------------------------------------


def validate_bus_connections(
    can_topology: Optional["CANTopology"],
    lin_topology: Optional["LINTopology"],
    can_defs: Optional[Mapping[str, CANBus]],
    lin_defs: Optional[Mapping[str, LINBus]],
) -> None:
    """
    Run the system-wide CAN and LIN bus checks on the bound wiring of the system topology.

    Parameters
    ----------
    can_topology, lin_topology : optional
        The CAN and LIN wiring, already bound to the ports of the ECUs; ``None`` when the workspace has none.
    can_defs, lin_defs : mapping or None
        ``{bus_name: bus}`` of the CAN and LIN buses declared under ``communication/channels/``, or ``None`` when none are declared.
    """

    can_connections = list(can_topology.connections) if can_topology is not None else []
    lin_connections = list(lin_topology.connections) if lin_topology is not None else []
    for can_conn in can_connections:
        _warn_bus_unverifiable(can_conn, can_defs)
        _validate_attachment_count(can_conn)
        _validate_can_port_speeds(can_conn)
    _warn_unused_buses(can_connections, can_defs, "CAN")
    for lin_conn in lin_connections:
        _warn_bus_unverifiable(lin_conn, lin_defs)
        _validate_lin_masters(lin_conn)
        _validate_lin_schedule_tables(lin_conn)
        _validate_lin_scheduled_frames(lin_conn)
        _validate_attachment_count(lin_conn)
        _validate_lin_port_speeds(lin_conn)
    _warn_unused_buses(lin_connections, lin_defs, "LIN")


def _attached(conn: BusConnection) -> List[BusNode]:
    """The nodes of *conn* whose port has an interface running on it: the nodes that actually talk on the bus."""

    return [node for node in conn.nodes if node.interface is not None]


def _node_name(node: BusNode) -> str:
    """``ecu/controller/interface`` of the interface on *node*'s port, for messages."""

    iface = node.interface
    return f"{node.ecu_name}/{node.controller_name}/{iface.name if iface is not None else '?'}"


def _warn_bus_unverifiable(conn: BusConnection, defs: Optional[Mapping[str, CANBus | LINBus | FlexRayCluster]]) -> None:
    """Warn that a wired bus cannot be checked against a declaration when the workspace declares no bus of its kind."""

    if conn.nodes and defs is None:
        warn(
            f"{conn.KIND} bus '{conn.id}' of the system topology cannot be verified: no {conn.KIND} bus definitions are loaded.",
            category=Category.REFERENCE,
            error_number="222",
        )


def _warn_unused_buses(connections: Sequence[BusConnection], defs: Optional[Mapping[str, CANBus | LINBus | FlexRayCluster]], kind: str) -> None:
    """Warn for every declared bus that no interface is attached to: no connection, or only ports without an interface."""

    if defs is None:
        return
    attached = {conn.id for conn in connections if _attached(conn)}
    for name in defs:
        if name not in attached:
            warn(
                f"{kind} bus '{name}' is defined but no ECU interface attaches to it.",
                category=Category.CONSISTENCY,
                error_number="226",
            )


def _validate_attachment_count(conn: BusConnection) -> None:
    """Warn when a wired bus has only a single attached node; the zero case is :func:`_warn_unused_buses`."""

    attached = _attached(conn)
    if len(attached) == 1 and attached[0].interface is not None:
        warn(
            f"{conn.KIND} bus '{conn.id}' has only a single attached node ({attached[0].interface.name}).",
            category=Category.CONSISTENCY,
            error_number="230",
        )


def _validate_lin_masters(conn: "LINBusConnection") -> None:
    """
    Validate LIN master cardinality on a single LIN bus.

    Raises ``err_major`` if more than one master interface is attached, and emits a warning if slave interfaces exist but no master is
    present (errors 223 and 224).
    """

    masters = [node for node in conn.nodes if node.role == "master"]
    if len(masters) > 1:
        raise err_major(
            f"LIN bus '{conn.id}' has {len(masters)} master interfaces ({[_node_name(node) for node in masters]}); exactly one is required.",
            category=Category.CONSISTENCY,
            error_number="223",
        )
    if not masters and conn.slaves:
        warn(
            f"LIN bus '{conn.id}' has slave interface(s) but no master interface.",
            category=Category.CONSISTENCY,
            error_number="224",
        )


def _validate_lin_schedule_tables(conn: "LINBusConnection") -> None:
    """
    Validate that a LIN bus declares a schedule table if and only if it has a master interface.

    Scheduling is the master's responsibility: a master needs at least one schedule table to schedule frames on, and a bus with slave(s) but
    no master has nothing to run a schedule table against. Skipped when the bus is not declared, and when no interface is attached to the
    bus at all: an unattached bus is merely unused (reported by :func:`_warn_unused_buses`), not a master/slave violation.

    Raises
    ------
    err_major
        If the bus has a master but no schedule table (error 315), or a schedule table but slave(s) and no master (error 316).
    """

    if conn._bus is None or not _attached(conn):
        return
    has_master = conn.master is not None
    has_schedule_tables = bool(conn._bus.schedule_tables)
    if has_master and not has_schedule_tables:
        raise err_major(
            f"LIN bus '{conn.id}' has a master interface but declares no schedule table; the master needs "
            "at least one schedule table to schedule frames on.",
            category=Category.CONSISTENCY,
            error_number="315",
        )
    if has_schedule_tables and not has_master and conn.slaves:
        raise err_major(
            f"LIN bus '{conn.id}' declares schedule table(s) but has no master interface attached; scheduling is handled by the LIN Master only.",
            category=Category.CONSISTENCY,
            error_number="316",
        )


def _validate_lin_scheduled_frames(conn: "LINBusConnection") -> None:
    """
    Validate that every frame a LIN node sends or receives appears in at least one schedule table of its bus.

    The master issues the header of every transmission, so a frame that no schedule table contains is never transmitted: the node listing
    it in its ``sender_frames`` or ``receiver_frames`` would publish or wait for a response that never happens. The frame must be in *any*
    table of the bus; which table runs when is not checked here. Frames no node references are out of scope. Skipped when the bus is not
    declared, when it declares no schedule table (reported by :func:`_validate_lin_schedule_tables`), and when a frame reference does not
    resolve (reported by the interface reference pass).

    Raises
    ------
    err_major
        If a node sends or receives a frame that appears in none of the bus's schedule tables (error 490).
    """

    if conn._bus is None:
        return
    scheduled: set[str] = {entry.frame_name for table in conn._bus.schedule_tables for entry in table.entries}
    if not scheduled:
        return
    names_by_id = {frame.lin_id: frame.name for frame in conn._bus.frames}
    for node in conn.nodes:
        iface = node.interface
        if not isinstance(iface, (LINMasterInterface, LINSlaveInterface)):
            continue
        for field_name, refs in (("sender_frames", iface.sender_frames), ("receiver_frames", iface.receiver_frames)):
            for ref in refs:
                frame_name = names_by_id.get(ref.frame_ref)
                if frame_name is None or frame_name in scheduled:
                    continue
                raise err_major(
                    "LIN bus '{bus}': {field} of {node} references frame '{frame}' (id={id}), which appears in none of "
                    "the bus's schedule tables. The LIN master issues a header only for scheduled frames.",
                    bus=conn.id,
                    field=field_name,
                    node=_node_name(node),
                    frame=frame_name,
                    id=ref.frame_ref,
                    category=Category.CONSISTENCY,
                    error_number="490",
                )


def _validate_can_port_speeds(conn: "CANBusConnection") -> None:
    """
    Validate that every wired CAN port can run the bus.

    On a bus with ``fd_enabled`` a port needs a CAN FD transceiver whose ``max_baud_rate`` covers the bus's ``fd_baud_rate``; on any other
    bus its ``max_baud_rate`` must cover ``baud_rate``. Skipped for a bus that is not declared.

    Raises
    ------
    err_major
        If a port cannot run the bus: a classic CAN port on a CAN FD bus, or a transceiver slower than the bus (errors 441 and 438).
    """

    bus = conn._bus
    if bus is None:
        return
    fd_bus = bus.fd_enabled and bus.fd_baud_rate is not None
    bus_rate = bus.fd_baud_rate if fd_bus and bus.fd_baud_rate is not None else bus.baud_rate
    for node in conn.nodes:
        port = node.ecu_port
        if not isinstance(port, CANPort):
            continue
        if fd_bus and not port.is_fd_capable:
            raise err_major(
                "CAN port '{port}' of ECU '{ecu}' is a classic CAN port (transceiver type '{type}') but CAN bus '{bus}' has CAN FD enabled.",
                port=port.name,
                ecu=node.ecu_name,
                type=port.transceiver.type,
                bus=conn.id,
                category=Category.COMPATIBILITY,
                error_number="441",
            )
        if port.transceiver.max_baud_rate < bus_rate:
            raise err_major(
                "CAN port '{port}' of ECU '{ecu}' supports at most {max_rate} bit/s but CAN bus '{bus}' runs at {bus_rate} bit/s.",
                port=port.name,
                ecu=node.ecu_name,
                max_rate=port.transceiver.max_baud_rate,
                bus=conn.id,
                bus_rate=bus_rate,
                category=Category.COMPATIBILITY,
                error_number="498",
            )


def _validate_lin_port_speeds(conn: "LINBusConnection") -> None:
    """
    Validate that no wired LIN port's transceiver is slower than the bus. Skipped for a bus that is not declared.

    Raises
    ------
    err_major
        If a port's transceiver ``max_baud_rate`` is below the bus ``baud_rate`` (error 439).
    """

    bus = conn._bus
    if bus is None:
        return
    for node in conn.nodes:
        port = node.ecu_port
        if not isinstance(port, LINPort):
            continue
        if port.transceiver.max_baud_rate < bus.baud_rate:
            raise err_major(
                "LIN port '{port}' of ECU '{ecu}' supports at most {max_rate} bit/s but LIN bus '{bus}' runs at {bus_rate} bit/s.",
                port=port.name,
                ecu=node.ecu_name,
                max_rate=port.transceiver.max_baud_rate,
                bus=conn.id,
                bus_rate=bus.baud_rate,
                category=Category.COMPATIBILITY,
                error_number="439",
            )
