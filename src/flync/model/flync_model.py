import logging
import typing
from typing import List, Tuple, Optional

import pydantic

from flync.core.base_models.base_model import FlyncBaseModel
from flync.model.flync_4_ecu.controller import Controller  # noqa F401
from flync.model.flync_4_ecu.controller import ControllerInterface  # noqa F401
from flync.model.flync_4_ecu.controller import VirtualControllerInterface
from flync.model.flync_4_ecu.ecu import Ecu
from flync.model.flync_4_ecu.phy import BaseT1, BaseT1S, BaseT  # noqa F401
from flync.model.flync_4_ecu.phy import Mii, Rmii, Sgmii, Rgmii  # noqa F401
from flync.model.flync_4_ecu.phy import Xfi  # noqa F401
from flync.model.flync_4_ecu.port import EcuPort
from flync.model.flync_4_ecu.switch import VlanEntry
from flync.model.flync_4_ecu.switch import Switch  # noqa F401
from flync.model.flync_4_general_configuration.flync_general import (
    FlyncGeneralConfig,
)
from flync.model.flync_4_metadata.metadata import SystemMetadata
from flync.model.flync_4_topology.system_topology import FlyncTopology
from flync.model.flync_4_vsm.vsm import VsmConfig
from flync.core.utils.constants import Colors as color


class FlyncModel(FlyncBaseModel):
    """
    Represents the top-level FLYNC configuration model for a system.

    This model aggregates all ECUs, system topology, metadata, and
    general configuration settings for the entire system.

    Parameters
    ----------
    ecus : list of :class:`~flync.model.flync_4_ecu.ecu.Ecu`
        List of ECU definitions included in the system.

    topology : \
    :class:`~flync.model.flync_4_topology.system_topology.FlyncTopology`
        The system-wide topology including external ECU connections
        and optional multicast paths.

    metadata : :class:`~flync.model.flync_4_metadata.metadata.SystemMetadata`
        System-level metadata including OEM, platform, and hardware/software
        information.

    general : \
    :class:`~flync.model.flync_4_general_configuration.\
    flync_general.FlyncGeneralConfig`, optional
        Optional general configuration settings applicable system-wide.
    """

    ecus: List[Ecu]
    topology: FlyncTopology
    metadata: SystemMetadata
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
                f"{color.RED.value} General config not defined. "
                f"Cannot validate the VSM Config {color.RESET.value}"
            )
            return self
        VsmConfig.validate(self.ecus, self.general.states)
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
        info: "SystemMetadata",
    ):
        return cls(
            general=general, ecus=ecus, topology=flync_topology, metadata=info
        )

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
