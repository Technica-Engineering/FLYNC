"""CAN interface configuration for ECU controllers."""

from typing import Annotated, List, Optional, Self

from pydantic import Field, model_validator

from flync.core.annotations import Implied, ImpliedStrategy
from flync.core.utils.exceptions import Category, err_major
from flync.model.flync_4_ecu.can_port import CANPort
from flync.model.flync_4_ecu.controller_interface import BusInterfaceMixin, ControllerInterface
from flync.model.flync_4_signal.can_frame_ref import CANFrameRef
from flync.model.flync_4_signal.forwarder import CANFrameForwarder
from flync.model.flync_4_signal.j1939_frame_ref import J1939FrameRef


class CANInterface(BusInterfaceMixin, ControllerInterface):
    """
    CAN interface of a controller, declaring which frames the controller sends, receives, and forwards on a CAN bus.

    Parameters
    ----------
    name : str
        Name of the CAN interface, implied from the file name on disk.

    sender_frames : list of :class:`~flync.model.flync_4_signal.can_frame_ref.CANFrameRef`
        Frames transmitted by this controller on the bus.
    receiver_frames : list of :class:`~flync.model.flync_4_signal.can_frame_ref.CANFrameRef`
        Frames received by this controller from the bus.
    forwarder_frames : list of \
:class:`~flync.model.flync_4_signal.frame.CANFrameForwarder`
        Frames received by this controller and re-emitted on one or more
        egresses.
    j1939_sender_frames : list of :class:`~flync.model.flync_4_signal.j1939_frame_ref.J1939FrameRef`, optional
        J1939 frames (by frame name or CAN id) transmitted by this node on the bus. Declaring any J1939
        reference marks this interface as a J1939 node, so together with ``j1939_name``.
    j1939_receiver_frames : list of :class:`~flync.model.flync_4_signal.j1939_frame_ref.J1939FrameRef`, optional
        J1939 frames (by frame name or CAN id) received by this node from the bus.
    j1939_name : int, optional
        64-bit J1939 NAME of the node this interface exposes; a node may be modeled by its NAME alone.
        Setting it marks the interface as a J1939 participant on its bus.
    source_address : int, optional
        Preferred J1939 Source Address (SA) of the node, in the range [0, 253]. The SA is claimed at
        runtime through address claiming and may be left unset; when provided it is the address the node
        requests, not a hard assignment. Addresses 254 (NULL) and 255 (GLOBAL) are reserved by J1939.

    Private Attributes
    ------------------
    _port :
        The CAN port this interface runs on, found through the ``ecu_port_to_controller_interface`` connection that names the interface in the
        ECU's internal topology. Every CAN interface needs one. Set when the ECU is built.
    _bus_ref :
        Name of the :class:`~flync.model.flync_4_bus.can_bus.CANBus` this interface is on, read through ``bus_ref``. Set when the
        system is validated, from the ``can_bus`` connection of the system topology that wires the interface's port.
    """

    name: Annotated[str, Implied(strategy=ImpliedStrategy.FILE_NAME)] = Field()
    sender_frames: List[CANFrameRef] = Field(default_factory=list)
    receiver_frames: List[CANFrameRef] = Field(default_factory=list)
    forwarder_frames: List[CANFrameForwarder] = Field(default_factory=list)
    j1939_sender_frames: List[J1939FrameRef] = Field(default_factory=list)
    j1939_receiver_frames: List[J1939FrameRef] = Field(default_factory=list)
    j1939_name: Optional[int] = Field(default=None, ge=0, le=18446744073709551615)
    source_address: Optional[int] = Field(default=None, ge=0, le=253)
    _port: Optional[CANPort] = None
    _bus_ref: Optional[str] = None

    def is_j1939(self) -> bool:
        """Whether this CAN interface participates in J1939 on its bus.

        An interface is a J1939 participant when it declares a 64-bit ``j1939_name`` (with its ``source_address``)
        or any J1939 frame reference. The bus it attaches to must then carry only ``J1939Frame`` frames.
        """
        return self.j1939_name is not None or self.source_address is not None or bool(self.j1939_sender_frames or self.j1939_receiver_frames)

    @model_validator(mode="after")
    def validate_j1939_consistency(self) -> Self:
        """A J1939 node's ``j1939_name`` is mandatory; ``source_address`` is optional.

        The 64-bit NAME identifies the node. The SA is claimed at runtime through address claiming
        (J1939-81), so a node may model only its NAME and leave ``source_address`` unset. An SA only makes
        sense as part of a named node, so ``source_address`` without ``j1939_name`` is rejected. Declaring
        J1939 frame references also requires the node NAME.
        """

        if self.source_address is not None and self.j1939_name is None:
            raise err_major(
                "CANInterface '{iface}': source_address is set but j1939_name is missing; a J1939 "
                "node requires a NAME (source_address is optional).",
                iface=self.name,
                category=Category.REQUIRED,
                error_number="375",
            )
        if self.j1939_sender_frames or self.j1939_receiver_frames:
            if self.j1939_name is None:
                raise err_major(
                    "CANInterface '{iface}': declares J1939 frame references but is missing j1939_name; a J1939 node requires a NAME.",
                    iface=self.name,
                    category=Category.REQUIRED,
                    error_number="376",
                )
        return self

    @model_validator(mode="after")
    def validate_sender_receiver_frame_uniqueness(self) -> Self:
        """Raise ``err_major`` if the same ``(id_format, frame_ref)`` appears twice in ``sender_frames`` or ``receiver_frames``."""

        for field_name, frames in (("sender_frames", self.sender_frames), ("receiver_frames", self.receiver_frames)):
            seen: set[tuple[str, int]] = set()
            duplicates: set[tuple[str, int]] = set()
            for ref in frames:
                key = (ref.id_format, ref.frame_ref)
                if key in seen:
                    duplicates.add(key)
                seen.add(key)
            if duplicates:
                raise err_major(
                    "CANInterface '{iface}': duplicate frame_ref(s) in {field}: {dups}",
                    iface=self.name,
                    field=field_name,
                    dups=[f"{fmt}:{fid}" for fmt, fid in sorted(duplicates)],
                    category=Category.UNIQUENESS,
                    error_number="434",
                )
        return self

    @model_validator(mode="after")
    def validate_forwarder_frame_uniqueness(self) -> Self:
        """Raise ``err_major`` if the same ``(id_format, frame_ref)`` appears twice in ``forwarder_frames``."""

        seen: set[tuple[str, int]] = set()
        duplicates: set[tuple[str, int]] = set()
        for fwd in self.forwarder_frames:
            key = (fwd.id_format, fwd.frame_ref)
            if key in seen:
                duplicates.add(key)
            seen.add(key)
        if duplicates:
            raise err_major(
                "CANInterface '{iface}': duplicate frame_ref(s) in forwarder_frames: {dups}",
                iface=self.name,
                dups=[f"{fmt}:{fid}" for fmt, fid in sorted(duplicates)],
                category=Category.UNIQUENESS,
                error_number="058",
            )
        return self
