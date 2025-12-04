import pydantic
from typing import List, Optional, Union, Literal, ClassVar, Dict, TYPE_CHECKING

if TYPE_CHECKING:
    from flync.flync_4_ecu.ecu import Ecu
from flync.base_model import FlyncBaseModel
from flync.helper_models import UniqueName
from flync.flync_4_signal.pdu_types import *


class PduInstance(FlyncBaseModel):
    """
    Instance-level placement of an AUTOSAR PDU.

    Represents a PDU mapped into an I-PDU, frame, or container, including its
    bit position and update bit location when applicable. Used for routing,
    container PDUs, and signal/PDU placement modeling.

    **Parameters**:
        - **pdu** (:class:`~flync.flync_4_signal.pdu_types.StandardPdu` | :class:`~flync.flync_4_signal.pdu_types.E2EPdu` | :class:`~flync.flync_4_signal.pdu_types.SecuredPdu` | :class:`~flync.flync_4_signal.pdu_types.MultiplexedPdu` | :class:`~flync.flync_4_signal.pdu_types.ContainerPdu`): The PDU being instantiated.
        - **bit_position** (int | None): Optional bit offset where this PDU begins.
        - **update_bit_position** (int | None): Optional bit position for an update bit.
    """

    pdu: int = pydantic.Field()
    bit_position: Optional[int] = pydantic.Field(default=None)
    update_bit_position: Optional[int] = pydantic.Field(default=None)

    @pydantic.field_validator("pdu", mode="after")
    def search_for_pdu(cls, value):

        pdu_id = value
        pdu = Pdu.INSTANCES.get(pdu_id)
        assert pdu, f'did not find a pdu definition matching the provided id "{pdu_id}"'
        return pdu
