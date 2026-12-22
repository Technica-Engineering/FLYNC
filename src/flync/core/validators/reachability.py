"""Workspace-level L2/L3 endpoint reachability validators for PDU, SOME/IP, and AVTP multicast deployments."""

from __future__ import annotations

from collections import deque
from dataclasses import dataclass
from ipaddress import IPv4Address, IPv4Network, IPv6Address, IPv6Network
from typing import TYPE_CHECKING, Literal

from flync.core.datatypes.ipaddress import IPv4AddressEntry, IPv6AddressEntry
from flync.core.utils.exceptions import Category, warn
from flync.core.utils.multicast.multicast_paths import compute_path
from flync.model.flync_4_ecu.controller import EthernetInterface
from flync.model.flync_4_ecu.ethernet_port import EthernetPort
from flync.model.flync_4_ecu.switch_port import SwitchPort
from flync.model.flync_4_signal.forwarder import EthSocketEgress, PDUForwarder
from flync.model.flync_4_signal.pdu_deployment import PDUReceiver, PDUSender
from flync.model.flync_4_someip import SOMEIPServiceConsumer, SOMEIPServiceProvider

if TYPE_CHECKING:
    from pydantic.networks import IPvAnyAddress

    from flync.core.utils.base_utils import NetworkComponent
    from flync.model.flync_4_ecu.controller import (
        ComputeNode,
        Controller,
        VirtualControllerInterface,
    )
    from flync.model.flync_4_ecu.router import RouteEntry
    from flync.model.flync_4_ecu.sockets import Socket
    from flync.model.flync_model import FLYNCModel


@dataclass(frozen=True)
class EndpointInfo:
    """Represents a deployed socket endpoint bound to an Ethernet interface and VLAN."""

    ecu_name: str
    controller_name: str
    interface: EthernetInterface
    vlan_id: int | None
    socket: Socket
    ip_address: IPvAnyAddress
    is_multicast: bool


@dataclass(frozen=True)
class ReachabilityResult:
    """Outcome of an L2/L3 reachability check between two endpoints."""

    reachable: bool
    via: Literal["local", "l2", "l3", "none"]
    reason: str | None = None


def _route_network(route: RouteEntry) -> IPv4Network | IPv6Network:
    """Convert a :class:`RouteEntry` destination into an ``ipaddress`` network."""
    dest = route.destination
    if isinstance(dest, IPv4AddressEntry):
        return IPv4Network(f"{dest.address}/{dest.ipv4netmask}", strict=False)
    if isinstance(dest, IPv6AddressEntry):
        return IPv6Network(f"{dest.address}/{dest.ipv6prefix}", strict=False)
    raise TypeError(f"Unsupported route destination type: {type(dest)!r}")


def _ip_in_network(ip: IPvAnyAddress, net: IPv4Network | IPv6Network) -> bool:
    """Return ``True`` if *ip* belongs to *net* with matching address family."""
    if isinstance(ip, IPv4Address) and isinstance(net, IPv4Network):
        return ip in net
    if isinstance(ip, IPv6Address) and isinstance(net, IPv6Network):
        return ip in net
    return False


class ReachabilityResolver:
    """
    Cached L2 (same-VLAN) and L3 (static ``RouteEntry``) reachability resolver for a :class:`FLYNCModel`.

    L2 traversal delegates directly to :func:`flync.core.utils.multicast.multicast_paths.compute_path` so
    VLAN membership and internal/external topology semantics match the rest of FLYNC.
    """

    def __init__(self, model: FLYNCModel) -> None:
        self._model = model
        self._l2_cache: dict[tuple[int, int | None], frozenset[int]] = {}
        self._ip_to_endpoints: dict[IPv4Address | IPv6Address, list[tuple[EthernetInterface, int | None]]] = {}
        self._vci_lookup: dict[tuple[int, str], VirtualControllerInterface] = {}
        self._ctrl_ifaces: dict[int, list[EthernetInterface]] = {}
        self._switch_port_siblings: dict[int, list[SwitchPort]] = {}
        self._build_indexes()

    def _build_indexes(self) -> None:
        for ecu in self._model.ecus:
            for switch in ecu.switches or []:
                ports = [p for p in (switch.ports or []) if p is not None]
                for p in ports:
                    self._switch_port_siblings[id(p)] = [other for other in ports if other is not p]

            for iface in ecu.get_all_interfaces():
                ctrl = iface._controller
                if ctrl is not None:
                    self._ctrl_ifaces.setdefault(id(ctrl), []).append(iface)

                for vci in iface.interface_config.virtual_interfaces or []:
                    self._vci_lookup[(id(iface), vci.name)] = vci
                    for addr_ep in vci.addresses or []:
                        self._ip_to_endpoints.setdefault(addr_ep.address, []).append((iface, vci.vlanid))

    def is_l2_reachable(
        self,
        src_iface: EthernetInterface,
        dst_iface: EthernetInterface,
        vlan: int | None,
    ) -> bool:
        """Return ``True`` if *dst_iface* is L2-reachable from *src_iface* within *vlan*."""
        if src_iface is dst_iface:
            return True
        if src_iface._controller is not None and src_iface._controller is dst_iface._controller:
            return src_iface.is_part_of_vlan(vlan) and dst_iface.is_part_of_vlan(vlan)

        key = (id(src_iface), vlan)
        reachable_ids = self._l2_cache.get(key)
        if reachable_ids is None:
            comps, _ = compute_path(vlan, src_iface)
            reachable_ids = frozenset(id(c) for c in comps)
            self._l2_cache[key] = reachable_ids
        return id(dst_iface) in reachable_ids

    def _matching_routes(
        self,
        ifaces: list[EthernetInterface],
        dst_ip: IPvAnyAddress,
    ) -> list[tuple[int, EthernetInterface, RouteEntry]]:
        """Return ``(prefixlen, iface, route)`` matches sorted by longest prefix first."""
        matches: list[tuple[int, EthernetInterface, RouteEntry]] = []
        for iface in ifaces:
            for route in iface.interface_config.routing_table or []:
                net = _route_network(route)
                if _ip_in_network(dst_ip, net):
                    matches.append((net.prefixlen, iface, route))
        matches.sort(key=lambda item: item[0], reverse=True)
        return matches

    def is_l3_reachable(
        self,
        src_iface: EthernetInterface,
        dst_iface: EthernetInterface,
        dst_vlan: int | None,
        dst_ip: IPvAnyAddress,
        *,
        max_hops: int = 16,
    ) -> bool:
        """Return ``True`` if *dst_ip* on *(dst_iface, dst_vlan)* is reachable from *src_iface* via ``RouteEntry`` hops."""
        if dst_ip.is_multicast:
            return False

        src_ctrl = src_iface._controller
        dst_ctrl = dst_iface._controller
        if src_ctrl is None:
            return False

        visited_ctrls: set[int] = {id(src_ctrl)}
        # Queue items: (hop_count, candidate_ifaces_for_routing)
        queue: deque[tuple[int, list[EthernetInterface]]] = deque([(0, self._ctrl_ifaces.get(id(src_ctrl), [src_iface]))])

        while queue:
            hops, cur_ifaces = queue.popleft()
            if hops >= max_hops:
                continue

            for _prefixlen, egress_iface, route in self._matching_routes(cur_ifaces, dst_ip):
                egress_vci = self._vci_lookup.get((id(egress_iface), route.egress_interface))
                if egress_vci is None:
                    continue
                egress_vlan = egress_vci.vlanid

                # Direct delivery if the egress VLAN matches the destination VLAN.
                if egress_vlan == dst_vlan and self.is_l2_reachable(egress_iface, dst_iface, egress_vlan):
                    return True

                # Next-hop gateway lookup.
                for gw_iface, gw_vlan in self._ip_to_endpoints.get(route.default_gateway, []):
                    if gw_vlan != egress_vlan:
                        continue
                    if not self.is_l2_reachable(egress_iface, gw_iface, egress_vlan):
                        continue

                    gw_ctrl = gw_iface._controller
                    if gw_ctrl is None:
                        continue
                    if gw_ctrl is dst_ctrl:
                        return True

                    # Check if the gateway controller directly connects to dst_vlan and reaches dst_iface.
                    gw_ifaces = self._ctrl_ifaces.get(id(gw_ctrl), [gw_iface])
                    for candidate in gw_ifaces:
                        if candidate.is_part_of_vlan(dst_vlan) and self.is_l2_reachable(candidate, dst_iface, dst_vlan):
                            return True

                    if id(gw_ctrl) not in visited_ctrls:
                        visited_ctrls.add(id(gw_ctrl))
                        queue.append((hops + 1, gw_ifaces))

        return False

    def diagnose_l2_failure(
        self,
        src_iface: EthernetInterface,
        dst_iface: EthernetInterface,
        vlan: int | None,
    ) -> str:
        """
        Run a VLAN-unconstrained physical BFS from *src_iface* to *dst_iface* to explain why L2 failed.
        """
        if not src_iface.is_part_of_vlan(vlan):
            return f"source interface '{src_iface.name}' is not a member of VLAN {vlan}"
        if not dst_iface.is_part_of_vlan(vlan):
            return f"target interface '{dst_iface.name}' is not a member of VLAN {vlan}"

        visited: set[int] = {id(src_iface)}
        parent: dict[int, tuple[NetworkComponent, NetworkComponent | None]] = {id(src_iface): (src_iface, None)}
        queue: deque[NetworkComponent] = deque([src_iface])
        found = False

        while queue:
            comp = queue.popleft()
            if comp is dst_iface:
                found = True
                break

            neighbors: list[NetworkComponent] = []
            if isinstance(comp, EthernetInterface):
                neighbors.extend(comp.connected_component)
                neighbors.extend(comp.get_other_interfaces())
            elif isinstance(comp, EthernetPort):
                neighbors.extend(comp.connected_components)
            elif isinstance(comp, SwitchPort):
                if comp.connected_component is not None:
                    neighbors.append(comp.connected_component)
                neighbors.extend(self._switch_port_siblings.get(id(comp), []))

            for nxt in neighbors:
                if nxt is not None and id(nxt) not in visited:
                    visited.add(id(nxt))
                    parent[id(nxt)] = (nxt, comp)
                    queue.append(nxt)

        if not found:
            return f"no physical network path connects '{src_iface.name}' and '{dst_iface.name}'"

        # Reconstruct path and identify the first component(s) blocking this VLAN.
        path: list[NetworkComponent] = []
        cur: NetworkComponent | None = dst_iface
        while cur is not None:
            path.append(cur)
            cur = parent[id(cur)][1]
        path.reverse()

        blocking: list[str] = []
        for comp in path:
            if isinstance(comp, SwitchPort) and not comp.is_part_of_vlan(vlan):
                blocking.append(f"switch port '{comp.name}'")
            elif isinstance(comp, EthernetInterface) and not comp.is_part_of_vlan(vlan):
                blocking.append(f"interface '{comp.name}'")

        if blocking:
            joined = ", ".join(blocking)
            return f"{joined} not in VLAN {vlan}"
        return f"VLAN {vlan} forwarding is blocked along the switch path between '{src_iface.name}' and '{dst_iface.name}'"

    def check_reachable(self, src: EndpointInfo, dst: EndpointInfo) -> ReachabilityResult:
        """Check whether *src* can reach *dst* locally, over L2 (same VLAN), or over L3 (``RouteEntry``)."""
        if src.interface is dst.interface and src.vlan_id == dst.vlan_id:
            return ReachabilityResult(reachable=True, via="local")

        if src.vlan_id == dst.vlan_id:
            if self.is_l2_reachable(src.interface, dst.interface, src.vlan_id):
                return ReachabilityResult(reachable=True, via="l2")
            if not dst.is_multicast and self.is_l3_reachable(src.interface, dst.interface, dst.vlan_id, dst.ip_address):
                return ReachabilityResult(reachable=True, via="l3")
            reason = self.diagnose_l2_failure(src.interface, dst.interface, src.vlan_id)
            return ReachabilityResult(reachable=False, via="none", reason=reason)

        if not dst.is_multicast and self.is_l3_reachable(src.interface, dst.interface, dst.vlan_id, dst.ip_address):
            return ReachabilityResult(reachable=True, via="l3")

        if dst.is_multicast:
            reason = f"multicast endpoints are on different VLANs (VLAN {src.vlan_id} vs VLAN {dst.vlan_id}) " f"with no forwarder bridging them"
        else:
            reason = f"endpoints are on different VLANs (VLAN {src.vlan_id} vs VLAN {dst.vlan_id}) with no valid L3 route"
        return ReachabilityResult(reachable=False, via="none", reason=reason)


def _iter_socket_endpoints(model: FLYNCModel) -> list[EndpointInfo]:
    """Collect every deployed socket endpoint across all ECUs, controllers, and compute nodes."""
    endpoints: list[EndpointInfo] = []
    for ecu in model.ecus:
        for iface in ecu.get_all_interfaces():
            ctrl: Controller | ComputeNode | None = iface._controller
            ctrl_name = ctrl.name if ctrl is not None else "<unknown>"
            for container in iface.sockets or []:
                for sock in container.sockets or []:
                    endpoints.append(
                        EndpointInfo(
                            ecu_name=ecu.name,
                            controller_name=ctrl_name,
                            interface=iface,
                            vlan_id=container.vlan_id,
                            socket=sock,
                            ip_address=sock.endpoint_address,
                            is_multicast=sock.endpoint_type == "multicast",
                        )
                    )
    return endpoints


def validate_pdu_reachability(all_endpoints: list[EndpointInfo], resolver: ReachabilityResolver) -> None:
    """Warn when a deployed ``PDUReceiver`` cannot be reached from any ``PDUSender`` (or ``PDUForwarder``)."""
    socket_by_key: dict[tuple[str, str], EndpointInfo] = {(ep.ecu_name, ep.socket.name): ep for ep in all_endpoints}
    socket_by_name: dict[str, list[EndpointInfo]] = {}
    for ep in all_endpoints:
        socket_by_name.setdefault(ep.socket.name, []).append(ep)

    senders_by_pdu: dict[str, list[EndpointInfo]] = {}
    receivers_by_pdu: dict[str, list[EndpointInfo]] = {}
    forwarders_by_pdu: dict[str, list[tuple[EndpointInfo, PDUForwarder]]] = {}

    for ep in all_endpoints:
        for dep_union in ep.socket.deployments or []:
            dep = dep_union.root
            if isinstance(dep, PDUSender):
                senders_by_pdu.setdefault(dep.pdu_ref, []).append(ep)
            elif isinstance(dep, PDUReceiver):
                receivers_by_pdu.setdefault(dep.pdu_ref, []).append(ep)
            elif isinstance(dep, PDUForwarder):
                forwarders_by_pdu.setdefault(dep.pdu_ref, []).append((ep, dep))

    for pdu_ref, receivers in receivers_by_pdu.items():
        all_senders = senders_by_pdu.get(pdu_ref)
        if not all_senders:
            continue

        forwarders = forwarders_by_pdu.get(pdu_ref, [])

        # Exclude sockets that act solely as PDUForwarder egress relays for this PDU
        # so origin-VLAN receivers do not trigger false warnings against relay hops.
        relay_targets: set[tuple[str, str]] = set()
        for fwd_ep, fwd_dep in forwarders:
            for egress_union in fwd_dep.egresses or []:
                egress = egress_union.root
                if isinstance(egress, EthSocketEgress):
                    target_ep = socket_by_key.get((fwd_ep.ecu_name, egress.socket_ref))
                    if target_ep is not None:
                        relay_targets.add((target_ep.ecu_name, target_ep.socket.name))
                    else:
                        for candidate in socket_by_name.get(egress.socket_ref, []):
                            relay_targets.add((candidate.ecu_name, candidate.socket.name))

        origin_senders = [s for s in all_senders if (s.ecu_name, s.socket.name) not in relay_targets]
        senders = origin_senders if origin_senders else all_senders

        # For each sender, compute the set of effective source endpoints reachable through
        # any chain of PDUForwarder -> EthSocketEgress hops.
        effective_by_sender: list[tuple[EndpointInfo, list[EndpointInfo]]] = []
        for sender in senders:
            sources: list[EndpointInfo] = [sender]
            if forwarders:
                expanded = True
                used_forwarders: set[int] = set()
                while expanded:
                    expanded = False
                    for idx, (fwd_ep, fwd_dep) in enumerate(forwarders):
                        if idx in used_forwarders:
                            continue
                        if any(resolver.check_reachable(s, fwd_ep).reachable for s in sources):
                            used_forwarders.add(idx)
                            for egress_union in fwd_dep.egresses or []:
                                egress = egress_union.root
                                if isinstance(egress, EthSocketEgress):
                                    target_ep = socket_by_key.get((fwd_ep.ecu_name, egress.socket_ref))
                                    if target_ep is not None:
                                        sources.append(target_ep)
                                        expanded = True
                                    else:
                                        for candidate in socket_by_name.get(egress.socket_ref, []):
                                            sources.append(candidate)
                                            expanded = True
            effective_by_sender.append((sender, sources))

        for rx in receivers:
            unreachable_senders: list[EndpointInfo] = []
            reasons: list[str] = []
            for sender, sources in effective_by_sender:
                first_reason: str | None = None
                reached = False
                for s in sources:
                    res = resolver.check_reachable(s, rx)
                    if res.reachable:
                        reached = True
                        break
                    if s is sender and first_reason is None:
                        first_reason = res.reason
                if reached:
                    continue
                unreachable_senders.append(sender)
                if first_reason and first_reason not in reasons:
                    reasons.append(first_reason)

            if unreachable_senders:
                tx_desc = ", ".join(f"{s.ecu_name}/{s.socket.name} (VLAN {s.vlan_id})" for s in unreachable_senders)
                reason_str = "; ".join(reasons) if reasons else "no valid L2/L3 path"
                warn(
                    f"PDU '{pdu_ref}' receiver on ECU '{rx.ecu_name}' socket '{rx.socket.name}' "
                    f"(VLAN {rx.vlan_id}) is not reachable from sender(s) [{tx_desc}]: {reason_str}",
                    category=Category.CONSISTENCY,
                    error_number="567",
                )


def validate_someip_reachability(all_endpoints: list[EndpointInfo], resolver: ReachabilityResolver) -> None:
    """Warn when a deployed ``SOMEIPServiceConsumer`` cannot reach any matching ``SOMEIPServiceProvider``."""

    providers_by_key: dict[tuple[int, int, int], list[tuple[EndpointInfo, SOMEIPServiceProvider]]] = {}
    consumers: list[tuple[EndpointInfo, SOMEIPServiceConsumer]] = []

    for ep in all_endpoints:
        for dep_union in ep.socket.deployments or []:
            dep = dep_union.root
            if isinstance(dep, SOMEIPServiceProvider):
                key = (dep.service, dep.major_version, dep.instance_id)
                providers_by_key.setdefault(key, []).append((ep, dep))
            elif isinstance(dep, SOMEIPServiceConsumer):
                consumers.append((ep, dep))

    for consumer_ep, consumer_dep in consumers:
        key = (consumer_dep.service, consumer_dep.major_version, consumer_dep.instance_id)
        providers = providers_by_key.get(key)
        if not providers:
            continue

        best_reason: str | None = None
        reached = False
        for provider_ep, _provider_dep in providers:
            res = resolver.check_reachable(consumer_ep, provider_ep)
            if res.reachable:
                reached = True
                break
            if best_reason is None:
                best_reason = res.reason

        if not reached:
            svc = consumer_dep._service_ref
            svc_label = (
                f"{svc.name} ({svc.id:#06x} v{consumer_dep.major_version} inst {consumer_dep.instance_id})"
                if svc is not None
                else f"{consumer_dep.service:#06x} v{consumer_dep.major_version} inst {consumer_dep.instance_id}"
            )
            prov_desc = ", ".join(f"{p.ecu_name}/{p.socket.name} (VLAN {p.vlan_id})" for p, _ in providers)
            warn(
                f"SOME/IP consumer for service {svc_label} on ECU '{consumer_ep.ecu_name}' "
                f"socket '{consumer_ep.socket.name}' (VLAN {consumer_ep.vlan_id}) cannot reach "
                f"provider(s) [{prov_desc}]: {best_reason}",
                category=Category.CONSISTENCY,
                error_number="568",
            )


def validate_avtp_multicast_forwarding(model: FLYNCModel) -> None:
    """Warn when an ``AVTPMulticastEndpoint`` transmits to multicast MAC(s) with no switch VLAN forwarding entry."""
    forwarded_by_vlan: set[tuple[int, str]] = set()
    forwarded_any_vlan: set[str] = set()
    has_any_switch = False

    for ecu in model.ecus or []:
        ecu_switches = list(getattr(ecu, "switches", None) or [])
        for ctrl in ecu.controllers or []:
            ecu_switches.extend(getattr(ctrl, "switches", None) or [])
        for sw in ecu_switches:
            has_any_switch = True
            sc = getattr(sw, "switch_config", None)
            for vl in getattr(sc, "vlans", None) or []:
                for mg in getattr(vl, "multicast", None) or []:
                    addr = str(mg.address).strip().lower()
                    forwarded_by_vlan.add((vl.id, addr))
                    forwarded_any_vlan.add(addr)

    if not has_any_switch:
        return

    for ecu in model.ecus or []:
        mce = getattr(ecu, "mac_multicast_endpoints", None)
        for ep_union in getattr(mce, "endpoints", None) or []:
            ep = getattr(ep_union, "root", ep_union)
            missing: list[str] = []
            for tx_mac in getattr(ep, "multicast_tx", None) or []:
                raw = str(tx_mac).strip()
                norm = raw.lower()
                found = (ep.vlan_id, norm) in forwarded_by_vlan if ep.vlan_id is not None else norm in forwarded_any_vlan
                if not found:
                    missing.append(raw)
            if missing:
                vlan_desc = f"VLAN {ep.vlan_id}" if ep.vlan_id is not None else "untagged/any VLAN"
                warn(
                    f"AVTP endpoint '{ep.name}' on ECU '{ecu.name}' transmits multicast MAC(s) "
                    f"[{', '.join(missing)}] on {vlan_desc} with no matching switch VLAN multicast forwarding entry",
                    category=Category.CONSISTENCY,
                    error_number="570",
                )


def validate_endpoint_reachability(model: FLYNCModel) -> None:
    """Run L2/L3 reachability checks for PDU, SOME/IP, and AVTP multicast deployments."""
    resolver = ReachabilityResolver(model)
    all_endpoints = _iter_socket_endpoints(model)
    validate_pdu_reachability(all_endpoints, resolver)
    validate_someip_reachability(all_endpoints, resolver)
    validate_avtp_multicast_forwarding(model)
