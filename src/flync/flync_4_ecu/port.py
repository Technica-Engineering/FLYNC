from pydantic import PrivateAttr
from typing import Optional, Union, Literal, ClassVar, Dict, TYPE_CHECKING

if TYPE_CHECKING:
    from flync.flync_4_ecu.ecu import Ecu
import pydantic
from flync.base_model import FlyncBaseModel, register_flync_model
from flync.flync_4_ecu.phy import Mii, Rmii, Sgmii, Rgmii, BaseT1, BaseT1S, BaseT
import os
from flync.helper_models import UniqueName


@register_flync_model(pattern="*ecus/*/ports", mandatory=True)
class EcuPort(FlyncBaseModel, UniqueName):
    """
    Represents an ECU  Port and its configuration.

    This class encapsulates both the media-dependent (MDI) and media-independent (MII) interface configurations for a port.

    **Parameters**:
        - **name** (str): Name of the ECU Port.
        - **mdi_config** (:class:`~flync.flync_4_ecu.phy.BaseT1` | :class:`~flync.flync_4_ecu.phy.BaseT1S`): Media-Dependent Interface configuration (e.g., BASE-T1 or BASE-T1S).
        - **mii_config** (:class:`~flync.flync_4_ecu.phy.Mii` | :class:`~flync.flync_4_ecu.phy.Rmii` | :class:`~flync.flync_4_ecu.phy.Sgmii` | :class:`~flync.flync_4_ecu.phy.Rgmii` | None): Media-Independent Interface configuration (e.g., MII or RMII).
    """

    model_config = {"extra": "forbid"}
    _INSTANCES: ClassVar[Dict[str, "EcuPort"]] = PrivateAttr(default={})
    _FOLDER_NAME: ClassVar[str] = 'Ports'
    _type: Literal['ecu_port'] = PrivateAttr()
    name: str
    mdi_config: Union[BaseT1, BaseT1S, BaseT] = pydantic.Field(
        default_factory=BaseT1, discriminator="mode", description="how to use this"
    )
    mii_config: Optional[Union[Mii, Rmii, Sgmii, Rgmii]] = pydantic.Field(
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
        self._type = 'ecu_port'
        return super().model_post_init(__context)

    @classmethod
    def parse_folder(cls, root):
        os.path.join(root, cls._FOLDER_NAME)
    
    def get_connected_components(self,flync):
        """
        Return the component connected  to the controller interface.
        """       
        comp_list = []
        for ecu in flync.ecus:
            for connection in ecu.topology.connections:
                if connection.root.type == 'ecu_port_to_controller_interface' and connection.root.ecu_port_name == self.name:
                    comp_list.append(connection.root._iface)
                elif connection.root.type == 'ecu_port_to_switch_port' and connection.root.ecu_port_name == self.name:
                    comp_list.append(connection.root._switch_port)
                else:
                    continue
        #### can an ECU port be there without being connected to anything???????
        for connection in flync.system_topology.connections:
            if connection.ecu1_port_name == self.name:
                comp_list.append(connection._ecu2_port)
            elif connection.ecu2_port_name == self.name:
                comp_list.append(connection._ecu1_port)
        return comp_list
        

