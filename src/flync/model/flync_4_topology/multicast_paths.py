import logging
from typing import List

import pydantic
from pydantic import Field, PrivateAttr, ValidationError
from pydantic.networks import IPvAnyAddress
from pydantic_extra_types.mac_address import MacAddress

import flync.core.utils.base_utils as utils
from flync.core.base_models.base_model import FlyncBaseModel
from flync.core.utils.constants import Colors as color


class MulticastPath(FlyncBaseModel):
    """
    Represents a single multicast path in detail.

    Describes how multicast traffic is sent from a source interface
    to one or more destination interfaces, including VLAN tagging and
    the multicast address.

    Parameters
    ----------
    vlan : int
        VLAN ID over which the multicast traffic is sent (0-4095).

    address : :class:`IPvAnyAddress` or :class:`MacAddress`
        Multicast address for this path (IPv4, IPv6, or MAC).

    src_interface : str
        Name of the source controller interface that originates the
        multicast.

    dst_interface : list of str
        Names of destination controller interfaces that receive the
        multicast.

    Private Attributes
    ------------------
    _connected_component : object, optional
        Internal reference to the connected component for this
        multicast path.
    """

    vlan: int = Field(..., ge=0, le=4095)  # Optional for untagged, or 0
    address: IPvAnyAddress | MacAddress = pydantic.Field()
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
    Represents the system-wide multicast paths.

    This model aggregates all source and destination pairs that define
    each multicast route in the system.

    Parameters
    ----------
    paths : list of :class:`MulticastPath`
        Instances representing individual multicast paths in the system.
    """

    paths: list[MulticastPath]

    @classmethod
    def load_from_folder(cls, path_topology):
        logger = logging.getLogger(cls.__name__).getChild("load_from_folder")
        logger.info("Loading Multicast Paths")
        path_yaml = path_topology / "multicast_paths.flync.yml"
        try:
            multicast_paths = utils.read_yaml(path_yaml)
            multicast_paths = cls.model_validate(multicast_paths)
            logger.info("Successfully loaded Multicast Paths")
            return multicast_paths
        except (ValueError, ValidationError) as e:
            logging.warning(
                f"{color.ORANGE.value} Validation error in Multicast Config. "
                f"Not adding to topology. {e} {color.RESET.value}"
            )
        except FileNotFoundError as e:
            logging.warning(f"{color.ORANGE.value}{e}{color.RESET.value}")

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
                    f"Error validating multicast path, Address {address}. "
                    f"Source Interface {src_interface} "
                    f"should exist in the system. "
                )
            for interface in dst_interfaces:
                if interface not in all_interface:
                    raise ValueError(
                        f"Error validating multicast path, Address {address}. "
                        f"Destination Interface {interface} "
                        f"should exist in the system. "
                    )
            src_interface = flync.get_interface_by_name(src_interface)
            all_src_vlans = []
            for vint in src_interface.virtual_interfaces:
                all_src_vlans.append(vint.vlanid)
            if vlan not in all_src_vlans:
                raise ValueError(
                    f"Error validating multicast path, VLAN {vlan} "
                    f"not present in {src_interface.name}"
                )
            for interface in dst_interfaces:
                dst_interface = flync.get_interface_by_name(interface)
                all_dst_vlans = []
                for vint in dst_interface.virtual_interfaces:
                    all_dst_vlans.append(vint.vlanid)
                    if vint.vlanid == vlan:
                        if address not in vint.multicast:
                            raise ValueError(
                                f"Error validating multicast path, "
                                f"Address {address}. "
                                f"Address not configured in destination "
                                f"interface {dst_interface.name}. "
                            )
                if vlan not in all_dst_vlans:
                    raise ValueError(
                        f"Error validating multicast path, VLAN {vlan} "
                        f"not present in {dst_interface.name}"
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
                        f"Error validating multicast path. "
                        f"No path exists from {src_interface.name} to "
                        f"{dst_interface.name}. "
                        f"Configure the multicast in switches and "
                        f"controllers correctly."
                    )
            connected_components.pop(0)
            mcast_path._connected_component = connected_components
            # Build the part that lists all components
            components_str = " ---> ".join(
                comp.name for comp in connected_components
            )

            # One‑line log message
            logging.info(
                f"Multicast Path validated {address}  {components_str}"
            )
