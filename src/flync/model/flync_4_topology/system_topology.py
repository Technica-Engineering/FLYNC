import logging
import typing
from pathlib import Path
from typing import TYPE_CHECKING, List, Optional

import pydantic

import flync.core.utils.base_utils as utils
from flync.core.base_models.base_model import (
    FlyncBaseModel,
    register_flync_model,
)
from flync.model.flync_4_ecu.port import EcuPort
from flync.model.flync_4_topology.multicast_paths import MulticastConfig

if TYPE_CHECKING:
    from flync.model.flync_model import FlyncModel


class ExternalConnection(FlyncBaseModel):
    """
    Represents a connection between two ECU (Electronic Control Unit)
    ports.

    This model captures a directed or undirected link between two
    named ports on separate ECUs.

    Parameters
    ----------
    type : Literal["ecu_port_to_ecu_port"]
        The type of the connection.
        Fixed to "ecu_port_to_ecu_port" for schema identification.

    id : str
        A unique identifier for the external connection.

    ecu1_port_name : str
        The name of the first ECU port (alias: "ecu1_port").

    ecu2_port_name : str
        The name of the second ECU port (alias: "ecu2_port").

    Private Attributes
    ------------------
    _ecu1_port : :class:`~flync.model.flync_4_ecu.port.EcuPort`
        Runtime reference to the first EcuPort object.

    _ecu2_port : :class:`~flync.model.flync_4_ecu.port.EcuPort`
        Runtime reference to the second EcuPort object.
    """

    type: typing.Literal["ecu_port_to_ecu_port"] = pydantic.Field(
        default="ecu_port_to_ecu_port"
    )
    id: str
    ecu1_port_name: str = pydantic.Field(alias="ecu1_port")
    ecu2_port_name: str = pydantic.Field(alias="ecu2_port")

    _ecu1_port: EcuPort = pydantic.PrivateAttr(default=None)
    _ecu2_port: EcuPort = pydantic.PrivateAttr(default=None)

    @property
    def ecu1_port(self) -> EcuPort:
        return self._ecu1_port

    @property
    def ecu2_port(self) -> EcuPort:
        return self._ecu2_port

    _system_topology: "SystemTopology" = pydantic.PrivateAttr(default=None)

    def validate(
        self, flync_model: "FlyncModel", system_topology: "SystemTopology"
    ):
        self._system_topology = system_topology
        self._ecu1_port = flync_model.get_all_ecu_ports_by_name()[
            self.ecu1_port_name
        ]
        self._ecu2_port = flync_model.get_all_ecu_ports_by_name()[
            self.ecu2_port_name
        ]
        mdi_ecu1_port = self.ecu1_port.mdi_config
        mdi_ecu2_port = self.ecu2_port.mdi_config

        # If no MDI config exists, error
        if not mdi_ecu1_port or not mdi_ecu2_port:
            raise ValueError(
                f"One or both ports missing MDI config: "
                f"{self.ecu1_port.ecu.name}:{self.ecu1_port_name}, "
                f"{self.ecu2_port.ecu.name}:{self.ecu2_port_name}"
            )
        # Check mdi mode
        if mdi_ecu1_port.mode != mdi_ecu2_port.mode:
            raise ValueError(
                f"Incompatible MDI Mode: "
                f"{self.ecu1_port.ecu.name}:{self.ecu1_port_name} "
                f"({mdi_ecu1_port.mode}) ↔ {self.ecu2_port.ecu.name}:"
                f"{self.ecu2_port_name} ({mdi_ecu2_port.mode})"
            )
        # Check mdi speed
        if mdi_ecu1_port.speed != mdi_ecu2_port.speed:
            raise ValueError(
                f"Incompatible MDI Speed: "
                f"{self.ecu1_port.ecu.name}:{self.ecu1_port_name} "
                f"({mdi_ecu1_port.speed}) ↔ {self.ecu2_port.ecu.name}:"
                f"{self.ecu2_port_name} ({mdi_ecu2_port.speed})"
            )

        # Check mdi duplex mode
        if mdi_ecu1_port.duplex != mdi_ecu2_port.duplex:
            raise ValueError(
                f"Incompatible MDI Duplex Mode: "
                f"{self.ecu1_port.ecu.name}:{self.ecu1_port_name} "
                f"({mdi_ecu1_port.duplex}) ↔ {self.ecu2_port.ecu.name}:"
                f"{self.ecu2_port_name} ({mdi_ecu2_port.duplex})"
            )

        # Check mdi role (should be complementary, e.g., MASTER ↔ SLAVE)
        if mdi_ecu1_port.role == mdi_ecu2_port.role:
            raise ValueError(
                f"Incompatible MDI Roles: "
                f"{self.ecu1_port.ecu.name}:{self.ecu1_port_name} "
                f"({mdi_ecu1_port.role}) ↔ {self.ecu2_port.ecu.name}:"
                f"{self.ecu2_port_name} ({mdi_ecu2_port.role})"
            )

        # Check mdi autonegotiation
        if mdi_ecu1_port.autonegotiation != mdi_ecu2_port.autonegotiation:
            raise ValueError(
                f"Incompatible MDI Autonegotiation: "
                f"{self.ecu1_port.ecu.name}:{self.ecu1_port_name} "
                f"({mdi_ecu1_port.autonegotiation}) ↔ "
                f"{self.ecu2_port.ecu.name}:{self.ecu2_port_name} "
                f"({mdi_ecu2_port.autonegotiation})"
            )
        # Check mdi speed

        self.logger.info(
            f"Connection {self.id} " f"passed MDI compatibility check."
        )

        # Check timesync validity

        for c in self.ecu1_port.ecu.topology.connections:
            if (
                c.root.type == "ecu_port_to_switch_port"
                and c.root.ecu_port.name == self.ecu1_port.name
            ):
                comp1 = c.root.switch_port
                comp1_sw_co = (
                    "Switch " + c.root.switch_port.get_switch(flync_model).name
                )
            if (
                c.root.type == "ecu_port_to_controller_interface"
                and c.root.ecu_port.name == self.ecu1_port.name
            ):
                comp1 = c.root.iface
                comp1_sw_co = (
                    "Controller "
                    + c.root.iface.get_controller(flync_model).name
                )
        for c in self.ecu2_port.ecu.topology.connections:
            if (
                c.root.type == "ecu_port_to_switch_port"
                and c.root.ecu_port.name == self.ecu2_port.name
            ):
                comp2 = c.root.switch_port
                comp2_sw_co = (
                    "Switch " + c.root.switch_port.get_switch(flync_model).name
                )
            if (
                c.root.type == "ecu_port_to_controller_interface"
                and c.root.ecu_port.name == self.ecu2_port.name
            ):
                comp2 = c.root.iface
                comp2_sw_co = (
                    "Controller "
                    + c.root.iface.get_controller(flync_model).name
                )

        ptp_config_1 = comp1.ptp_config
        ptp_config_2 = comp2.ptp_config

        if (ptp_config_1 and ptp_config_2 is None) or (
            ptp_config_2 and ptp_config_1 is None
        ):
            raise ValueError(
                f"Incompatible PTP config. PTP config not present in "
                f"{comp1._type} - {comp1.name} of {self._ecu1_port.ecu.name} "
                f"or {comp2.name} of {self._ecu2_port.ecu.name}"
            )

        if ptp_config_1 and ptp_config_2:
            ptp_ports_1 = ptp_config_1.ptp_ports
            ptp_ports_2 = ptp_config_2.ptp_ports

            for port_1 in ptp_ports_1:
                domain = port_1.domain_id
                port_2 = next(
                    (p for p in ptp_ports_2 if p.domain_id == domain), None
                )
                if port_2 is None:
                    raise ValueError(
                        f"Incompatible PTP Config: Domain {domain} "
                        f"not present in {comp1._type} - {comp2.name} "
                        f"of {self._ecu2_port.name}"
                    )
                if port_1.sync_config.type == port_2.sync_config.type:
                    raise ValueError(
                        f"Incompatible PTP Config: Domain ID {domain} in "
                        f"{comp1._type}  -  {comp1.name} of {comp1_sw_co} "
                        f"of {self._ecu1_port.ecu.name} and {comp2.name} "
                        f"of {self._ecu2_port.name}"
                    )

            for port_2 in ptp_ports_2:
                domain = port_2.domain_id
                port_1 = next(
                    (p for p in ptp_ports_1 if p.domain_id == domain), None
                )
                if port_1 is None:
                    raise ValueError(
                        f"Incompatible PTP Config: Domain {domain} "
                        f"not present in {comp1._type} - {comp1.name} "
                        f"of {self._ecu1_port.name}"
                    )
                if port_2.sync_config.type == port_1.sync_config.type:
                    raise ValueError(
                        f"Incompatible PTP Config: Domain ID {domain} in "
                        f"{comp1.name} {comp1._type} - "
                        f"of {self._ecu1_port.name} "
                        f"and {comp2.name} of {self._ecu2_port.name}"
                    )

            if (
                ptp_config_1.cmlds_linkport_enabled
                != ptp_config_2.cmlds_linkport_enabled
            ):
                raise ValueError(
                    f"CMLDS mismatch between {comp1.name} and {comp2.name} "
                    f"on ports {self._ecu1_port.name} "
                    f"and {self._ecu2_port.name}"
                )

        # Check if macsec_config is compatible

        macsec1 = comp1.macsec_config
        macsec2 = comp2.macsec_config

        if (macsec1 and not macsec2) or (macsec2 and not macsec1):
            raise ValueError(
                f"Incomplete MACSec Config. Both components {comp1.name} "
                f"and {comp2.name} should have macsec config"
            )
        if (
            macsec1
            and macsec2
            and not macsec1.mka_enabled
            and macsec2.mka_enabled
        ):
            raise ValueError(
                f"MacSec should be enabled in both components {comp1.name} "
                f"and {comp2.name}"
            )
        if (
            macsec1
            and macsec2
            and macsec1.mka_enabled
            and not macsec2.mka_enabled
        ):
            raise ValueError(
                f"MacSec should be enabled in both components {comp1.name} "
                f"and {comp2.name}"
            )
        if macsec1 and macsec2 and macsec1.macsec_mode != macsec2.macsec_mode:
            raise ValueError(
                f"Both components {comp1.name} and {comp2.name} "
                f"should have similar macsec_mode"
            )

        self.logger.info("MACSec config of system valid.")


@register_flync_model(pattern="*system_topology.y*ml", mandatory=True)
class SystemTopology(FlyncBaseModel):
    """
    Represents the system-wide topology consisting of external connections
    between ECUs.

    Parameters
    ----------
    connections : list of :class:`ExternalConnection`
        A list of ExternalConnection instances that define the links
        between ECU ports.

    Private Attributes
    ------------------
    _flync_model : :class:`~flync.model.flync_model.FlyncModel`
        Internal reference to the FLYNC model that owns this topology.
        Managed internally and not part of the public API.
    """

    connections: List[ExternalConnection] = pydantic.Field([])
    _flync_model: "FlyncModel" = pydantic.PrivateAttr(default=None)

    @property
    def flync_model(self) -> "FlyncModel":
        return self._flync_model

    def validate(self, flync_model: "FlyncModel"):
        self._flync_model = flync_model
        [c.validate(flync_model, self) for c in self.connections]

    @classmethod
    def load_from_folder(cls, topology_path) -> "SystemTopology":
        """Load System Topology from its folder."""
        logger = logging.getLogger(cls.__name__).getChild("load_from_folder")

        logger.info("\nLoading System Topology")
        logger.info(f"Checking directory: {topology_path.resolve()}")
        logger.info(
            f"System Topology: {topology_path.resolve()} "
            f"(Exists? {topology_path.exists()})"
        )

        topology_conns = []
        # FIXME this should be a validation rule
        # Parse Topology (Single File Expected)
        if topology_path.exists():
            yaml_file = topology_path / "system_topology.flync.yaml"

        data = utils.read_yaml(yaml_file)
        topology_conns = data.get("connections", [])

        system_topology = cls.model_validate(dict(connections=topology_conns))

        logger.info("Finished Parsing System Topology")
        return system_topology

    def get_all_connections(self):
        return self.connections


class FlyncTopology(FlyncBaseModel):
    """
    Represents the complete FLYNC system topology, including ECU connections
    and multicast routing configuration.

    Parameters
    ----------
    system_topology : :class:`SystemTopology`
        The system-wide external connection topology between ECUs.

    multicast_paths : \
    :class:`~flync.model.flync_4_topology.multicast_paths.MulticastConfig`, \
    optional
        Optional collection of system-wide multicast paths, defining source
        and destination host pairs for each multicast route.
    """

    system_topology: SystemTopology
    multicast_paths: Optional[MulticastConfig] = pydantic.Field(default=None)

    @classmethod
    def load_from_folder(cls, base_dir: Path) -> "SystemTopology":
        """Load System Topology from its folder."""
        logger = logging.getLogger(cls.__name__).getChild("load_from_folder")
        topology_path = base_dir / "topology"

        logger.info("Loading Flync Topology")
        system_topology = SystemTopology.load_from_folder(topology_path)
        multicast_paths = MulticastConfig.load_from_folder(topology_path)
        return cls.model_validate(
            dict(
                system_topology=system_topology,
                multicast_paths=multicast_paths,
            )
        )
