import logging
from pathlib import Path
from typing import List, Optional

import pydantic
from pydantic import ValidationError

import flync.core.utils.base_utils as utils
from flync.core.utils.constants import Colors as color
from flync.core.base_models.base_model import FlyncBaseModel
from flync.model.flync_4_ecu.controller import Controller, ControllerInterface
from flync.model.flync_4_ecu.internal_topology import InternalTopology
from flync.model.flync_4_ecu.port import EcuPort
from flync.model.flync_4_ecu.sockets import Socket
from flync.model.flync_4_ecu.switch import Switch, SwitchPort
from flync.model.flync_4_metadata.metadata import EcuMetadata
from flync.core.base_models import UniqueName


def RESET_unique_name_cache():
    ControllerInterface.NAMES = set()
    SwitchPort.NAMES = set()


class Ecu(FlyncBaseModel, UniqueName):
    """
    Represents an Electronic Control Unit (ECU) in the network.

    Parameters
    ----------
    name : str
        Name of the ECU.

    ports : list of :class:`~flync.model.flync_4_ecu.port.EcuPort`
        List of physical ECU ports. 
        At least one port must be provided.

    controllers : list of \
    :class:`~flync.model.flync_4_ecu.controller.Controller`
        Controllers associated with this ECU.

    switches : list of \
    :class:`~flync.model.flync_4_ecu.switch.Switch`, optional
        Switches integrated within the ECU. If not provided, the ECU
        contains no internal switches.

    topology : \
    :class:`~flync.model.flync_4_ecu.internal_topology.InternalTopology`
        Internal topology defining the connectivity between
        ECU components.

    info : :class:`~flync.model.flync_4_metadata.info.Information`
        Metadata information describing the ECU.
    """

    name: str
    ports: List["EcuPort"] = pydantic.Field(min_length=1)
    controllers: List["Controller"] = pydantic.Field()
    switches: Optional[List["Switch"]] = pydantic.Field(default=[])
    topology: "InternalTopology" = pydantic.Field()
    ecu_metadata: "EcuMetadata" = pydantic.Field()

    @staticmethod
    def validate(ecus):
        ip_list = []
        for ecu in ecus:
            for controller in ecu.controllers:
                for interface in controller.interfaces:
                    for virtual_interface in interface.virtual_interfaces:
                        for address in virtual_interface.addresses:
                            if address.address in ip_list:
                                raise ValueError(
                                    f"The ip address {address.address} "
                                    f"has already been defined and "
                                    f"is being repeated"
                                )
                            ip_list.append(address.address)

    @pydantic.model_validator(mode="after")
    def post_validation(self):
        """
        allows the children attributes to access ._ecu
        """
        [setattr(p, "_ecu", self) for p in self.ports]
        [c.root.validate(self) for c in self.topology.connections]
        if self.switches is not None:
            [s.validate() for s in self.switches]
        return self

    @classmethod
    def load_from_folder(cls, ecu_name: str, base_dir: Path) -> "Ecu":
        """Load ECU data from its folder."""
        RESET_unique_name_cache()
        logger = logging.getLogger(cls.__name__).getChild("load_from_folder")
        ecu_path = base_dir / "ecus" / ecu_name
        controllers_path = ecu_path / "controllers"
        switches_path = ecu_path / "switches"
        ecu_ports_path = ecu_path / "ports"
        int_topology_path = ecu_path / "internal_topology"
        path_sockets = ecu_path / "sockets"
        metadata_path = ecu_path

        logger.info(f"Loading ECU: {ecu_name}")
        logger.info(f"Checking directory: {ecu_path.resolve()}")
        logger.info(
            f"Controllers: {controllers_path.resolve()} "
            f"(Exists? {controllers_path.exists()})"
        )
        logger.info(
            f"Ports: {ecu_ports_path.resolve()} "
            f"(Exists? {ecu_ports_path.exists()})"
        )
        logger.info(
            f"Switches: {switches_path.resolve()} "
            f"(Exists? {switches_path.exists()})"
        )
        logger.info(
            f"Internal Topology: {int_topology_path.resolve()} "
            f"(Exists? {int_topology_path.exists()})"
        )
        logger.info(
            f"Sockets: {path_sockets.resolve()} "
            f"(Exists? {path_sockets.exists()})"
        )
        logger.info(
            f"Metadata: {metadata_path.resolve()} "
            f"(Exists? {metadata_path.exists()})"
        )
        # FIXME Why is this a comment and not a validation rule??
        # Parse ECU Ports (Single File Expected)
        ecu_ports = []
        if ecu_ports_path.exists():
            try:
                ecu_ports = EcuPort.load_from_folder(ecu_ports_path)
            except (ValueError, ValidationError) as e:
                # FIXME should be raised in component validation
                raise ValueError(
                    f"{color.YELLOW.value} Validation error in ECU Ports of "
                    f"{ecu_path.name}. Cannot Parse the ECU further: {e} "
                    f"{color.RESET.value}"
                )

        switches = []
        if switches_path.exists():
            yaml_files = utils.get_yaml_paths(switches_path)

            if yaml_files:
                for f in yaml_files:
                    try:
                        switches.append(Switch.load_from_folder(f))
                    except (ValueError, ValidationError) as e:
                        # FIXME should be raised in component validation
                        raise ValueError(
                            f"{color.YELLOW.value} "
                            f"Validation error in Switches of {Path(f).name}. "
                            f"Cannot Parse the ECU further: {e} "
                            f"{color.RESET.value}"
                        )

        # FIXME Why is this a comment and not a validation rule??
        # Parse Internal Topology (Single File Expected)
        int_topology = None
        if int_topology_path.exists():
            yaml_files = utils.get_yaml_paths(int_topology_path)
            try:
                int_topology = InternalTopology.load_from_folder(yaml_files)
            except (ValueError, ValidationError) as e:
                raise ValueError(
                    f"{color.YELLOW.value} "
                    f"Validation error in internal topology of "
                    f"{ecu_path.name}."
                    f"Cannot Parse the ECU further: {e} "
                    f"{color.RESET.value}"
                )

        # Parse Controllers (Multiple Files Possible)
        controllers = []
        if controllers_path.exists():
            yaml_files = utils.get_yaml_paths(controllers_path)

            if yaml_files:
                for f in yaml_files:
                    try:
                        controllers.append(Controller.load_from_folder(f))
                    except (ValueError, ValidationError) as e:
                        # FIXME should be raised in component validation
                        raise ValueError(
                            f"{color.YELLOW.value} "
                            f"Validation error in Controller {Path(f).name} "
                            f"of {ecu_path.name}. "
                            f"Cannot Parse the ECU further: {e} "
                            f"{color.RESET.value}"
                        )
        # Parse Sockets (Multiple Files Possible)
        sockets = []
        if path_sockets.exists():
            yaml_files = utils.get_yaml_paths(path_sockets)

            if yaml_files:
                try:
                    sockets = Socket.load_from_folder(yaml_files)
                except (ValueError, ValidationError) as e:
                    # FIXME should be raised in component validation
                    raise ValueError(
                        f"{color.YELLOW.value} "
                        f"Validation error in the sockets of {ecu_path.name}. "
                        f"Cannot Parse the ECU further: {e} "
                        f"{color.RESET.value}"
                    )

        # Parse metadata
        metadata = None
        if metadata_path.exists():
            yaml_files = list(metadata_path.glob("*.yaml")) + list(
                metadata_path.glob("*.yml")
            )
            try:
                metadata = EcuMetadata.load_from_folder(yaml_files)
            except (ValueError, ValidationError) as e:
                raise ValueError(
                    f"{color.YELLOW.value} Validation error in Metadata of "
                    f"{ecu_path.name}. Cannot Parse the ECU further: {e} "
                    f"{color.RESET.value}"
                )

        ecu = cls.model_validate(
            dict(
                name=ecu_name,
                controllers=controllers,
                ports=ecu_ports,
                switches=(switches),  # Avoid empty lists if no switches
                topology=int_topology,
                ecu_metadata=metadata,
            )
        )
        logger.info(f"Finished Parsing ECU: {ecu_name}")

        return ecu

    def get_all_controllers(self):
        """Return a list of all controllers of the ECU."""
        return self.controllers

    def get_all_ports(self):
        """Return a list of all ports of the ECU."""
        return self.ports

    def get_all_switches(self):
        """Return a list of all switches of the ECU."""
        return self.switches

    def get_internal_topology(self):
        """Return a list of all switches of the ECU."""
        return self.topology

    def get_all_interfaces(self):
        """Return a list of all physical interfaces of the ECU."""
        interfaces = []
        for controller in self.controllers:
            for iface in controller.interfaces:
                if iface:
                    interfaces.append(iface)
        return interfaces if interfaces else None

    def get_all_switch_ports(self) -> List["SwitchPort"]:
        """Return a list of all ports of the ECU switch."""
        ports = []
        if self.switches is not None:
            for switch in self.switches:
                for port in switch.ports:
                    if port:
                        ports.append(port)
        return ports

    def get_switch_by_name(self, switch_name: str):
        """Retrieve a Switch of the ECU by name."""
        if self.switches is not None:
            for switch in self.switches:
                if switch.name == switch_name:
                    return switch
        return None  # Return None if not found
