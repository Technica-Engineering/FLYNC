from pydantic import (
    BaseModel,
    field_validator,
    Field,
    ConfigDict,
    PrivateAttr,
    model_validator,
    ValidationError,
)
import typing
import logging
from typing import List, TYPE_CHECKING, Union
import pydantic
import yaml
from pathlib import Path
from ipaddress import IPv4Address, IPv6Address
from flync.base_model import FlyncBaseModel
from flync.flync_4_ecu.port import EcuPort


RED = "\033[91m"  # bright red ( validation error in one of the system level directory while loading the model)
YELLOW = "\033[93m"  # bright yellow( Details about the validation error in any of the component. For e.g. ecu or controloller)
GREEN = "\033[92m"  # bright green
ORANGE = "\033[38;5;208m"  # orange (256‑color mode) (Validation error that are warnings and skip the parsing of that component and skips to the next without actually breaking the model)
RESET = "\033[0m"  # reset to default terminal colour


class MulticastPath(FlyncBaseModel):
    """
    Describes a single multicast path in detail.

    **Parameters**
        - **vlan** (int): The VLAN ID over which the multicast traffic is sent.
        - **address** (Union[:class:`IPv6Address`, :class:`IPv4Address`, str]):  The multicast address for this path.  It can be an IPv6 address,
        an IPv4 address, or a plain string representation.
        - **src_interface** (str): The source controller interface that originates the
        multicast.
        - **dst_interface** (str): The destination controller interface that receives
        (sinks) the multicast.
    """

    vlan: int = Field(..., ge=0, le=4095)  # Optional for untagged, or 0
    address: Union[IPv6Address, IPv4Address, str] = pydantic.Field()
    src_interface: str = pydantic.Field()
    dst_interface: List[str] = pydantic.Field()
    _connected_component = PrivateAttr()

    def get_components(self):
        return self._connected_component

    def get_switch_ports(self):
        switch_ports_list = []
        for comp in self._connected_component:
            if comp._type == "switch_port":
                switch_ports_list.append(comp)
        return switch_ports_list

    def get_controller_interfaces(self):
        controller_interfaces = []
        for comp in self._connected_component:
            if comp._type == "controller_interface":
                controller_interfaces.append(comp)
        return controller_interfaces

    def get_ecu_ports(self):
        ecu_port_list = []
        for comp in self._connected_component:
            if comp._type == "ecu_port":
                ecu_port_list.append(comp)
        return ecu_port_list


class MulticastConfig(FlyncBaseModel):
    """
    Represents the system‑wide multicast paths, i.e. the collection of
    source‑ and destination‑host pairs that define each multicast route.

    **Parameters**
        - **paths** (List[:class:`multicast_path`]):  
        A list of :class:`multicast_path` instances that describe the
        individual multicast paths in the system.
    """

    paths: list[MulticastPath]

    @classmethod
    def load_from_folder(cls, path_topology):
        logger = logging.getLogger(cls.__name__).getChild("load_from_folder")

        logger.info(f"Loading Multicast Paths")

        path_yaml = path_topology / "multicast_paths.yml"
        if path_yaml.exists():
            with open(path_yaml, "r", encoding="utf-8") as file:
                multicast_paths = yaml.load(file, yaml.SafeLoader)
                try:
                    multicast_paths = cls.model_validate(multicast_paths)
                    logger.info(f"\Successfully loaded Multicast Paths")
                    return multicast_paths
                except (ValueError, ValidationError) as e:
                    logging.warning(
                        f"{ORANGE} Validation error in Multicast COnfig. Not adding to topology. {e} {RESET}"
                    )
        else:
            return None

    @staticmethod
    def validate(flync):
        # Verify that the src_interface is a real interface.
        all_interface = flync.get_all_interfaces_names()

        for mcast_path in flync.topology.multicast_paths.paths:
            src_interface = mcast_path.src_interface
            dst_interfaces = mcast_path.dst_interface
            vlan = mcast_path.vlan
            address = mcast_path.address
            if src_interface not in all_interface:
                raise ValueError(
                    f"Error validating multicast path, Address {address}. Source Interface {src_interface} should exist in the system. "
                )
            for interface in dst_interfaces:
                if interface not in all_interface:
                    raise ValueError(
                        f"Error validating multicast path, Address {address}. Destination Interface {interface} should exist in the system. "
                    )
            src_interface = flync.get_interface_by_name(src_interface)
            all_src_vlans = []
            for vint in src_interface.virtual_interfaces:
                all_src_vlans.append(vint.vlanid)
            if vlan not in all_src_vlans:
                raise ValueError(
                    f"Error validating multicast path, VLAN {vlan} not present in {src_interface.name}"
                )
            for interface in dst_interfaces:
                dst_interface = flync.get_interface_by_name(interface)
                all_dst_vlans = []
                for vint in dst_interface.virtual_interfaces:
                    all_dst_vlans.append(vint.vlanid)
                    if vint.vlanid == vlan:
                        if address not in vint.multicast:
                            raise ValueError(
                                f"Error validating multicast path, Address {address}. Address not configured in destination interface {dst_interface.name}. "
                            )
                if vlan not in all_dst_vlans:
                    raise ValueError(
                        f"Error validating multicast path, VLAN {vlan} not present in {dst_interface.name}"
                    )

            # Try to find a path from source to destination interface

            connected_components = []
            direct_conn = src_interface.get_connected_components(flync)
            src_ctrl = src_interface.get_controller(flync)

            new_connected_components = [direct_conn]
            connected_components.append(src_interface)
            while len(new_connected_components) != 0:
                new_list = []
                for comp in new_connected_components:
                    if comp._type == "switch_port":

                        conn = comp.get_connected_components(flync)
                        if (
                            conn not in connected_components
                            and conn not in new_connected_components
                        ):
                            new_list.append(conn)
                        switch = comp.get_switch(flync)
                        mcast_ports = comp.get_multicast_connected_ports(
                            address, switch
                        )
                        for sport in mcast_ports:
                            sport_obj = switch.get_port_by_name(sport)
                            if (
                                sport_obj not in connected_components
                                and sport_obj not in new_connected_components
                                and sport_obj.name != comp.name
                            ):
                                new_list.append(sport_obj)

                    if comp._type == "controller_interface":
                        conn = comp.get_connected_components(flync)
                        if (
                            conn not in connected_components
                            and conn not in new_connected_components
                        ):
                            new_list.append(conn)
                        all_interfaces = comp.get_other_interfaces(flync)
                        for iface in all_interfaces:
                            if (
                                iface not in connected_components
                                and iface.name != comp.name
                                and conn not in new_connected_components
                            ):
                                new_list.append(iface)
                    if comp._type == "ecu_port":
                        conn = comp.get_connected_components(flync)
                        for conn1 in conn:
                            if (
                                conn1 not in connected_components
                                and conn not in new_connected_components
                            ):
                                new_list.append(conn1)
                connected_components.extend(new_connected_components)
                new_connected_components = new_list
            for interface in dst_interfaces:
                dst_interface = flync.get_interface_by_name(interface)
                if dst_interface not in connected_components:
                    raise ValueError(
                        f"Error validating multicast path. No path exists from {src_interface.name} to {dst_interface.name}. Configure the multicast in switches and controllers correctly."
                    )
            connected_components.pop(0)
            mcast_path._connected_component = connected_components
            # Build the part that lists all components
            components_str = " ---> ".join(comp.name for comp in connected_components)

            # One‑line log message
            logging.info(f"Multicast Path validated {address}  {components_str}")
