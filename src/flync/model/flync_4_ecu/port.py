from typing import (
    TYPE_CHECKING,
    ClassVar,
    Dict,
    List,
    Literal,
    Optional,
)

from pydantic import PrivateAttr, Field, model_validator

if TYPE_CHECKING:
    from flync.model.flync_4_ecu.ecu import ECU

import os

import flync.core.utils.base_utils as utils
from flync.core.base_models import UniqueName
from flync.core.base_models.base_model import (
    FLYNCBaseModel,
    register_flync_model,
)
from flync.model.flync_4_ecu.phy import (
    BASET,
    BASET1,
    BASET1S,
    MII,
    RGMII,
    RMII,
    SGMII,
    XFI,
)


@register_flync_model(pattern="*ecus/*/ports", mandatory=True)
class ECUPort(FLYNCBaseModel, UniqueName):
    """
    Represents an ECU port and its configuration.

    This class encapsulates both the media-dependent (MDI) and
    media-independent (MII) interface configurations for a port.

    Parameters
    ----------
    name : str
        Name of the ECU port.

    mdi_config : :class:`~flync.model.flync_4_ecu.phy.BASET1` or \
    :class:`~flync.model.flync_4_ecu.phy.BASET1S`
        Media-dependent interface configuration, such as BASE-T1 or
        BASE-T1S.

    mii_config : :class:`~flync.model.flync_4_ecu.phy.MII` or \
    :class:`~flync.model.flync_4_ecu.phy.RMII` or \
    :class:`~flync.model.flync_4_ecu.phy.SGMII` or \
    :class:`~flync.model.flync_4_ecu.phy.RGMII`, optional
        Media-independent interface configuration, such as MII or RMII.
    """

    _INSTANCES: ClassVar[Dict[str, "ECUPort"]] = PrivateAttr(default={})
    _FOLDER_NAME: ClassVar[str] = "Ports"
    _type: Literal["ecu_port"] = PrivateAttr()
    name: str = Field()
    mdi_config: BASET1 | BASET1S | BASET = Field(
        default_factory=BASET1,
        discriminator="mode",
        description="how to use this",
    )
    mii_config: Optional[MII | RMII | SGMII | RGMII | XFI] = Field(
        default=None, discriminator="type"
    )
    _ecu: "ECU" = PrivateAttr(default=None)

    def get_type(self):
        return self._type

    @property
    def ecu(self) -> "ECU":
        return self._ecu

    def model_post_init(self, __context):
        ECUPort._INSTANCES[self.name] = self
        self._type = "ecu_port"
        return super().model_post_init(__context)

    @classmethod
    def parse_folder(cls, root):
        os.path.join(root, cls._FOLDER_NAME)

    @model_validator(mode="after")
    def verify_mdi_and_mii_config_have_same_speed(self):
        """
        Ensure that, when both MII and MDI configurations
        are present, their ``speed`` fields match.

        """

        if (
            self.mii_config is not None
            and self.mii_config.speed != self.mdi_config.speed
        ):
            raise ValueError(
                f"MII and MDI config should have the same speed "
                f"in ECU Ports. Port {self.name}"
            )
        return self

    def get_internal_connected_component(self, ecus):
        """
        Return the component connected  to the controller interface.
        """
        comp = None
        for ecu in ecus:
            for connection in ecu.topology.connections:
                if (
                    connection.root.type == "ecu_port_to_controller_interface"
                    and connection.root.ecu_port_name == self.name
                ):
                    comp = connection.root._iface
                elif (
                    connection.root.type == "ecu_port_to_switch_port"
                    and connection.root.ecu_port_name == self.name
                ):
                    comp = connection.root._switch_port
                else:
                    continue
        return comp

    def get_connected_components(self, flync):
        """
        Return the component connected  to the controller interface.
        """
        comp_list = []
        comp_list.append(self.get_internal_connected_component(flync.ecus))
        for connection in flync.topology.system_topology.connections:
            if connection.ecu1_port_name == self.name:
                comp_list.append(connection._ecu2_port)
            elif connection.ecu2_port_name == self.name:
                comp_list.append(connection._ecu1_port)
        return comp_list

    @classmethod
    def load_from_folder(cls, ecu_ports_path) -> List["ECUPort"]:

        # logger = logging.getLogger(cls.__name__).getChild("load_from_folder")

        yaml_files = utils.get_yaml_paths(ecu_ports_path)
        # FIXME this should be a validation rule
        if len(yaml_files) > 1:
            raise ValueError("Multiple ECU port files found ")

        data = utils.read_yaml(yaml_files[0])
        ecu_ports = data.get("ports", [])
        validated_ecu_ports = [cls.model_validate(port) for port in ecu_ports]
        return validated_ecu_ports
