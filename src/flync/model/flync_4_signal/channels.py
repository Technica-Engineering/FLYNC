from pydantic import Field

# import logging
from typing import Optional
from flync.core.base_models.base_model import FlyncBaseModel
from flync.core.base_models import UniqueName
from flync.model.flync_4_signal.can import CanBus
import flync.core.utils.base_utils as utils


class Channel(FlyncBaseModel, UniqueName):
    """
    Represents a communication channel used to transport messages over a
    specific automotive bus protocol (e.g., CAN, LIN, nPDU-based Ethernet).
    A channel acts as a logical grouping of frames or PDUs associated with
    one physical or virtual bus in the system.

    Parameters
    ----------
    name : str
        Human-readable unique name of the communication channel.

    description : str, optional
        Optional description of the channel's purpose, topology, or usage
        context.

    protocol : :class:`~flync.model.flync_4_signal.can.CanBus`
        The bus protocol handled by this channel. Currently limited to CAN.
    """

    name: str = Field()
    description: Optional[str] = Field(default=None)
    protocol: CanBus = Field()

    @classmethod
    def load_from_folder(cls, channel_file):
        # logger = logging.getLogger(cls.__name__).getChild("load_from_folder")
        return utils.read_yaml(channel_file)
