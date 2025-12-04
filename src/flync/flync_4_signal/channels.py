from pydantic import (
    BaseModel,
    field_validator,
    Field,
    ConfigDict,
    PrivateAttr,
    model_validator,
    ValidationError,
)
import logging, yaml
from typing import List, Optional, Union, Literal, ClassVar, Dict, TYPE_CHECKING

if TYPE_CHECKING:
    from flync.flync_4_ecu.ecu import Ecu
from flync.base_model import FlyncBaseModel
from flync.helper_models import UniqueName
from flync.flync_4_signal.can import CANBus

RED = "\033[91m"  # bright red ( validation error in one of the system level directory while loading the model)
YELLOW = "\033[93m"  # bright yellow( Details about the validation error in any of the component. For e.g. ecu or controloller)
GREEN = "\033[92m"  # bright green
ORANGE = "\033[38;5;208m"  # orange (256‑color mode) (Validation error that are warnings and skip the parsing of that component and skips to the next without actually breaking the model)
RESET = "\033[0m"  # reset to default terminal colour


class Channel(FlyncBaseModel, UniqueName):
    """
    Represents a communication channel used to transport messages over a specific
    automotive bus protocol (e.g., CAN, LIN, nPDU-based Ethernet). A channel acts as a logical grouping of frames or PDUs
    associated with one physical or virtual bus in the system.

    **Parameters**:
        - **name** (str): Human-readable unique name of the communication channel.
        - **description** (str | None): Optional description of the channel's purpose, topology, or usage context.
        - **protocol** (:class:`~flync.flync_4_signal.can.CANBus` | `LINBus` | `NPduEthernet`): The bus protocol handled by this channel. Currently limited to CAN, but designed to be extended to support LIN and Ethernet-based nPDU communication in future versions.
    """

    name: str
    description: Optional[str] = Field(default=None)
    protocol: CANBus

    @classmethod
    def load_from_folder(cls, channel_file):
        logger = logging.getLogger(cls.__name__).getChild("load_from_folder")
        logger.info(f"Found Channels file: {channel_file} ")
        channel = None
        with open(channel_file, "r", encoding="utf-8") as file:
            channel = yaml.load(file, yaml.SafeLoader)
        # try:
        #     channel = cls.model_validate(channel)
        # except(ValueError,ValidationError) as e:
        #     logging.warning(f"{ORANGE} Found validation error in channels. Cannot add to config {e} {RESET}")
        logger.info("Successfully read Channel file")
        return channel
