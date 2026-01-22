# import logging
from typing import (
    TYPE_CHECKING,
    ClassVar,
    Dict,
    List,
    Literal,
    Optional,
    Union,
)

from pydantic import PrivateAttr

if TYPE_CHECKING:
    from flync.model.flync_4_ecu.ecu import Ecu

import os

import pydantic

import flync.core.utils.base_utils as utils
from flync.core.base_models.base_model import (
    FlyncBaseModel,
    register_flync_model,
)
from flync.model.flync_4_ecu.phy import (
    BaseT,
    BaseT1,
    BaseT1S,
    Mii,
    Rgmii,
    Rmii,
    Sgmii,
    Xfi,
)
from flync.core.base_models import UniqueName


@register_flync_model(pattern="*ecus/*/ports", mandatory=True)
class EcuPort(FlyncBaseModel, UniqueName):
    """
    Represents an ECU port and its configuration.

    This class encapsulates both the media-dependent (MDI) and
    media-independent (MII) interface configurations for a port.

    Parameters
    ----------
    name : str
        Name of the ECU port.

    mdi_config : :class:`~flync.model.flync_4_ecu.phy.BaseT1` or \
    :class:`~flync.model.flync_4_ecu.phy.BaseT1S`
        Media-dependent interface configuration, such as BASE-T1 or
        BASE-T1S.

    mii_config : :class:`~flync.model.flync_4_ecu.phy.Mii` or \
    :class:`~flync.model.flync_4_ecu.phy.Rmii` or \
    :class:`~flync.model.flync_4_ecu.phy.Sgmii` or \
    :class:`~flync.model.flync_4_ecu.phy.Rgmii`, optional
        Media-independent interface configuration, such as MII or RMII.
    """

    _INSTANCES: ClassVar[Dict[str, "EcuPort"]] = PrivateAttr(default={})
    _FOLDER_NAME: ClassVar[str] = "Ports"
    _type: Literal["ecu_port"] = PrivateAttr()
    name: str
    mdi_config: Union[BaseT1, BaseT1S, BaseT] = pydantic.Field(
        default_factory=BaseT1,
        discriminator="mode",
        description="how to use this",
    )
    mii_config: Optional[Union[Mii, Rmii, Sgmii, Rgmii, Xfi]] = pydantic.Field(
        default=None, discriminator="type"
    )
    _ecu: "Ecu" = pydantic.PrivateAttr(default=None)

    @property
    def ecu(self) -> "Ecu":
        return self._ecu

    def validate(self, ecu: "Ecu"):
        self._ecu = ecu

    def model_post_init(self, __context):
        EcuPort._INSTANCES[self.name] = self
        self._type = "ecu_port"
        return super().model_post_init(__context)

    @classmethod
    def parse_folder(cls, root):
        os.path.join(root, cls._FOLDER_NAME)

    def get_connected_components(self, flync):
        """
        Return the component connected  to the controller interface.
        """
        comp_list = []
        for ecu in flync.ecus:
            for connection in ecu.topology.connections:
                if (
                    connection.root.type == "ecu_port_to_controller_interface"
                    and connection.root.ecu_port_name == self.name
                ):
                    comp_list.append(connection.root._iface)
                elif (
                    connection.root.type == "ecu_port_to_switch_port"
                    and connection.root.ecu_port_name == self.name
                ):
                    comp_list.append(connection.root._switch_port)
                else:
                    continue
        # TODO: can an ECU port be there without being connected to anything?
        for connection in flync.topology.system_topology.connections:
            if connection.ecu1_port_name == self.name:
                comp_list.append(connection._ecu2_port)
            elif connection.ecu2_port_name == self.name:
                comp_list.append(connection._ecu1_port)
        return comp_list

    @classmethod
    def load_from_folder(cls, ecu_ports_path) -> List["EcuPort"]:

        # logger = logging.getLogger(cls.__name__).getChild("load_from_folder")

        yaml_files = utils.get_yaml_paths(ecu_ports_path)
        # FIXME this should be a validation rule
        if len(yaml_files) > 1:
            raise ValueError("Multiple ECU port files found ")

        data = utils.read_yaml(yaml_files[0])
        ecu_ports = data.get("ports", [])
        validated_ecu_ports = [cls.model_validate(port) for port in ecu_ports]
        return validated_ecu_ports
