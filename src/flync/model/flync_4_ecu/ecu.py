import logging
from pathlib import Path
from typing import Annotated, List, Optional

from pydantic import Field, model_validator

import flync.core.utils.base_utils as utils
from flync.core.annotations import (
    External,
    Implied,
    ImpliedStrategy,
    NamingStrategy,
    OutputStrategy,
)
from flync.core.base_models import FLYNCBaseModel, UniqueName
from flync.core.utils.constants import Colors as color
from flync.model.flync_4_ecu.controller import Controller, ControllerInterface
from flync.model.flync_4_ecu.internal_topology import InternalTopology
from flync.model.flync_4_ecu.port import ECUPort
from flync.model.flync_4_ecu.sockets import Socket
from flync.model.flync_4_ecu.switch import Switch, SwitchPort
from flync.model.flync_4_metadata import ECUMetadata


def RESET_unique_name_cache():
    ControllerInterface.NAMES = set()
    SwitchPort.NAMES = set()


class ECU(FLYNCBaseModel, UniqueName):
    """
    Represents an Electronic Control Unit (ECU) in the network.

    Parameters
    ----------
    name : str
        Name of the ECU.

    ports : list of :class:`~flync.model.flync_4_ecu.port.ECUPort`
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

    ecu_metadata : :class:`~flync.model.flync_4_metadata.metadata.ECUMetadata`
        Metadata information describing the ECU.
    """

    name: Annotated[
        str,
        Implied(
            strategy=ImpliedStrategy.FOLDER_NAME,
        ),
    ] = Field()
    ports: Annotated[
        List["ECUPort"],
        External(
            output_structure=OutputStrategy.SINGLE_FILE,
            naming_strategy=NamingStrategy.FIELD_NAME,
        ),
    ] = Field(min_length=1, default_factory=list)
    controllers: Annotated[
        List["Controller"],
        External(
            output_structure=OutputStrategy.FOLDER,
            naming_strategy=NamingStrategy.FIELD_NAME,
        ),
    ] = Field()
    switches: Annotated[
        Optional[List["Switch"]],
        External(
            output_structure=OutputStrategy.FOLDER,
            naming_strategy=NamingStrategy.FIELD_NAME,
        ),
    ] = Field(default_factory=list)
    topology: Annotated[
        "InternalTopology",
        External(
            output_structure=OutputStrategy.SINGLE_FILE
            | OutputStrategy.OMMIT_ROOT,
            naming_strategy=NamingStrategy.FIELD_NAME,
        ),
    ] = Field()
    ecu_metadata: Annotated[
        "ECUMetadata",
        External(
            output_structure=OutputStrategy.SINGLE_FILE
            | OutputStrategy.OMMIT_ROOT
        ),
    ] = Field()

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

    @model_validator(mode="after")
    def post_validation(self):
        """
        allows the children attributes to access ._ecu
        """

        [setattr(p, "_ecu", self) for p in self.ports]
        [setattr(c, "_ecu", self) for c in self.topology.connections]
        return self

    @classmethod
    def load_ports(cls, ecu_ports_path, ecu_path):
        try:
            ecu_ports = ECUPort.load_from_folder(ecu_ports_path)
        except ValueError as e:
            raise ValueError(
                f"{color.YELLOW.value} Validation error in ECU Ports of "
                f"{ecu_path.name}. Cannot Parse the ECU further: {e} "
                f"{color.RESET.value}"
            )
        return ecu_ports

    @classmethod
    def load_switches(cls, switches_path):
        yaml_files = utils.get_yaml_paths(switches_path)
        switches = []
        if yaml_files:
            for f in yaml_files:
                try:
                    switches.append(Switch.load_from_folder(f))
                except ValueError as e:
                    raise ValueError(
                        f"{color.YELLOW.value} "
                        f"Validation error in Switches of {Path(f).name}. "
                        f"Cannot Parse the ECU further: {e} "
                        f"{color.RESET.value}"
                    )
        return switches

    @classmethod
    def load_controllers(cls, controllers_path, ecu_path):
        yaml_files = utils.get_yaml_paths(controllers_path)
        controllers = []
        if yaml_files:
            for f in yaml_files:
                try:
                    controllers.append(Controller.load_from_folder(f))
                except ValueError as e:
                    raise ValueError(
                        f"{color.YELLOW.value} "
                        f"Validation error in Controller {Path(f).name} "
                        f"of {ecu_path.name}. "
                        f"Cannot Parse the ECU further: {e} "
                        f"{color.RESET.value}"
                    )
        return controllers

    @classmethod
    def load_int_topology(cls, int_topology_path, ecu_path):

        yaml_files = utils.get_yaml_paths(int_topology_path)
        try:
            int_topology = InternalTopology.load_from_folder(yaml_files)
        except ValueError as e:
            raise ValueError(
                f"{color.YELLOW.value} "
                f"Validation error in internal topology of "
                f"{ecu_path.name}."
                f"Cannot Parse the ECU further: {e} "
                f"{color.RESET.value}"
            )
        return int_topology

    @classmethod
    def load_sockets(cls, path_sockets, ecu_path):
        yaml_files = utils.get_yaml_paths(path_sockets)

        if yaml_files:
            try:
                Socket.load_from_folder(yaml_files)
            except ValueError as e:
                raise ValueError(
                    f"{color.YELLOW.value} "
                    f"Validation error in the sockets of {ecu_path.name}. "
                    f"Cannot Parse the ECU further: {e} "
                    f"{color.RESET.value}"
                )

    @classmethod
    def load_metadata(cls, metadata_path, ecu_path):
        yaml_files = list(metadata_path.glob("*.yaml")) + list(
            metadata_path.glob("*.yml")
        )
        try:
            metadata = ECUMetadata.load_from_folder(yaml_files)
        except ValueError as e:
            raise ValueError(
                f"{color.YELLOW.value} Validation error in Metadata of "
                f"{ecu_path.name}. Cannot Parse the ECU further: {e} "
                f"{color.RESET.value}"
            )
        return metadata

    @classmethod
    def load_from_folder(cls, ecu_name: str, base_dir: Path) -> "ECU":
        """Load ECU data from its folder."""
        print(base_dir)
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
            ecu_ports = cls.load_ports(ecu_ports_path, ecu_path)

        switches = []
        if switches_path.exists():
            switches.extend(cls.load_switches(switches_path))

        # FIXME Why is this a comment and not a validation rule??
        # Parse Controllers (Multiple Files Possible)

        controllers = []
        if controllers_path.exists():
            controllers.extend(
                cls.load_controllers(controllers_path, ecu_path)
            )

        # Parse Internal Topology (Single File Expected)
        int_topology = None
        if int_topology_path.exists():
            int_topology = cls.load_int_topology(int_topology_path, ecu_path)

        # Parse Sockets (Multiple Files Possible)
        if path_sockets.exists():
            cls.load_sockets(path_sockets, ecu_path)

        # Parse metadata
        metadata = None
        if metadata_path.exists():
            metadata = cls.load_metadata(metadata_path, ecu_path)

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
