import logging
from typing import List, Optional
import pydantic
from pydantic import ValidationError
from pathlib import Path
from flync.base_model import FlyncBaseModel
from flync.helper_models import UniqueName

from flync.flync_4_ecu.controller import ControllerInterface
from flync.flync_4_ecu.switch import SwitchPort
from flync.flync_4_metadata.info import MetadataECU
from flync.flync_4_ecu.port import EcuPort
from flync.flync_4_ecu.controller import Controller
from flync.flync_4_ecu.switch import Switch
from flync.flync_4_ecu.internal_topology import InternalTopology
from flync.flync_4_ecu.sockets import SocketTCP, SocketUDP, Socket

RED = "\033[91m"  # bright red ( validation error in one of the system level directory while loading the model)
YELLOW = "\033[93m"  # bright yellow( Details about the validation error in any of the component. For e.g. ecu or controloller)
GREEN = "\033[92m"  # bright green
ORANGE = "\033[38;5;208m"  # orange (256‑color mode) (Validation error that are warnings and skip the parsing of that component and skips to the next without actually breaking the model)
RESET = "\033[0m"  # reset to default terminal colour

# BASE CLASS for ECU CONFIG


def reset_unique_name_cache():
    ControllerInterface.NAMES = set()
    SwitchPort.NAMES = set()


class Ecu(FlyncBaseModel, UniqueName):
    """
    Represents an Electronic Control Unit (ECU) in the network.

    **Parameters**:
        - **name** (str): Name of the ECU.
        - **ports** (List[:class:`~flync.flync_4_ecu.port.EcuPort`]): List of physical ECU ports. Must include at least one.
        - **controllers** (List[:class:`~flync.flync_4_ecu.controller.Controller`]): List of controllers associated with this ECU.
        - **switches** (List[:class:`~flync.flync_4_ecu.switch.Switch`] | None): List of switches integrated within the ECU.
        - **topology** (:class:`~flync.flync_4_ecu.internal_topology.InternalTopology`): Internal topology definition connecting the components of the ECU.
        - **info** (:class:`~flync.flync_4_metadata.info.Information`): Metadata information of the ECU.
    """

    name: str
    ports: List["EcuPort"] = pydantic.Field(min_length=1)
    controllers: List["Controller"] = pydantic.Field()
    switches: Optional[List["Switch"]] = pydantic.Field(default=[])
    topology: "InternalTopology" = pydantic.Field()
    info: "MetadataECU" = pydantic.Field()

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
                                    f"The ip address {address.address} has already been defined and is being repeated"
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
        reset_unique_name_cache()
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
            f"Controllers: {controllers_path.resolve()} (Exists? {controllers_path.exists()})"
        )
        logger.info(
            f"Ports: {ecu_ports_path.resolve()} (Exists? {ecu_ports_path.exists()})"
        )
        logger.info(
            f"Switches: {switches_path.resolve()} (Exists? {switches_path.exists()})"
        )
        logger.info(
            f"Internal Topology: {int_topology_path.resolve()} (Exists? {int_topology_path.exists()})"
        )
        logger.info(
            f"Sockets: {path_sockets.resolve()} (Exists? {path_sockets.exists()})"
        )
        logger.info(
            f"Metadata: {metadata_path.resolve()} (Exists? {metadata_path.exists()})"
        )
        # Parse ECU Ports (Single File Expected)
        ecu_ports = []
        if ecu_ports_path.exists():
            try:
                ecu_ports = EcuPort.load_from_folder(ecu_ports_path)
            except (ValueError, ValidationError) as e:
                raise ValueError(
                    f"{YELLOW} Validation error in ECU Ports of {ecu_path.name}. Cannot Parse the ECU further: {e}  {RESET}"
                )

        switches = []
        if switches_path.exists():
            yaml_files = list(switches_path.glob("*.yaml")) + list(
                switches_path.glob("*.yml")
            )

            if yaml_files:
                for f in yaml_files:
                    try:
                        switches.append(Switch.load_from_folder(f))
                    except (ValueError, ValidationError) as e:
                        raise ValueError(
                            f"{YELLOW} Validation error in Switches of {f.name}. Cannot Parse the ECU further: {e}  {RESET}"
                        )

        # Parse Internal Topology (Single File Expected)
        int_topology = None
        if int_topology_path.exists():
            yaml_files = list(int_topology_path.glob("*.yaml")) + list(
                int_topology_path.glob("*.yml")
            )
            try:
                int_topology = InternalTopology.load_from_folder(yaml_files)
            except (ValueError, ValidationError) as e:
                raise ValueError(
                    f"{YELLOW} Validation error in internal topology of {ecu_path.name}. Cannot Parse the ECU further: {e}  {RESET}"
                )

        # Parse Controllers (Multiple Files Possible)
        controllers = []
        if controllers_path.exists():
            yaml_files = list(controllers_path.glob("*.yaml")) + list(
                controllers_path.glob("*.yml")
            )

            if yaml_files:
                for f in yaml_files:
                    try:
                        controllers.append(Controller.load_from_folder(f))
                    except (ValueError, ValidationError) as e:
                        raise ValueError(
                            f"{YELLOW} Validation error in Controller {f.name} of {ecu_path.name}. Cannot Parse the ECU further: {e}  {RESET}"
                        )
        # Parse Sockets (Multiple Files Possible)
        sockets = []
        if path_sockets.exists():
            yaml_files = list(path_sockets.glob("*.yaml")) + list(
                path_sockets.glob("*.yml")
            )

            if yaml_files:
                try:
                    sockets = Socket.load_from_folder(yaml_files)
                except (ValueError, ValidationError) as e:
                    raise ValueError(
                        f"{YELLOW} Validation error in the sockets of {ecu_path.name}. Cannot Parse the ECU further: {e}  {RESET}"
                    )


        # Parse metadata
        metadata = None
        if metadata_path.exists():
            yaml_files = list(metadata_path.glob("*.yaml")) + list(
                metadata_path.glob("*.yml")
            )
            try:
                metadata = MetadataECU.load_from_folder(yaml_files)
            except (ValueError, ValidationError) as e:
                raise ValueError(
                    f"{YELLOW} Validation error in Metadata of {ecu_path.name}. Cannot Parse the ECU further: {e}  {RESET}"
                )

        ecu = cls.model_validate(
            dict(
                name=ecu_name,
                controllers=controllers,
                ports=ecu_ports,
                switches=(switches),  # Avoid empty lists if no switches
                topology=int_topology,
                info=metadata,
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
