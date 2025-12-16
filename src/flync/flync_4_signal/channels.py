from pydantic import Field
import logging
from typing import Optional, Union
from flync.base_model import FlyncBaseModel
from flync.helper_models import UniqueName
from flync.flync_4_signal.can import CANBus
from flync.flync_4_signal.ethernet_npdu import NPduContainer
import utils.base_utils as utils


class Channel(FlyncBaseModel, UniqueName):
    """
    Represents a communication channel used to transport messages over a specific
    automotive bus protocol (e.g., CAN, LIN, nPDU-based Ethernet). A channel acts as a logical grouping of frames or PDUs
    associated with one physical or virtual bus in the system.

    **Parameters**:
        - **name** (str): Human-readable unique name of the communication channel.
        - **description** (str | None): Optional description of the channel's purpose, topology, or usage context.
        - **protocol** (:class:`~flync.flync_4_signal.can.CANBus` | :class:`~flync.flync_4_signal.ethernet_npdu.NPduContainer`): The bus protocol handled by this channel. Currently limited to CAN, but designed to be extended to support LIN and Ethernet-based nPDU communication in future versions.
    """

    name: str
    description: Optional[str] = Field(default=None)
    protocol: CANBus | NPduContainer

    @classmethod
    def load_from_folder(cls, channel_file):
        logger = logging.getLogger(cls.__name__).getChild("load_from_folder")
        return utils.read_yaml(channel_file)
