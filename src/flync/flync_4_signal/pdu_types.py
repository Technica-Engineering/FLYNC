import pydantic
from typing import Literal, Optional, List
from flync.base_model import FlyncBaseModel
from flync.flync_4_signal.pdu import Pdu
from flync.flync_4_signal.signal import SignalInstance, SignalGroupInstance
from flync.flync_4_safety.e2e import E2EInformation
from flync.flync_4_security.secoc import SecOCConfiguration


class StandardPdu(Pdu):
    """
    Represents a standard (non-secured, non-multiplexed) AUTOSAR signal PDU.

    This PDU type contains signals and signal groups without any additional
    protection, multiplexing logic, or security wrapping. It represents the
    simplest form of a communication PDU used for transmitting AUTOSAR signals.

    Parameters:
        - **type** (Literal["standard"]):
            Literal identifier specifying that this PDU is a standard PDU.
        - **signals**
            (List[:class:`~flync.flync_4_signal.signal.SignalInstance`]):
            List of individual signal instances contained within the PDU.
        - **signal_groups**
            (List[:class:`~flync.flync_4_signal.signal.SignalGroupInstance`]):
            List of signal group instances included in the PDU.
    """

    type: Literal["standard"] = pydantic.Field(default="standard")
    signals: List[SignalInstance] = pydantic.Field([])
    signal_groups: List[SignalGroupInstance] = pydantic.Field([])


class E2EPdu(StandardPdu):
    """
    Represents an AUTOSAR End-to-End (E2E) protected signal PDU.

    This PDU extends a standard signal PDU by adding E2E protection metadata,
    such as CRC placement, counter ranges, and data ID configuration.
    It is used when AUTOSAR E2E profiles (e.g., 1a, 2, 4, 7) are applied to
    ensure data integrity, freshness, and fault detection.

    Parameters:
        - **type** (Literal["signal_e2e"]):
            Literal identifier specifying that this PDU uses E2E protection.
        - **e2e_config** (:class:`~flync.flync_4_safety.e2e.E2EInformation`):
            Configuration object describing the E2E profile, bit positions,
            and associated E2E-related metadata applied to the PDU.
    """

    type: Literal["signal_e2e"] = pydantic.Field(default="signal_e2e")
    e2e_config: E2EInformation


class SecuredPdu(StandardPdu):
    """
    Represents an AUTOSAR SecOC-secured PDU.

    This PDU wraps an authentic (unsecured) PDU with SecOC security metadata,
    such as a MAC and freshness information. It is used by the Secure Onboard
    Communication (SecOC) module to provide authenticity and replay protection.

    Parameters:
        - **type** (Literal["secured"]):
            Literal identifier specifying that this PDU uses SecOC protection.
        - **secoc_config**
            (:class:`~flync.flync_4_security.secoc.SecOCConfiguration`):
            Configuration describing the SecOC authentication algorithm,
            freshness mechanism, and metadata placement within the secured PDU.
        - **authentic_pdu** (str):
            Reference name to the original PDU being secured.
            This PDU represents the data whose integrity and authenticity
            are protected.
    """

    type: Literal["secured"] = pydantic.Field(default="secured")
    secoc_config: SecOCConfiguration
    authentic_pdu: str = pydantic.Field()


class SwitchedPduInstance(FlyncBaseModel):
    """
    Instance of a dynamically selected PDU used in multiplexed communication.

    Represents a specific PDU variant used when the multiplexer selects a
    particular mode or configuration.

    **Parameters:
        - **initial_dynamic_part** (bool):
            Whether this instance represents the default dynamic mapping.
        - **pdu** (str):
            Reference to the PDU used for this dynamic part.
        - **selector_field** (int):
            Value of the multiplexer selector that activates this PDU.
    """

    initial_dynamic_part: bool
    pdu: str = pydantic.Field()  # Reference to the PDU
    selector_field: int = pydantic.Field()


class SegmentPosition(FlyncBaseModel):
    """
    Defines bit-level placement of a PDU segment within a multiplexed layout.

    Used to describe where each dynamic or static part resides in the final
    PDU.

    **Parameters**:
        - **bit_length** (int):
            Length of the segment in bits.
        - **bit_position** (int):
            Bit offset where the segment begins.
        - **endianess** ("big" | "little"):
            Endianess used when packing the segment ("big" or "little").
    """

    bit_length: int
    bit_position: int
    endianess: Literal["big", "little"] = pydantic.Field()


class MultiplexedPart(FlyncBaseModel):
    """
    Represents one part of a multiplexed PDU layout.

    Can describe dynamic or static components of a multiplexed PDU, including
    the PDUs that participate and the bit positions they occupy.

    **Parameters**:
        - **name** (str):
            Optional label for this multiplexed part.
        - **pdus** (List[:class:`SwitchedPduInstance`]):
            List of switched PDU instances mapped to this part.
        - **segment_positions** (List[:class:`SegmentPosition`]):
            Bit-level layout information for each segment.
    """

    name: Optional[str] = pydantic.Field(default=None)
    pdus: List[SwitchedPduInstance]
    segment_positions: List[SegmentPosition]


class MultiplexedPdu(Pdu):
    """
    AUTOSAR multiplexed signal PDU.

    Used when the content of a PDU depends on the value of a multiplexer
    signal. Contains both static parts (always present) and dynamic parts
    (selected based on multiplexer value).

    **Parameters**:
        - **type**: Literal identifier ("multiplexed_pdu").
        - **dynamic_parts** (List[:class:`MultiplexedPart`]):
            List of multiplexed parts selected by multiplexer values.
        - **static_parts** (List[:class:`MultiplexedPart`]):
            List of always-present multiplexed parts.
        - **multiplexer_selector** (str):
            Reference to the signal used to select dynamic parts.
    """

    type: Literal["multiplexed_pdu"] = pydantic.Field(
        default="multiplexed_pdu"
    )
    dynamic_parts: List[MultiplexedPart] = pydantic.Field([])
    static_parts: List[MultiplexedPart] = pydantic.Field([])
    multiplexer_selector: str  # Reference to the signal


class ContainerPduEntry(FlyncBaseModel):
    """
    Entry describing a PDU contained within a ContainerPdu.

    Specifies a reference to another PDU and the byte offset at which
    that PDU is placed inside the larger container.

    **Parameters**:
        - **pdu** (str):
            Reference to the contained PDU.
        - **offset** (int):
            Byte offset at which the PDU begins inside the container.
    """

    pdu: str = pydantic.Field()  # Reference to the PDU
    offset: int


class ContainerPdu(Pdu):
    """
    AUTOSAR container PDU.

    Represents a PDU that bundles multiple child PDUs into a single transport
    unit. Commonly used in Ethernet and SOME/IP to group several PDUs into
    one frame.

    **Parameters**:
        - **type**: Literal identifier ("container_pdu").
        - **contained_pdus** (List[:class:`ContainerPduEntry`]):
        List of contained PDU entries and their offsets.
    """

    type: Literal["container_pdu"] = pydantic.Field(default="container_pdu")
    contained_pdus: List[ContainerPduEntry] = pydantic.Field([])
