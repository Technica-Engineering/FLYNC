"""
Define and validate ECU connections
within the system.
"""

from collections.abc import Mapping
from typing import Annotated, Collection, List, Literal, Optional

from pydantic import Field, model_serializer, model_validator

from flync.core.annotations.external import External, OutputStrategy
from flync.core.annotations.reference import Reference
from flync.core.base_models import FLYNCBaseModel
from flync.core.utils.exceptions import Category, err_major, warn
from flync.core.validators.connection_compatibility import (
    validate_cbs_idleslopes_fit_portspeed,
    validate_gptp,
    validate_macsec,
    validate_optional_mii_config_compatibility,
    validate_switch_port_mdi_speed,
)
from flync.model.flync_4_ecu.phy import BASET1S
from flync.model.flync_4_ecu.port import ECUPort
from flync.model.flync_4_ecu.switch import Switch, SwitchPort
from flync.model.flync_4_topology.bus_topology import CANBusTopology, LINBusTopology
from flync.model.flync_4_topology.ethernet_multidrop import EthernetMultidropConnection


class EthernetPointToPointConnection(FLYNCBaseModel):
    """
    Represents a connection between two ECU (Electronic Control Unit)
    ports.

    This model captures a directed or undirected link between two
    named ports on separate ECUs.

    Parameters
    ----------
    type : Literal["ecu_port_to_ecu_port"]
        The type of the connection.
        Defaults to "ecu_port_to_ecu_port" for schema identification.

    id : str
        A unique identifier for the external connection.

    ecu1_port_name : str
        The name of the first ECU port (alias: "ecu1_port").

    ecu2_port_name : str
        The name of the second ECU port (alias: "ecu2_port").

    Private Attributes
    ------------------
    _ecu1_port : :class:`~flync.model.flync_4_ecu.port.ECUPort`
        Runtime reference to the first ECUPort object.

    _ecu2_port : :class:`~flync.model.flync_4_ecu.port.ECUPort`
        Runtime reference to the second ECUPort object.
    """

    type: Literal["ecu_port_to_ecu_port"] = Field(default="ecu_port_to_ecu_port")
    id: str = Field(min_length=1)
    ecu1_port_name: Annotated[str, Reference(source="_ecu1_port")] = Field(alias="ecu1_port")
    ecu2_port_name: Annotated[str, Reference(source="_ecu2_port")] = Field(alias="ecu2_port")

    _ecu1_port: Optional[ECUPort] = None
    _ecu2_port: Optional[ECUPort] = None

    @property
    def ecu1_port(self) -> Optional[ECUPort]:
        return self._ecu1_port

    @property
    def ecu2_port(self) -> Optional[ECUPort]:
        return self._ecu2_port

    @model_serializer
    def serialize(self) -> dict[str, str]:
        return {
            "type": self.type,
            "id": self.id,
            "ecu1_port": self.ecu1_port_name,
            "ecu2_port": self.ecu2_port_name,
        }

    def bind(self, ports_by_name: Mapping[str, ECUPort]) -> None:
        """Resolve port references and run all MDI/MACsec/gPTP compatibility checks."""
        port1 = ports_by_name.get(self.ecu1_port_name)
        if port1 is None:
            raise err_major(
                f"ECU port name {self.ecu1_port_name} in connection {self.id} of system topology does not exist",
                category=Category.REFERENCE,
                error_number="142",
            )
        port2 = ports_by_name.get(self.ecu2_port_name)
        if port2 is None:
            raise err_major(
                f"ECU port name {self.ecu2_port_name} in connection {self.id} of system topology does not exist",
                category=Category.REFERENCE,
                error_number="143",
            )

        self._ecu1_port = port1
        self._ecu2_port = port2

        # Add connected component to each other
        port1._connected_components.append(port2)
        port2._connected_components.append(port1)

        label1, label2 = port1.qualified_name, port2.qualified_name
        mdi_ecu1_port = port1.mdi_config
        mdi_ecu2_port = port2.mdi_config

        if not mdi_ecu1_port or not mdi_ecu2_port:
            raise err_major(
                f"One or both ports missing MDI config: {label1}, {label2}",
                category=Category.COMPATIBILITY,
                error_number="144",
            )
        if mdi_ecu1_port.mode != mdi_ecu2_port.mode:
            raise err_major(
                f"Incompatible MDI Mode: {label1} ({mdi_ecu1_port.mode}) ↔ {label2} ({mdi_ecu2_port.mode})",
                category=Category.COMPATIBILITY,
                error_number="145",
            )
        if mdi_ecu1_port.speed != mdi_ecu2_port.speed:
            raise err_major(
                f"Incompatible MDI Speed: {label1} ({mdi_ecu1_port.speed}) ↔ {label2} ({mdi_ecu2_port.speed})",
                category=Category.COMPATIBILITY,
                error_number="146",
            )
        if mdi_ecu1_port.duplex != mdi_ecu2_port.duplex:
            raise err_major(
                f"Incompatible MDI Duplex Mode: {label1} ({mdi_ecu1_port.duplex}) ↔ {label2} ({mdi_ecu2_port.duplex})",
                category=Category.COMPATIBILITY,
                error_number="147",
            )
        # BASET1S has no role
        if not isinstance(mdi_ecu1_port, BASET1S) and mdi_ecu1_port.role == mdi_ecu2_port.role:
            raise err_major(
                f"Incompatible MDI Roles: {label1} ({mdi_ecu1_port.role}) ↔ {label2} ({mdi_ecu2_port.role})",
                category=Category.COMPATIBILITY,
                error_number="148",
            )
        if mdi_ecu1_port.autonegotiation != mdi_ecu2_port.autonegotiation:
            raise err_major(
                f"Incompatible MDI Autonegotiation: "
                f"{label1} "
                f"({mdi_ecu1_port.autonegotiation}) ↔ "
                f"{label2} "
                f"({mdi_ecu2_port.autonegotiation})",
                category=Category.COMPATIBILITY,
                error_number="149",
            )
        comp1 = port1.get_internal_connected_component()
        comp2 = port2.get_internal_connected_component()
        validate_macsec(comp1, comp2, self.id)
        validate_gptp(comp1, comp2, self.id)


class ECUPortToSwitchPortConnection(FLYNCBaseModel):
    """
    Represents the physical link between an ECU port and a switch port.

    This is the system-level counterpart of AUTOSAR's ``COUPLING-PORT-CONNECTION``: the cable one ECU controller
    port runs to a switch port.  The switch may be standalone or owned by an ECU; switch names are unique across
    the system, so the switch name alone identifies the owner.

    Parameters
    ----------
    type : Literal["ecu_port_to_switch_port"]
        The type of the connection.

    id : str
        A unique identifier for the connection.

    ecu_port_name : str
        The name of the ECU port (alias: ``ecu_port``).

    switch_name : str
        The name of the switch that owns the far end (alias: ``switch``).

    switch_port_name : str
        The name of the port on that switch (alias: ``switch_port``).

    Private Attributes
    ------------------
    _ecu_port : :class:`~flync.model.flync_4_ecu.port.ECUPort`
        Runtime reference to the ECU port.

    _switch : :class:`~flync.model.flync_4_ecu.switch.Switch`
        Runtime reference to the switch.

    _switch_port : :class:`~flync.model.flync_4_ecu.switch.SwitchPort`
        Runtime reference to the switch port.
    """

    type: Literal["ecu_port_to_switch_port"] = Field(default="ecu_port_to_switch_port")
    id: str = Field(min_length=1)
    ecu_port_name: Annotated[str, Reference(source="_ecu_port")] = Field(alias="ecu_port")
    switch_name: Annotated[str, Reference(source="_switch")] = Field(alias="switch")
    switch_port_name: Annotated[str, Reference(source="_switch_port")] = Field(alias="switch_port")

    _ecu_port: Optional[ECUPort] = None
    _switch: Optional[Switch] = None
    _switch_port: Optional[SwitchPort] = None

    @property
    def ecu_port(self) -> Optional[ECUPort]:
        return self._ecu_port

    @property
    def switch(self) -> Optional[Switch]:
        return self._switch

    @property
    def switch_port(self) -> Optional[SwitchPort]:
        return self._switch_port

    @model_serializer
    def serialize(self) -> dict[str, str]:
        return {
            "type": self.type,
            "id": self.id,
            "ecu_port": self.ecu_port_name,
            "switch": self.switch_name,
            "switch_port": self.switch_port_name,
        }

    def bind(self, ports_by_name: Mapping[str, ECUPort], switches_by_name: Mapping[str, Switch]) -> None:
        """Resolve both ends and check that the cable ends fit each other."""
        port = _resolve_ecu_port(ports_by_name, self.ecu_port_name, self.id)
        switch = _resolve_switch(switches_by_name, self.switch_name, self.id)
        switch_port = _resolve_switch_port(switch, self.switch_port_name, self.id)

        self._ecu_port = port
        self._switch = switch
        self._switch_port = switch_port

        validate_optional_mii_config_compatibility(port, switch_port, self.id)
        # Both ends of the cable carry the same PHY.  A switch port has no PHY of its own in FLYNC, so it takes the
        # one the ECU port declares, exactly as an internal ECU port ↔ switch port link does.
        if switch_port.mdi_config is None and port.mdi_config is not None:
            switch_port.copy_mdi_config_to_switch(port.mdi_config)
        validate_switch_port_mdi_speed(switch_port)
        if port.mdi_config is not None and switch_port.traffic_classes:
            validate_cbs_idleslopes_fit_portspeed(switch_port.traffic_classes, port.mdi_config.speed)


class SwitchPortToSwitchPortConnection(FLYNCBaseModel):
    """
    Represents the physical link between two switch ports.

    Parameters
    ----------
    type : Literal["switch_port_to_switch_port"]
        The type of the connection.

    id : str
        A unique identifier for the connection.

    switch1_name : str
        The name of the first switch (alias: ``switch1``).

    switch1_port_name : str
        The name of the first switch port (alias: ``switch1_port``).

    switch2_name : str
        The name of the second switch (alias: ``switch2``).

    switch2_port_name : str
        The name of the second switch port (alias: ``switch2_port``).

    Private Attributes
    ------------------
    _switch1 : :class:`~flync.model.flync_4_ecu.switch.Switch`
        Runtime reference to the first switch.

    _switch1_port : :class:`~flync.model.flync_4_ecu.switch.SwitchPort`
        Runtime reference to the first switch port.

    _switch2 : :class:`~flync.model.flync_4_ecu.switch.Switch`
        Runtime reference to the second switch.

    _switch2_port : :class:`~flync.model.flync_4_ecu.switch.SwitchPort`
        Runtime reference to the second switch port.
    """

    type: Literal["switch_port_to_switch_port"] = Field(default="switch_port_to_switch_port")
    id: str = Field(min_length=1)
    switch1_name: Annotated[str, Reference(source="_switch1")] = Field(alias="switch1")
    switch1_port_name: Annotated[str, Reference(source="_switch1_port")] = Field(alias="switch1_port")
    switch2_name: Annotated[str, Reference(source="_switch2")] = Field(alias="switch2")
    switch2_port_name: Annotated[str, Reference(source="_switch2_port")] = Field(alias="switch2_port")

    _switch1: Optional[Switch] = None
    _switch1_port: Optional[SwitchPort] = None
    _switch2: Optional[Switch] = None
    _switch2_port: Optional[SwitchPort] = None

    @property
    def switch1(self) -> Optional[Switch]:
        return self._switch1

    @property
    def switch1_port(self) -> Optional[SwitchPort]:
        return self._switch1_port

    @property
    def switch2(self) -> Optional[Switch]:
        return self._switch2

    @property
    def switch2_port(self) -> Optional[SwitchPort]:
        return self._switch2_port

    @model_serializer
    def serialize(self) -> dict[str, str]:
        return {
            "type": self.type,
            "id": self.id,
            "switch1": self.switch1_name,
            "switch1_port": self.switch1_port_name,
            "switch2": self.switch2_name,
            "switch2_port": self.switch2_port_name,
        }

    def bind(self, ports_by_name: Mapping[str, ECUPort], switches_by_name: Mapping[str, Switch]) -> None:
        """Resolve both ends and reject a link that joins a port to itself."""
        switch1 = _resolve_switch(switches_by_name, self.switch1_name, self.id)
        switch2 = _resolve_switch(switches_by_name, self.switch2_name, self.id)
        port1 = _resolve_switch_port(switch1, self.switch1_port_name, self.id)
        port2 = _resolve_switch_port(switch2, self.switch2_port_name, self.id)
        if port1 is port2:
            raise err_major(
                "Connection {connection} of the system topology joins switch port {port} to itself",
                connection=self.id,
                port=port1.name,
                category=Category.CONSISTENCY,
                error_number="494",
            )

        self._switch1 = switch1
        self._switch1_port = port1
        self._switch2 = switch2
        self._switch2_port = port2


#: Two ECU ports on a link, N ports on a shared multidrop medium, or a link from an ECU port or a switch port to a
#: switch port.
AnyExternalConnection = Annotated[
    EthernetPointToPointConnection | EthernetMultidropConnection | ECUPortToSwitchPortConnection | SwitchPortToSwitchPortConnection,
    Field(discriminator="type"),
]


def _resolve_ecu_port(ports_by_name: Mapping[str, ECUPort], port_name: str, connection_id: str) -> ECUPort:
    """Return the ECU port a connection names."""
    port = ports_by_name.get(port_name)
    if port is None:
        raise err_major(
            f"ECU port name {port_name} in connection {connection_id} of system topology does not exist",
            category=Category.REFERENCE,
            error_number="491",
        )
    return port


def _resolve_switch(switches_by_name: Mapping[str, Switch], switch_name: str, connection_id: str) -> Switch:
    """Return the switch a connection names, ECU-owned or standalone."""
    switch = switches_by_name.get(switch_name)
    if switch is None:
        raise err_major(
            f"Switch name {switch_name} in connection {connection_id} of system topology does not exist",
            category=Category.REFERENCE,
            error_number="492",
        )
    return switch


def _resolve_switch_port(switch: Switch, port_name: str, connection_id: str) -> SwitchPort:
    """Return the port a connection names on its resolved switch."""
    port = next((candidate for candidate in switch.ports if candidate.name == port_name), None)
    if port is None:
        raise err_major(
            f"Switch port name {port_name} in connection {connection_id} of system topology does not exist",
            category=Category.REFERENCE,
            error_number="493",
        )
    return port


class EthernetTopology(FLYNCBaseModel):
    """
    Represents the system-wide ethernet topology consisting of external connections
    between ECUs.

    Parameters
    ----------
    connections : list of :class:`EthernetPointToPointConnection` or \
    :class:`~flync.model.flync_4_topology.ethernet_multidrop.EthernetMultidropConnection` or \
    :class:`ECUPortToSwitchPortConnection` or :class:`SwitchPortToSwitchPortConnection`
        The links between ECU ports and switch ports, discriminated by ``type``: ``ecu_port_to_ecu_port``
        wires two ECU ports, ``ethernet_multidrop`` wires N ports onto one shared medium,
        ``ecu_port_to_switch_port`` runs a cable from an ECU port to a switch port and
        ``switch_port_to_switch_port`` runs one between two switch ports.

    Private Attributes
    ------------------
    _flync_model : :class:`~flync.model.flync_model.FLYNCModel`
        Internal reference to the FLYNC model that owns this topology.
        Managed internally and not part of the public API.
    """

    connections: List[AnyExternalConnection] = Field(examples=[[]])

    @model_validator(mode="before")
    @classmethod
    def default_connection_type(cls, data: object) -> object:
        """Give a connection written without a ``type`` the point-to-point tag.

        Older files left the point-to-point ``type`` tag out.  The discriminated union reads that tag off the raw
        input before any default can fill it, so the tag is stamped here to keep such files loading.
        """

        if not isinstance(data, dict):
            return data
        connections = data.get("connections")
        if not connections:
            return data
        return {
            **data,
            "connections": [
                {**conn, "type": "ecu_port_to_ecu_port"} if isinstance(conn, dict) and "type" not in conn else conn for conn in connections
            ],
        }


def _is_multidrop_port(port: ECUPort) -> bool:
    """
    True when the port runs a 10BASE-T1S PHY configured for a multidrop segment.
    """

    return isinstance(port.mdi_config, BASET1S) and port.mdi_config.topology == "multidrop"


def validate_no_multidrop_in_point_to_point(connections: List[AnyExternalConnection]) -> None:
    """
    Reject Ethernet multidrop ports used as one end of a point-to-point connection.

    The caller turns every error raised inside ``bind`` into warning 164, which would soften this one.  It runs
    after binding so a multidrop port on a point-to-point link stays a hard error with its own id.
    """

    for conn in connections:
        if not isinstance(conn, EthernetPointToPointConnection):
            continue
        for port, port_name in ((conn.ecu1_port, conn.ecu1_port_name), (conn.ecu2_port, conn.ecu2_port_name)):
            if port is not None and _is_multidrop_port(port):
                raise err_major(
                    "Port '{port}' on ECU '{ecu}' is an Ethernet  multidrop port and cannot take part in point-to-point connection "
                    "'{connection}'. Put it on an 'ethernet_multidrop' connection instead, or set the port's topology to 'p2p'.",
                    port=port_name,
                    ecu=port.ecu.name if port.ecu else "?",
                    connection=conn.id,
                    category=Category.CONSISTENCY,
                    error_number="317",
                )


def warn_unconnected_ports(all_ports: List[ECUPort], connections: Collection[AnyExternalConnection] = ()) -> None:
    """
    Warn for every ECU port the system topology does not wire to anything.

    A point-to-point port must name its peer and a switch-bound port its switch port; an unconnected one is an
    oversight.  A multidrop port counts as wired once an ``ethernet_multidrop`` node claims it, so only unclaimed
    ones report.

    Parameters
    ----------
    all_ports : list of ECUPort
        Ports to check.
    connections : Collection[AnyExternalConnection], optional
        The system topology's connections; every ECU port they name counts as wired.
    """

    wired = _wired_ecu_port_names(connections)
    unconnected_by_ecu_p2p: dict[str, list[str]] = {}
    unconnected_by_ecu_multidrop: dict[str, list[str]] = {}
    for port in all_ports:
        if port.name in wired:
            continue
        ecu_name = port.ecu.name if port.ecu else "?"

        if not _is_multidrop_port(port):
            unconnected_by_ecu_p2p.setdefault(ecu_name, []).append(port.name)
        else:
            unconnected_by_ecu_multidrop.setdefault(ecu_name, []).append(port.name)

    if unconnected_by_ecu_p2p:
        lines = [f"  {ecu}: {', '.join(f'{p!r}' for p in ports)}" for ecu, ports in unconnected_by_ecu_p2p.items()]
        warn(
            "The following ECU ports are not connected in the system topology:\n" + "\n".join(lines),
            category=Category.STRUCTURAL,
            error_number="214",
        )

    if unconnected_by_ecu_multidrop:
        lines = [f"  {ecu}: {', '.join(f'{p!r}' for p in ports)}" for ecu, ports in unconnected_by_ecu_multidrop.items()]
        warn(
            "The following ECU multidrop ports are not connected in the system topology:\n" + "\n".join(lines),
            category=Category.STRUCTURAL,
            error_number="262",
        )


def _wired_ecu_port_names(connections: Collection[AnyExternalConnection]) -> set[str]:
    """Names of every ECU port a system-topology connection names.

    Read off the connection fields rather than their bound components, so a connection that failed to bind still
    keeps its own error report and does not turn its port into a second warning.
    """

    names: set[str] = set()
    for connection in connections:
        if isinstance(connection, EthernetPointToPointConnection):
            names.update((connection.ecu1_port_name, connection.ecu2_port_name))
        elif isinstance(connection, EthernetMultidropConnection):
            names.update(node.ecu_port_name for node in connection.nodes)
        elif isinstance(connection, ECUPortToSwitchPortConnection):
            names.add(connection.ecu_port_name)
    return names


class FLYNCTopology(FLYNCBaseModel):
    """
    Represents the complete FLYNC system topology, including ECU connections
    and multicast routing configuration.

    Parameters
    ----------
    ethernet_topology : :class:`EthernetTopology`, optional
        The system-wide ethernet topology between external ports of ECUs. Optional: a workspace with no ECU-to-ECU
        Ethernet wiring (or none yet authored) does not need one, but system-wide Ethernet features (e.g. multicast
        across multiple Ethernet ECUs) require it.

    can_bus_topology : list of :class:`~flync.model.flync_4_topology.bus_topology.CANBusTopology`
        System-wide CAN bus attachment topology. Runtime-derived from CAN bus definitions and ECU CAN interfaces;
        never authored in YAML.

    lin_bus_topology : list of :class:`~flync.model.flync_4_topology.bus_topology.LINBusTopology`
        System-wide LIN bus attachment topology. Runtime-derived from LIN bus definitions and ECU LIN interfaces;
        never authored in YAML.

    """

    ethernet_topology: Annotated[
        Optional[EthernetTopology],
        External(output_structure=OutputStrategy.SINGLE_FILE | OutputStrategy.OMMIT_ROOT),
    ] = Field(alias="system_topology", default=None)
    can_bus_topology: List[CANBusTopology] = Field(default_factory=list, exclude=True)
    lin_bus_topology: List[LINBusTopology] = Field(default_factory=list, exclude=True)

    @model_validator(mode="before")
    @classmethod
    def warn_deprecated(cls, data: object) -> object:
        if isinstance(data, dict) and "system_topology" in data:
            warn(
                "The 'system_topology' attribute is deprecated and will be removed in a future release. Please use 'ethernet_topology' instead.",
                category=Category.LIFECYCLE,
                error_number="229",
            )
        return data
