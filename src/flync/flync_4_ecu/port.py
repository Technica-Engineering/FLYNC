from pydantic import PrivateAttr
from typing import Optional, Union, Literal, ClassVar, Dict, TYPE_CHECKING
if TYPE_CHECKING:
    from flync.flync_4_ecu.ecu import Ecu
import pydantic
from flync.base_model import FlyncBaseModel
from flync.flync_4_ecu.phy import Mii, Rmii, Sgmii, Rgmii, BaseT1, BaseT1S
import os

class EcuPort(FlyncBaseModel):
    _INSTANCES: ClassVar[Dict[str, "EcuPort"]] = PrivateAttr(default={})
    _FOLDER_NAME: ClassVar[str] = 'Ports'
    type: Literal['Port'] = 'Port'
    name: str
    mdi_config: Union[BaseT1, BaseT1S] = pydantic.Field(default_factory=BaseT1, discriminator='mode')
    mii_config: Optional[Union[Mii, Rmii, Sgmii, Rgmii]] = pydantic.Field(default=None, discriminator='type')
    _ecu: 'Ecu' = pydantic.PrivateAttr(default=None)

    @property
    def ecu(self) -> 'Ecu':
        return self._ecu

    def validate(self, ecu: 'Ecu'):
        self._ecu = ecu

    def model_post_init(self, __context):
        EcuPort._INSTANCES[self.name] = self
        return super().model_post_init(__context)

    @classmethod
    def parse_folder(cls, root):
        os.path.join(root, cls._FOLDER_NAME)