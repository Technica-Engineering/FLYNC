"""Defines the CAN and CAN FD bus model for FLYNC."""

from collections import Counter
from typing import Annotated, List, Literal, Optional, Self, get_args

from pydantic import BeforeValidator, Field, model_validator

from flync.core.base_models import FLYNCBaseModel
from flync.core.utils.exceptions import Category, err_major, err_minor
from flync.core.validators.generic import none_to_empty_list
from flync.model.flync_4_nm import StateMembershipRef
from flync.model.flync_4_signal.frame import CANFDFrame, CANFrame, J1939Frame

type CANBaudRate = Literal[10_000, 20_000, 50_000, 100_000, 125_000, 250_000, 500_000, 1_000_000]
_ALLOWED_CAN_BAUD_RATES = frozenset(get_args(CANBaudRate.__value__))

_ALLOWED_CAN_FD_DATA_RATES = frozenset(
    {
        500_000,
        1_000_000,
        2_000_000,
        4_000_000,
        5_000_000,
        8_000_000,
    }
)


class CANBus(FLYNCBaseModel):
    """
    CAN bus configuration.

    Parameters
    ----------
    name : str
        Unique name of the CAN bus.
    description : str, optional
        Optional human-readable description.
    version : str
        Version string (maximum length 128).  Defaults to ``""``.
    baud_rate : int
        Nominal bit rate in bits/s.  Must be one of: 10 000, 20 000, 50 000, 100 000, 125 000, 250 000, 500 000, or 1 000 000.
    fd_enabled : bool
        Whether CAN FD is enabled on this bus.  Defaults to ``False``.
    fd_baud_rate : int, optional
        Data-phase bit rate in bits/s.  Required when ``fd_enabled`` is ``True``; must be ``None`` otherwise.  Must be one of: 500 000,
        1 000 000, 2 000 000, 4 000 000, 5 000 000, or 8 000 000.
    frames : list of :class:`CANFrame` | :class:`CANFDFrame` | :class:`J1939Frame`
        Frames transmitted on this bus.  :class:`CANFDFrame` entries are only permitted when ``fd_enabled`` is ``True``.
        :class:`J1939Frame` names must be unique on the bus: a J1939 frame is addressed by name, so a
        duplicate would shadow the frame declared earlier.
    state_memberships : list of \
    :class:`~flync.model.flync_4_nm.StateMembershipRef`, optional
        Assignments of this bus to a state management group.  A bus membership enrolls the whole bus as one participant — the entire bus
        stays awake or sleeps as a unit, never expanded into per-attached-node participants.  It contributes one relevance bit by default
        (the bus name) and may reference several when the bus serves several functions.  On CAN you may instead give the individual nodes
        their own memberships for selective, per-function participation.
    """

    name: str = Field(min_length=1)
    description: Optional[str] = Field(default=None)
    version: str = Field(default="", max_length=128, pattern=r'^[^"\r\n]*$')
    baud_rate: CANBaudRate = Field()
    fd_enabled: bool = Field(default=False)
    fd_baud_rate: Optional[int] = Field(default=None)
    frames: List[Annotated[CANFrame | CANFDFrame | J1939Frame, Field(discriminator="type")]] = Field(default_factory=list)
    state_memberships: Annotated[
        Optional[List[StateMembershipRef]],
        BeforeValidator(none_to_empty_list),
    ] = Field(
        default_factory=list,
        description="Assignments of this bus to a state management group; the whole bus participates as one unit.",
    )

    @model_validator(mode="after")
    def validate_fd_configuration(self) -> Self:
        if self.fd_enabled and self.fd_baud_rate is None:
            raise err_major(
                "CANBus '{name}': fd_baud_rate must be set when fd_enabled is True",
                name=self.name,
                category=Category.REQUIRED,
                error_number="050",
            )
        if not self.fd_enabled and self.fd_baud_rate is not None:
            raise err_major(
                "CANBus '{name}': fd_baud_rate must be None when fd_enabled is False",
                name=self.name,
                category=Category.CONSISTENCY,
                error_number="051",
            )
        if self.fd_baud_rate is not None and self.fd_baud_rate not in _ALLOWED_CAN_FD_DATA_RATES:
            raise err_minor(
                "CANBus '{name}': fd_baud_rate {value} is not a standard CAN FD data-phase rate. Allowed values: {allowed}",
                name=self.name,
                value=self.fd_baud_rate,
                allowed=sorted(_ALLOWED_CAN_FD_DATA_RATES),
                category=Category.VALUE_RANGE,
                error_number="052",
            )
        return self

    @model_validator(mode="after")
    def validate_can_fd_frames_require_fd_enabled(self) -> Self:
        if not self.fd_enabled:
            fd_frames = [f.name for f in self.frames if isinstance(f, CANFDFrame)]
            if fd_frames:
                raise err_major(
                    "CANBus '{name}' has CANFDFrame(s) {fd_frames} but fd_enabled is False",
                    name=self.name,
                    fd_frames=fd_frames,
                    category=Category.CONSISTENCY,
                    error_number="053",
                )
        return self

    @model_validator(mode="after")
    def validate_unique_frame_ids(self) -> Self:
        """Require unique ``CANFrame`` / ``CANFDFrame`` identifiers and unique ``J1939Frame`` names on the bus.

        Classical frames are addressed by ``(can_id, id_format)``. A J1939 frame is addressed by name
        (``J1939FrameRef.frame_ref``) and resolved through a ``{name: frame}`` catalog, so a duplicate name
        would silently shadow every frame but the last.
        """

        can_frames = [f for f in self.frames if isinstance(f, (CANFrame, CANFDFrame))]
        can_id_keys = [(f.can_id, f.id_format) for f in can_frames]
        duplicate_can_ids = sorted(f"{cid:#x}/{fmt}" for (cid, fmt), count in Counter(can_id_keys).items() if count > 1)
        if duplicate_can_ids:
            raise err_major(
                "CANBus '{name}' has duplicate CAN identifier(s): {duplicates}",
                name=self.name,
                duplicates=duplicate_can_ids,
                category=Category.UNIQUENESS,
                error_number="054",
            )

        j1939_names = [f.name for f in self.frames if isinstance(f, J1939Frame)]
        duplicate_j1939_names = sorted(name for name, count in Counter(j1939_names).items() if count > 1)
        if duplicate_j1939_names:
            raise err_major(
                "CANBus '{name}' has duplicate J1939 frame name(s): {duplicates}. A J1939 frame is "
                "addressed by name, so its name must be unique on the bus.",
                name=self.name,
                duplicates=duplicate_j1939_names,
                category=Category.UNIQUENESS,
                error_number="426",
            )
        return self
