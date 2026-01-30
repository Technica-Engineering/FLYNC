from pydantic import Field, field_validator
from typing import Optional
from flync.core.base_models.base_model import FLYNCBaseModel
from flync.model.flync_4_signal.pdu_types import PDU


class PDUInstance(FLYNCBaseModel):
    """
    Instance-level placement of an AUTOSAR PDU.

    Represents a PDU mapped into an I-PDU, frame, or container,
    including its bit position and update bit location when applicable.
    Used for routing, container PDUs, and signal/PDU placement modeling.

    Parameters
    ----------
    pdu : :class:`~flync.model.flync_4_signal.pdu_types.StandardPDU` or \
    :class:`~flync.model.flync_4_signal.pdu_types.E2EPDU` or \
    :class:`~flync.model.flync_4_signal.pdu_types.SecuredPDU` or \
    :class:`~flync.model.flync_4_signal.pdu_types.MultiplexedPDU` or \
    :class:`~flync.model.flync_4_signal.pdu_types.ContainerPDU`
        The PDU being instantiated.

    bit_position : int, optional
        Optional bit offset where this PDU begins.

    update_bit_position : int, optional
        Optional bit position for an update bit.
    """

    pdu: int = Field()
    bit_position: Optional[int] = Field(default=None)
    update_bit_position: Optional[int] = Field(default=None)

    @field_validator("pdu", mode="after")
    def search_for_pdu(cls, value):

        pdu_id = value
        pdu = PDU.INSTANCES.get(pdu_id)
        assert pdu, (
            f"did not find a pdu definition matching the "
            f'provided id "{pdu_id}"'
        )
        return pdu
