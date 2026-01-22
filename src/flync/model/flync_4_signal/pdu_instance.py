import pydantic
from typing import Optional
from flync.core.base_models.base_model import FlyncBaseModel
from flync.model.flync_4_signal.pdu_types import Pdu


class PduInstance(FlyncBaseModel):
    """
    Instance-level placement of an AUTOSAR PDU.

    Represents a PDU mapped into an I-PDU, frame, or container, 
    including its bit position and update bit location when applicable. 
    Used for routing, container PDUs, and signal/PDU placement modeling.

    Parameters
    ----------
    pdu : :class:`~flync.model.flync_4_signal.pdu_types.StandardPdu` or \
    :class:`~flync.model.flync_4_signal.pdu_types.E2EPdu` or \
    :class:`~flync.model.flync_4_signal.pdu_types.SecuredPdu` or \
    :class:`~flync.model.flync_4_signal.pdu_types.MultiplexedPdu` or \
    :class:`~flync.model.flync_4_signal.pdu_types.ContainerPdu`
        The PDU being instantiated.

    bit_position : int, optional
        Optional bit offset where this PDU begins.

    update_bit_position : int, optional
        Optional bit position for an update bit.
    """

    pdu: int = pydantic.Field()
    bit_position: Optional[int] = pydantic.Field(default=None)
    update_bit_position: Optional[int] = pydantic.Field(default=None)

    @pydantic.field_validator("pdu", mode="after")
    def search_for_pdu(cls, value):

        pdu_id = value
        pdu = Pdu.INSTANCES.get(pdu_id)
        assert pdu, (
            f"did not find a pdu definition matching the "
            f'provided id "{pdu_id}"'
        )
        return pdu
