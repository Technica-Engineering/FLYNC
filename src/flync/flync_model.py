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
if TYPE_CHECKING:
    from flync.flync_4_ecu.ecu import Ecu
    from flync.flync_4_topology.system_topology import SystemTopology
    from flync.flync_4_someip import ServiceInterface


# BASE CLASS FOR FLYNC MODEL
class FlyncModel(FlyncBaseModel):
    ecus: List['Ecu']
    system_topology: 'SystemTopology'
    someip_services: List['ServiceInterface'] \
        = pydantic.Field(
            default=[], 
            description="contains all the SOME/IP service interfaces")

    _EXCLUDED_NAME_CHECK_CLASSES: Tuple[type, ...] = (VirtualControllerInterface, VlanEntry)

    @pydantic.model_validator(mode='after')
    def post_validation(self, info):
        """
        allows the children attributes to access ._ecu
        """
        self.system_topology.validate(self)
        return self

    @pydantic.model_validator(mode='after')
    def validate_name_uniqueness(self):
        seen_names: Set[Any] = set()
        duplicates: List[str] = []

        def collect(obj):
            if isinstance(obj, list):
                for item in obj:
                    collect(item)
            elif isinstance(obj, dict):
                for value in obj.values():
                    collect(value)
            elif hasattr(obj, '__dict__'):
                # Skip certain classes for name check
                if not isinstance(obj, self._EXCLUDED_NAME_CHECK_CLASSES):
                    if hasattr(obj, 'name'):
                        name = getattr(obj, 'name')
                        if name in seen_names:
                            duplicates.append(f"Duplicate name: {name}")
                        else:
                            seen_names.add(name)
                for value in obj.__dict__.values():
                    collect(value)

        collect(self.ecus)
        collect(self.system_topology)

        if duplicates:
            raise ValueError(f"Duplicate values found: {', '.join(duplicates)}")


    @classmethod
    def from_ecus_and_topology(cls, ecus: List['Ecu'], system_topology: 'SystemTopology'):
        """Create a FlyncModel instance from ECUs and topology."""
        return cls.model_construct(ecus=ecus, system_topology=system_topology)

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
    
    def get_all_ecu_ports(self) -> typing.List['EcuPort']:
        """Return a list of all ECU ports"""
        ecu_ports = []
        for ecu in self.ecus:
            ecu_ports.extend(ecu.get_all_ports())
        return ecu_ports
    
    def get_all_ecu_ports_by_name(self) -> typing.Dict[str, 'EcuPort']:
        return { e.name: e for e in self.get_all_ecu_ports() }

    def get_interfaces_for_ecu(self, ecu_name: str):
        """Return a list of all interfaces for a given ECU."""
        ecu = self.get_ecu_by_name(ecu_name)
        if ecu:
            return [iface.name for controller in ecu.controllers for iface in controller.interfaces]
        return []

    def get_system_topology_info(self):
        """Return system topology details."""
        return self.system_topology.model_dump()


# ENUM DUMPER CLASS

class EnumDumper(yaml.Dumper):
    def represent_data(self, data):
        if isinstance(data, Enum):  # Convert Enum to its value
            return self.represent_data(data.value)
        return super().represent_data(data)
    def increase_indent(self, flow=False, indentless=False):
        # Ensure consistent indentation for nested structures
        return super(EnumDumper, self).increase_indent(flow, False)


from flync.flync_4_ecu.ecu import Ecu
from flync.flync_4_topology.system_topology import SystemTopology
from flync.flync_4_someip.service_interface import ServiceInterface

res = FlyncModel.model_rebuild(
    _types_namespace = dict(
        Ecu=Ecu,
        EcuPort=EcuPort,
        SystemTopology=SystemTopology,
        ServiceInterface=ServiceInterface
    )
)

__all__ = [
    "Ecu",
    "SystemTopology",
    "ServiceInterface"
]