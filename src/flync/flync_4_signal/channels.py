from pydantic import (
    BaseModel,
    field_validator,
    Field,
    ConfigDict,
    PrivateAttr,
    model_validator,
)
from typing import List, Optional, Union, Literal, ClassVar, Dict, TYPE_CHECKING

if TYPE_CHECKING:
    from flync.flync_4_ecu.ecu import Ecu
from flync.base_model import FlyncBaseModel
from flync.helper_models import UniqueName
from flync.flync_4_signal.can import CANBus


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
    description: Optional[str] = Field("")
    protocol: CANBus


class MessageCatalogue(FlyncBaseModel, UniqueName):
    """
    Represents a structured collection of communication channels and their
    associated messages, frames, and PDUs. A message catalogue acts as the
    top-level container for defining all bus configurations, versions, and
    message layouts within a system.

    **Parameters**:
      - **name** (str): Human-readable unique name of the catalogue.
      - **version** (str): Version string identifying the catalogue's revision, allowing traceability across releases or platforms.
      - **description** (str): General description of the catalogue's content or purpose.
      - **channels** (List[:class:`Channel`]): List of communication channel included in the catalogue. Each channel groups messages by protocol (e.g., CAN, and potentially LIN or nPDU Ethernet in the future). Defaults to an empty list if no channels are defined.
    """

    name: str
    version: str
    description: str
    channels: List[Channel] = Field(default=None)
