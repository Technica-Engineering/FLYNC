import typing
from typing import Tuple, List, Set, Any, TYPE_CHECKING
from enum import Enum
import pydantic
import yaml
from flync.base_model import FlyncBaseModel
from flync.flync_4_tsn.timesync import *
from flync.flync_4_tsn.qos import *
from flync.flync_4_ecu.phy import *
from flync.flync_4_ecu.port import *
from flync.flync_4_ecu.controller import *
from flync.flync_4_ecu.switch import *
from flync.flync_4_ecu.internal_topology import *
from flync.flync_4_ecu.switch import Switch
from flync.flync_4_metadata.info import MetadataFlync
from flync.flync_4_someip.service_interface import SomeIPConfig
from flync.flync_4_general_configuration.flync_general import FlyncGeneralConfig
from flync.flync_4_vsm.vsm import VSMConfig
from flync.flync_4_someip.service_interface import SomeIPConfig
from flync.flync_4_general_configuration.flync_general import FlyncGeneralConfig
from flync.flync_4_vsm.vsm import VSMConfig
from flync.flync_4_ecu.ecu import Ecu
from flync.flync_4_topology.system_topology import SystemTopology
from flync.flync_4_someip import SomeIPConfig
from flync.flync_4_topology.system_topology import FlyncTopology

RED = "\033[91m"  # bright red ( validation error in one of the system level directory while loading the model)
YELLOW = "\033[93m"  # bright yellow( Details about the validation error in any of the component. For e.g. ecu or controloller)
GREEN = "\033[92m"  # bright green
ORANGE = "\033[38;5;208m"  # orange (256‑color mode) (Validation error that are warnings and skip the parsing of that component and skips to the next without actually breaking the model)
RESET = "\033[0m"  # reset to default terminal colour


class FlyncModel(FlyncBaseModel):
    ecus: List[Ecu]
    topology: FlyncTopology
    metadata: MetadataFlync
    general: Optional[FlyncGeneralConfig] = pydantic.Field(default=None)

    _EXCLUDED_NAME_CHECK_CLASSES: Tuple[type, ...] = (
        VirtualControllerInterface,
        VlanEntry,
    )

    @pydantic.model_validator(mode="after")
    def post_validation(self, info):
        """
        allows the children attributes to access ._ecu
        """
        self.topology.system_topology.validate(self)
        if self.topology.multicast_paths is not None:
            self.topology.multicast_paths.validate(self)
        return self

    @pydantic.model_validator(mode="after")
    def validate_vsm(self):
        """
        validates the VSM config for the system
        """
        if not self.general:
            logging.warning(
                f"{RED} General config not defined. Cannot validate the VSM Config {RESET}"
            )
            return self
        VSMConfig.validate(self.ecus, self.general.states)
        return self

    @pydantic.model_validator(mode="after")
    def validate_ips(self):
        """
        validates the VSM config for the system
        """
        Ecu.validate(self.ecus)
        return self

    @classmethod
    def build_model(
        cls,
        general: "FlyncGeneralConfig",
        ecus: List["Ecu"],
        flync_topology: "FlyncTopology",
        info: "MetadataFlync",
    ):
        return cls(general=general, ecus=ecus, topology=flync_topology, metadata=info)

    def get_all_ecus(self):
        """Return a list of all ECU names."""
        return [ecu.name for ecu in self.ecus]

    def get_ecu_by_name(self, ecu_name: str):
        """Retrieve an ECU by name."""
        for ecu in self.ecus:
            if ecu.name == ecu_name:
                return ecu
        return None  # Return None if not found

    def get_all_controllers(self):
        """Return a list of all controllers in all ECUs."""
        controllers = []
        for ecu in self.ecus:
            controllers.extend(ecu.controllers)
        return controllers

    def get_all_ecu_ports(self) -> typing.List["EcuPort"]:
        """Return a list of all ECU ports"""
        ecu_ports = []
        for ecu in self.ecus:
            ecu_ports.extend(ecu.get_all_ports())
        return ecu_ports

    def get_all_ecu_ports_by_name(self) -> typing.Dict[str, "EcuPort"]:
        return {e.name: e for e in self.get_all_ecu_ports()}

    def get_interface_by_name(self, name):
        return next(
            (
                interface
                for interface in self.get_all_interfaces()
                if interface.name == name
            ),
            None,
        )

    def get_all_interfaces(self):
        return [
            iface
            for controller in self.get_all_controllers()
            for iface in controller.interfaces
        ]

    def get_all_interfaces_names(self):
        """Return all the controller interface names"""
        all_interfaces = []
        for ecu in self.get_all_ecus():
            all_interfaces.extend(self.get_interfaces_for_ecu(ecu))
        return all_interfaces

    def get_interfaces_for_ecu(self, ecu_name: str):
        """Return a list of all interfaces for a given ECU."""
        ecu = self.get_ecu_by_name(ecu_name)
        if ecu:
            return [
                iface.name
                for controller in ecu.controllers
                for iface in controller.interfaces
            ]
        return []

    def get_system_topology_info(self):
        """Return system topology details."""
        return self.system_topology.model_dump()
