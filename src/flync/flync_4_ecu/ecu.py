from pydantic import (
    BaseModel,
    field_validator,
    Field,
    ConfigDict,
    PrivateAttr,
    ValidationError,
)
from pydantic import (
    BaseModel,
    field_validator,
    Field,
    ConfigDict,
    PrivateAttr,
    ValidationError,
)
import typing
import logging
from typing import List, Optional, Union, Literal, ClassVar, Dict, TYPE_CHECKING
from ipaddress import IPv4Address, IPv6Address
import pydantic
import re
from pathlib import Path
from flync.base_model import FlyncBaseModel
from flync.helper_models import UniqueName

if TYPE_CHECKING:
    from flync.flync_4_ecu.port import EcuPort
    from flync.flync_4_ecu.switch import Switch, SwitchPort
    from flync.flync_4_ecu.controller import Controller
    from flync.flync_4_ecu.internal_topology import InternalTopology
from flync.flync_4_someip import (
    SomeIpServiceProviderDeployment,
    SomeIpServiceConsumerDeployment,
    Ints,
    AllTypes,
)
from flync.datatypes.ipaddress import SocketsTCP, SocketsUDP
from flync.datatypes.ipaddress import SocketsTCP, SocketsUDP
from flync.flync_4_ecu.controller import ControllerInterface
from flync.flync_4_ecu.switch import SwitchPort
from flync.flync_4_metadata.info import Information
from flync.flync_4_fdn.fdn import Channel, PDU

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

    model_config = {"extra": "forbid"}
    name: str
    ports: List["EcuPort"] = pydantic.Field(min_length=1)
    controllers: List["Controller"] = pydantic.Field()
    switches: Optional[List["Switch"]] = pydantic.Field(default=[])
    topology: "InternalTopology" = pydantic.Field()
    info: "Information" = pydantic.Field()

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

        logger.info(f"\nLoading ECU: {ecu_name}")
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

        import yaml

        # Parse ECU Ports (Single File Expected)
        ecu_ports = []
        if ecu_ports_path.exists():
            yaml_files = list(ecu_ports_path.glob("*.yaml")) + list(
                ecu_ports_path.glob("*.yml")
            )
            logger.info(f"Found ECU Port files: {[f.name for f in yaml_files]}")
            if len(yaml_files) > 1:
                raise ValueError(f"Multiple ECU port files found for {ecu_name}")
            if yaml_files:
                with open(yaml_files[0], "r", encoding="utf-8") as file:
                    data = yaml.load(file, yaml.SafeLoader)
                    ecu_ports = data.get("ports", [])

                logger.info(f"Parsed ECU Ports File: {yaml_files[0]}")

        # Parse Switches (Multiple Files Possible)
        switches = []
        if switches_path.exists():
            yaml_files = list(switches_path.glob("*.yaml")) + list(
                switches_path.glob("*.yml")
            )
            logger.info(f"Found Switch files: {[f.name for f in yaml_files]}")
            if yaml_files:
                for file in yaml_files:
                    with open(file, "r", encoding="utf-8") as f:
                        switch = yaml.load(f, yaml.SafeLoader)
                        logger.info(f"Parsed Switch: {switch['name']}")
                        switches.append(switch)
        # Parse Sockets (Multiple Files Possible)
        sockets = []
        if path_sockets.exists():
            yaml_files = list(path_sockets.glob("*.yaml")) + list(
                path_sockets.glob("*.yml")
            )
            logger.info(f"Found Socket files: {[f.name for f in yaml_files]}")
            if yaml_files:
                for file in yaml_files:
                    with open(file, "r", encoding="utf-8") as f:
                        socket = yaml.load(f, yaml.SafeLoader)
                        logger.info(f"Parsed socket: socket['name']")
                        sockets.append(socket)

        # Parse Internal Topology (Single File Expected)
        int_topology = None
        if int_topology_path.exists():
            yaml_files = list(int_topology_path.glob("*.yaml")) + list(
                int_topology_path.glob("*.yml")
            )
            logger.info(
                f"Found Internal Topology files: {[f.name for f in yaml_files]}"
            )
            if len(yaml_files) > 1:
                raise ValueError(
                    f"Multiple internal topology files found for {ecu_name}"
                )
            if yaml_files:
                with open(yaml_files[0], "r", encoding="utf-8") as file:
                    int_topology = yaml.load(file, yaml.SafeLoader)
                logger.info(f"Parsed Internal Topology file: {yaml_files[0]}")

        # Parse Controllers (Multiple Files Possible)
        controllers = []
        if controllers_path.exists():
            yaml_files = list(controllers_path.glob("*.yaml")) + list(
                controllers_path.glob("*.yml")
            )
            logger.info(f"Found Controller files: {[f.name for f in yaml_files]}")
            for file in yaml_files:
                with open(file, "r", encoding="utf-8") as f:
                    controller = yaml.load(f, yaml.SafeLoader)
                    logger.info(f"Parsed Controller: {controller['name']}")
                    controllers.append(controller)

        # Parse metadata
        metadata = None
        if metadata_path.exists():
            yaml_files = list(metadata_path.glob("*.yaml")) + list(
                metadata_path.glob("*.yml")
            )
            logger.info(f"Found Metadata file: {[f.name for f in yaml_files]}")
            if yaml_files:
                with open(yaml_files[0], "r", encoding="utf-8") as file:
                    metadata = yaml.load(file, yaml.SafeLoader)
                logger.info(f"Parsed metadata: {metadata}")

        ecu = cls.model_validate(
            dict(
                name=ecu_name,
                controllers=controllers,
                ports=ecu_ports,
                switches=(
                    switches if switches else None
                ),  # Avoid empty lists if no switches
                topology=int_topology,
                info=metadata,
            )
        )
        logger.info(f"Finished Parsing ECU: {ecu_name}")
        ecu.add_sockets_to_ip(sockets)
        return ecu

    def add_sockets_to_ip(self, sockets):

        for socket in sockets:

            exists_ok = False
            if socket["protocol"] == "tcp":
                validated_socket = SocketsTCP.model_validate(socket)

            else:
                validated_socket = SocketsUDP.model_validate(socket)
            for controller in self.controllers:
                for interface in controller.interfaces:
                    for v_int in interface.virtual_interfaces:
                        for ip_addr in v_int.addresses:
                            if str(ip_addr.address) == socket["ip"]:
                                ip_addr.sockets.append(validated_socket)
                                exists_ok = True
                                break
            if not exists_ok:
                raise ValueError(
                    f"The IP {socket['ip']} for socket {validated_socket['name']} does not exist in ECU {self.name}"
                )
        return self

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


from flync.flync_4_ecu import port, switch, controller, internal_topology
from flync.flync_4_someip import deployment
from flync.flync_4_metadata.info import Information

Ecu.model_rebuild(
    _types_namespace=dict(
        EcuPort=port.EcuPort,
        Switch=switch.Switch,
        Controller=controller.Controller,
        InternalTopology=internal_topology.InternalTopology,
        SomeIpServiceConsumerDeployment=deployment.SomeIpServiceConsumerDeployment,
        SomeIpServiceProviderDeployment=deployment.SomeIpServiceProviderDeployment,
        info=Information,
        Ints=Ints,
        AllTypes=AllTypes,
    )
)
