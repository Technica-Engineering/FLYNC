import pydantic, yaml, logging
from pydantic import ValidationError
import typing
from typing import List, Optional, Union, Literal, ClassVar, Dict, TYPE_CHECKING

if TYPE_CHECKING:
    from flync.flync_4_ecu.ecu import Ecu
from flync.base_model import FlyncBaseModel
from flync.helper_models import UniqueName
from flync.flync_4_signal.pdu_types import *
from flync.flync_4_signal.signal import SignalInstance, SignalGroupInstance

RED = "\033[91m"  # bright red ( validation error in one of the system level directory while loading the model)
YELLOW = "\033[93m"  # bright yellow( Details about the validation error in any of the component. For e.g. ecu or controloller)
GREEN = "\033[92m"  # bright green
ORANGE = "\033[38;5;208m"  # orange (256‑color mode) (Validation error that are warnings and skip the parsing of that component and skips to the next without actually breaking the model)
RESET = "\033[0m"  # reset to default terminal colour


class EventTiming(FlyncBaseModel):
    """
    AUTOSAR event-based transmission timing.

    Represents timing behavior for event-driven PDUs, including the number of
    final repetitions and the time range used for repeated transmissions. This
    corresponds to AUTOSAR event-based triggering conditions.

    **Parameters**:
        - **final_repetitions** (int): Number of repetitions after an event is triggered.
        - **repeating_time_range** (float): Time interval (in seconds) between repetitions.
    """

    final_repetitions: int = pydantic.Field(default=0)
    repeating_time_range: float = pydantic.Field(default=0.0)


class CyclicTiming(FlyncBaseModel):
    """
    AUTOSAR cyclic transmission timing.

    Defines the periodic cyclic timing configuration for a PDU, with optional
    minimum and maximum cycle values. Represents classic COM cyclic triggering
    behavior.

    **Parameters**:
        - **cycle** (float): Base cycle time in seconds for the cyclic transmission.
        - **max_value** (float | None): Optional maximum allowed cycle time.
        - **min_value** (float | None): Optional minimum allowed cycle time.
    """

    cycle: float
    max_value: Optional[float] = pydantic.Field(default=None)
    min_value: Optional[float] = pydantic.Field(default=None)


class PduTiming(FlyncBaseModel):
    """
    AUTOSAR PDU timing configuration.

    Contains the complete timing configuration for a PDU, including debounce
    timing, cyclic transmission schedules, and event-based timing behaviors.
    This unifies the PDU's timing specification across triggered and cyclic modes.

    **Parameters**:
        - **debounce_time** (float | None): Optional debounce delay before transmission occurs.
        - **cyclic_timings** (List[:class:`CyclicTiming`]): List of cyclic timing configurations.
        - **event_timings** (List[:class:`EventTiming`]): List of event-driven timing configurations.
    """

    debounce_time: Optional[float] = pydantic.Field(default=None)
    cyclic_timings: List[CyclicTiming]
    event_timings: List[EventTiming]


class Pdu(FlyncBaseModel, UniqueName):
    """
    High-level AUTOSAR PDU abstraction.

    Represents a complete PDU including its metadata, structure, timing
    configuration, mapped signals, and underlying AUTOSAR communication
    properties. The `properties` field acts as a discriminator and may refer to
    Standard, E2E, Secured, Multiplexed, or Container PDU types.

    **Parameters**:
        - **name** (str): Name of the PDU (unique).
        - **length** (int): Length of the PDU in bytes.
        - **description** (str | None): Optional description of the PDU.
        - **timing** (:class:`PduTiming`): Timing configuration (cyclic/event/debounce).
    """

    INSTANCES: typing.ClassVar[typing.Dict[typing.Any, "Pdu"]] = {}
    name: str
    id: int = pydantic.Field()
    length: int
    description: Optional[str] = pydantic.Field(default=None)
    timing: Optional[PduTiming] = pydantic.Field(default=None)

    def model_post_init(self, __context):
        self.INSTANCES[(self.id)] = self
        return super().model_post_init(__context)

    @classmethod
    def load_from_folder(cls, pdu_file):
        logger = logging.getLogger(cls.__name__).getChild("load_from_folder")
        logger.info(f"Found PDU file: {pdu_file} ")
        pdu = None
        with open(pdu_file, "r", encoding="utf-8") as file:
            pdu = yaml.load(file, yaml.SafeLoader)

        logger.info("Successfully read PDU file")
        return pdu
