"""
Power planes, power supply and wake-up of ECUs.
"""

from collections.abc import Sequence
from typing import Annotated, Literal, Optional, Self, Union

from pydantic import Field, NonNegativeFloat, NonNegativeInt, PositiveFloat, PositiveInt, model_validator

from flync.core.base_models import FLYNCBaseModel
from flync.core.utils.exceptions import Category, err_major
from flync.core.validators.generic import validate_list_items_unique
from flync.model.flync_4_signal.can_frame_ref import CANFrameRef


class PowerPlane(FLYNCBaseModel):
    """
    A supply plane of the vehicle, such as ``KL30`` or ``KL15``.

    A plane is either a *root plane*, fed directly by its ``source`` (battery, ignition, DC/DC converter), or a
    *switched plane*, fed by exactly one :class:`PowerOutput` of an ECU. A switched plane carries no ``source``; the ECU
    output that feeds it names it in :attr:`PowerOutput.supplies`, and :attr:`fed_by` is derived from that on load.

    Parameters
    ----------
    name : str
        Name of the power plane, unique within the system.

    nominal_voltage : float
        Nominal voltage in volts. Must be greater than 0.

    voltage_range : tuple of float, optional
        Minimum and maximum voltage of the plane in volts, written as ``[minimum, maximum]``. The minimum must not
        exceed the maximum.

    source : str, optional
        Open string describing what feeds a root plane, such as ``battery``, ``ignition`` or ``dc_dc``. Must not be
        empty. Omit for a plane that an ECU power output supplies.

    description : str, optional
        Free-text description.
    """

    name: str = Field()
    nominal_voltage: float = Field(gt=0)
    voltage_range: Optional[tuple[float, float]] = Field(default=None)
    source: Optional[Annotated[str, Field(min_length=1)]] = Field(default=None)
    description: Optional[str] = Field(default=None)
    _fed_by: Optional[str] = None

    @property
    def fed_by(self) -> Optional[str]:
        """``<ecu>.<output>`` of the ECU power output that supplies this plane. Derived on load; ``None`` for a root plane."""
        return self._fed_by

    @model_validator(mode="after")
    def validate_voltage_range(self) -> Self:
        """Validate that the minimum voltage does not exceed the maximum."""
        if self.voltage_range is not None and self.voltage_range[0] > self.voltage_range[1]:
            raise err_major(
                "Power plane '{plane}': voltage_range minimum {minimum} exceeds maximum {maximum}.",
                category=Category.VALUE_RANGE,
                error_number="521",
                plane=self.name,
                minimum=self.voltage_range[0],
                maximum=self.voltage_range[1],
            )
        return self


class PowerInput(FLYNCBaseModel):
    """
    A connection of an ECU to a power plane.

    An input either powers the ECU (``usage: supply``) or only senses the state of the plane (``usage: sense``), as an
    ECU typically does with the ignition line ``KL15``. A sense input can wake the ECU through a :class:`PowerInputWakeInput`.

    Parameters
    ----------
    name : str
        Name of the input. Names are unique across all power inputs, power outputs, wake inputs and wake outputs of the
        ECU.

    power_plane : str
        Name of the :class:`PowerPlane` the input is connected to.

    usage : Literal["supply", "sense"], optional
        Whether the input powers the ECU or only senses the plane. Defaults to ``supply``.

    pin : str, optional
        Open string to describe the connector pin of the input.

    operating_voltage_range : tuple of float, optional
        Minimum and maximum voltage in volts at which the ECU operates on this input, written as ``[minimum, maximum]``.
        The minimum must not exceed the maximum, and the plane's nominal voltage must lie inside the range.

    quiescent_current_a : float, optional
        Current drawn from the plane while the ECU sleeps, in amperes. Must be greater than or equal to 0.

    nominal_current_a : float, optional
        Current drawn from the plane in normal operation, in amperes. Must be greater than or equal to 0. Checked against
        the rating of the output that feeds a switched plane.

    description : str, optional
        Free-text description.
    """

    name: str = Field()
    power_plane: str = Field()
    usage: Literal["supply", "sense"] = Field(default="supply")
    pin: Optional[str] = Field(default=None)
    operating_voltage_range: Optional[tuple[float, float]] = Field(default=None)
    quiescent_current_a: Optional[NonNegativeFloat] = Field(default=None)
    nominal_current_a: Optional[NonNegativeFloat] = Field(default=None)
    description: Optional[str] = Field(default=None)

    @model_validator(mode="after")
    def validate_operating_voltage_range(self) -> Self:
        """Validate that the minimum operating voltage does not exceed the maximum."""
        limits = self.operating_voltage_range
        if limits is not None and limits[0] > limits[1]:
            raise err_major(
                "Power input '{name}': operating_voltage_range minimum {minimum} exceeds maximum {maximum}.",
                category=Category.VALUE_RANGE,
                error_number="522",
                name=self.name,
                minimum=limits[0],
                maximum=limits[1],
            )
        return self


class PowerOutputActivation(FLYNCBaseModel):
    """
    The network management state in which a switchable power output is switched on.

    The output is on while at least one of the listed relevance bits of the state management group is requested.

    Parameters
    ----------
    group : str
        Name of the :class:`~flync.model.flync_4_nm.state_management.StateManagementGroup`.

    relevance_bits : list of str
        Relevance bits of the group that switch the output on. Each must be a flag of the group's NM PDU. Must contain at
        least 1 item.
    """

    group: str = Field()
    relevance_bits: list[str] = Field(min_length=1)


class PowerOutput(FLYNCBaseModel):
    """
    A power output of an ECU that feeds a downstream power plane, such as an eFuse of a zonal controller.

    The output takes its power from one of the ECU's supply inputs (``fed_from``) and supplies exactly one switched
    plane (``supplies``). This makes the ECU file the single place where the plane hierarchy is defined.

    Parameters
    ----------
    name : str
        Name of the output. Names are unique across all power inputs, power outputs, wake inputs and wake outputs of
        the ECU.

    fed_from : str
        Name of the supply :class:`PowerInput` of this ECU the output takes its power from.

    supplies : str
        Name of the :class:`PowerPlane` the output feeds. The plane must not have a ``source``, and no other output may
        supply it.

    switch : Literal["efuse", "relay", "none"], optional
        How the output is switched. ``none`` is a fused pass-through that is always on. Defaults to ``efuse``.

    max_current_a : float, optional
        Rated current of the output in amperes. Must be greater than 0. A warning is raised when the nominal currents of
        the supply inputs on the plane exceed it.

    default_state : Literal["on", "off"], optional
        State of a switchable output after the ECU starts up. Not allowed for a pass-through output.

    pin : str, optional
        Open string to describe the connector pin of the input.

    active_in : :class:`PowerOutputActivation`, optional
        Network management state in which the output is switched on. Not allowed for a pass-through output.

    description : str, optional
        Free-text description.
    """

    name: str = Field()
    fed_from: str = Field()
    supplies: str = Field()
    switch: Literal["efuse", "relay", "none"] = Field(default="efuse")
    max_current_a: Optional[PositiveFloat] = Field(default=None)
    default_state: Optional[Literal["on", "off"]] = Field(default=None)
    pin: Optional[str] = Field(default=None)
    active_in: Optional[PowerOutputActivation] = Field(default=None)
    description: Optional[str] = Field(default=None)

    @model_validator(mode="after")
    def validate_pass_through(self) -> Self:
        """Validate that a pass-through output (``switch: none``) defines no switching behavior."""
        if self.switch == "none" and (self.default_state is not None or self.active_in is not None):
            raise err_major(
                "Power output '{output}' is a pass-through (switch: none) and cannot define default_state or active_in.",
                category=Category.CONSISTENCY,
                error_number="504",
                output=self.name,
            )
        return self


def _check_wake_frames(owner: str, mechanism: str, frames: Sequence[object], field: str) -> None:
    """Raise a major error unless *frames* (the ``wake_filters`` or ``wake_frames``) is given exactly for partial networking."""

    if (mechanism == "partial_networking") != bool(frames):
        raise err_major(
            "CAN wake '{owner}': {field} must be given exactly when the mechanism is partial_networking.",
            category=Category.CONSISTENCY,
            error_number="505",
            owner=owner,
            field=field,
        )


_ID_LIMITS = {"standard_11bit": 0x7FF, "extended_29bit": 0x1FFFFFFF}


class CANWakeFilter(FLYNCBaseModel):
    """
    A selective wake-up filter of a CAN transceiver (ISO 11898-2 partial networking).

    A received frame wakes the ECU when its identifier matches ``can_id`` in every bit set in ``id_mask`` and, if a
    ``data_mask`` is given, at least one bit set in the data mask is also set in the received data. J1939 frames are not
    matched.

    Parameters
    ----------
    can_id : int
        CAN identifier to match. At most ``0x7FF`` for ``standard_11bit`` and ``0x1FFFFFFF`` for ``extended_29bit``.

    id_format : Literal["standard_11bit", "extended_29bit"]
        Identifier format of the matched frames.

    id_mask : int, optional
        Identifier bits that must match: a bit set to 1 must equal the bit of ``can_id``, a bit set to 0 is ignored. Same
        range as ``can_id``. Omit to match every bit.

    data_mask : list of int, optional
        Data bytes, from byte 0, each 0 to 255. The frame wakes the ECU when at least one bit set in the mask is also set
        in its data. At most 8 bytes. Empty by default: the identifier alone wakes the ECU.
    """

    can_id: NonNegativeInt = Field()
    id_format: Literal["standard_11bit", "extended_29bit"] = Field()
    id_mask: Optional[NonNegativeInt] = Field(default=None)
    data_mask: list[Annotated[int, Field(ge=0, le=255)]] = Field(default_factory=list, max_length=8)

    @property
    def effective_id_mask(self) -> int:
        """The ``id_mask``, or all bits of the identifier format when it is omitted."""
        return self.id_mask if self.id_mask is not None else _ID_LIMITS[self.id_format]

    def matches(self, can_id: int, id_format: str) -> bool:
        """Whether a frame with *can_id* and *id_format* passes the identifier part of the filter."""
        mask = self.effective_id_mask
        return id_format == self.id_format and (can_id & mask) == (self.can_id & mask)

    @model_validator(mode="after")
    def validate_id_range(self) -> Self:
        """Validate that ``can_id`` and ``id_mask`` fit the identifier format."""
        limit = _ID_LIMITS[self.id_format]
        for field, value in (("can_id", self.can_id), ("id_mask", self.id_mask)):
            if value is not None and value > limit:
                raise err_major(
                    "CAN wake filter: {field} {value} is out of range for id_format '{id_format}' (allowed 0 - {limit}).",
                    category=Category.VALUE_RANGE,
                    error_number="519",
                    field=field,
                    value=hex(value),
                    id_format=self.id_format,
                    limit=hex(limit),
                )
        return self


class PinWakeInput(FLYNCBaseModel):
    """
    Wake-up through a hard-wired wake line on a connector pin.

    Parameters
    ----------
    type : Literal["pin"]
        Discriminator of the wake input.

    name : str
        Name of the wake input, unique within the ECU.

    pin : str
        Open string to describe the connector pin of the input.

    mechanism : Literal["level", "pulsed", "other"], optional
        Signaling on the wake line. Defaults to ``level``.

    description : str, optional
        Free-text description, e.g. the ECU that drives the wake line.
    """

    type: Literal["pin"] = Field(default="pin")
    name: str = Field()
    pin: str = Field()
    mechanism: Literal["level", "pulsed", "other"] = Field(default="level")
    description: Optional[str] = Field(default=None)


class EthernetWakeInput(FLYNCBaseModel):
    """
    Wake-up through an Ethernet link.

    The link partner is taken from the Ethernet topology. ``OPEN-TC10`` (OPEN Alliance TC10) applies to point-to-point
    ``base_t1`` ports, ``OPEN-TC14`` (OPEN Alliance TC14) to ``base_t1s`` multidrop ports.

    Parameters
    ----------
    type : Literal["ethernet"]
        Discriminator of the wake input.

    name : str
        Name of the wake input, unique within the ECU.

    port : str
        Name of the :class:`~flync.model.flync_4_ecu.port.ECUPort` that wakes the ECU.

    mechanism : Literal["OPEN-TC10", "OPEN-TC14", "other"], optional
        Wake-up mechanism. Must match the port's medium. Defaults to ``OPEN-TC10``.

    description : str, optional
        Free-text description.
    """

    type: Literal["ethernet"] = Field(default="ethernet")
    name: str = Field()
    port: str = Field()
    mechanism: Literal["OPEN-TC10", "OPEN-TC14", "other"] = Field(default="OPEN-TC10")
    description: Optional[str] = Field(default=None)


class CANWakeInput(FLYNCBaseModel):
    """
    Wake-up through CAN bus traffic.

    Parameters
    ----------
    type : Literal["can"]
        Discriminator of the wake input.

    name : str
        Name of the wake input, unique within the ECU.

    port : str
        Name of the :class:`~flync.model.flync_4_ecu.can_port.CANPort` that wakes the ECU.

    mechanism : Literal["standby", "partial_networking", "other"], optional
        ``standby``: any bus traffic wakes the ECU. ``partial_networking``: only frames that pass one of the
        ``wake_filters`` wake it (selective wake-up). Defaults to ``standby``.

    wake_filters : list of :class:`CANWakeFilter`, optional
        Selective wake-up filters. Required for ``partial_networking`` and not allowed otherwise. Each must match at
        least one frame of the port's bus.

    description : str, optional
        Free-text description.
    """

    type: Literal["can"] = Field(default="can")
    name: str = Field()
    port: str = Field()
    mechanism: Literal["standby", "partial_networking", "other"] = Field(default="standby")
    wake_filters: list[CANWakeFilter] = Field(default_factory=list)
    description: Optional[str] = Field(default=None)

    @model_validator(mode="after")
    def validate_wake_filters(self) -> Self:
        """Validate that wake filters are given exactly for partial networking."""
        _check_wake_frames(self.name, self.mechanism, self.wake_filters, "wake_filters")
        return self


class LINWakeInput(FLYNCBaseModel):
    """
    Wake-up through the LIN bus.

    Parameters
    ----------
    type : Literal["lin"]
        Discriminator of the wake input.

    name : str
        Name of the wake input, unique within the ECU.

    port : str
        Name of the :class:`~flync.model.flync_4_ecu.lin_port.LINPort` of the ECU.

    mechanism : Literal["wakeup_pulse", "other"], optional
        ``wakeup_pulse``: the LIN wake-up signal (a dominant pulse on the bus) defined by ISO 17987. Defaults to
        ``wakeup_pulse``.

    description : str, optional
        Free-text description.
    """

    type: Literal["lin"] = Field(default="lin")
    name: str = Field()
    port: str = Field()
    mechanism: Literal["wakeup_pulse", "other"] = Field(default="wakeup_pulse")
    description: Optional[str] = Field(default=None)


class TimerWakeInput(FLYNCBaseModel):
    """
    Cyclic wake-up by an internal timer.

    Parameters
    ----------
    type : Literal["timer"]
        Discriminator of the wake input.

    name : str
        Name of the wake input, unique within the ECU.

    interval_s : int
        Wake-up interval in seconds. Must be greater than 0.

    description : str, optional
        Free-text description.
    """

    type: Literal["timer"] = Field(default="timer")
    name: str = Field()
    interval_s: PositiveInt = Field()
    description: Optional[str] = Field(default=None)


class PowerInputWakeInput(FLYNCBaseModel):
    """
    Wake-up when a sensed power plane is switched on, e.g. the ignition line ``KL15``.

    Parameters
    ----------
    type : Literal["power_input"]
        Discriminator of the wake input.

    name : str
        Name of the wake input, unique within the ECU.

    input : str
        Name of a :class:`PowerInput` of this ECU with ``usage: sense``.

    description : str, optional
        Free-text description.
    """

    type: Literal["power_input"] = Field(default="power_input")
    name: str = Field()
    input: str = Field()
    description: Optional[str] = Field(default=None)


WakeInput = Annotated[
    Union[PinWakeInput, EthernetWakeInput, CANWakeInput, LINWakeInput, TimerWakeInput, PowerInputWakeInput],
    Field(discriminator="type"),
]
"""Discriminated union of the wake inputs, keyed on ``type``."""


class PinWakeOutput(FLYNCBaseModel):
    """
    A hard-wired wake line driven by the ECU on a connector pin.

    Parameters
    ----------
    type : Literal["pin"]
        Discriminator of the wake output.

    name : str
        Name of the wake output, unique within the ECU.

    pin : str
        Open string to describe the connector pin of the input.

    mechanism : Literal["level", "pulsed", "other"], optional
        Signaling on the wake line. Defaults to ``level``.

    triggered_by : list of str, optional
        Names of the wake inputs of this ECU that drive the output. Empty by default: the output is driven by the ECU's
        application only.

    description : str, optional
        Free-text description, e.g. the ECU that receives the wake line.
    """

    type: Literal["pin"] = Field(default="pin")
    name: str = Field()
    pin: str = Field()
    mechanism: Literal["level", "pulsed", "other"] = Field(default="level")
    triggered_by: list[str] = Field(default_factory=list)
    description: Optional[str] = Field(default=None)


class EthernetWakeOutput(FLYNCBaseModel):
    """
    A wake-up sent on an Ethernet link.

    Every link partner of the port should declare a matching :class:`EthernetWakeInput`.

    Parameters
    ----------
    type : Literal["ethernet"]
        Discriminator of the wake output.

    name : str
        Name of the wake output, unique within the ECU.

    port : str
        Name of the :class:`~flync.model.flync_4_ecu.port.ECUPort` the wake-up is sent on.

    mechanism : Literal["OPEN-TC10", "OPEN-TC14", "other"], optional
        Wake-up mechanism. ``OPEN-TC10`` applies to ``base_t1`` ports, ``OPEN-TC14`` to ``base_t1s`` ports. Defaults to ``OPEN-TC10``.

    triggered_by : list of str, optional
        Names of the wake inputs of this ECU that trigger the output. Empty by default: the output is triggered by the
        ECU's application only.

    description : str, optional
        Free-text description.
    """

    type: Literal["ethernet"] = Field(default="ethernet")
    name: str = Field()
    port: str = Field()
    mechanism: Literal["OPEN-TC10", "OPEN-TC14", "other"] = Field(default="OPEN-TC10")
    triggered_by: list[str] = Field(default_factory=list)
    description: Optional[str] = Field(default=None)


class CANWakeOutput(FLYNCBaseModel):
    """
    A wake-up sent on a CAN bus.

    Parameters
    ----------
    type : Literal["can"]
        Discriminator of the wake output.

    name : str
        Name of the wake output, unique within the ECU.

    port : str
        Name of the :class:`~flync.model.flync_4_ecu.can_port.CANPort` the wake-up is sent on.

    mechanism : Literal["standby", "partial_networking", "other"], optional
        ``standby``: any frame wakes the bus. ``partial_networking``: the ECU sends the frames in ``wake_frames``.
        Defaults to ``standby``.

    wake_frames : list of :class:`~flync.model.flync_4_signal.can_frame_ref.CANFrameRef`, optional
        Frames the ECU sends to wake the bus, each a frame of the port's bus. Required for ``partial_networking`` and
        not allowed otherwise.

    triggered_by : list of str, optional
        Names of the wake inputs of this ECU that trigger the output. Empty by default: the output is triggered by the
        ECU's application only.

    description : str, optional
        Free-text description.
    """

    type: Literal["can"] = Field(default="can")
    name: str = Field()
    port: str = Field()
    mechanism: Literal["standby", "partial_networking", "other"] = Field(default="standby")
    wake_frames: list[CANFrameRef] = Field(default_factory=list)
    triggered_by: list[str] = Field(default_factory=list)
    description: Optional[str] = Field(default=None)

    @model_validator(mode="after")
    def validate_wake_frames(self) -> Self:
        """Validate that wake frames are given exactly for partial networking."""
        _check_wake_frames(self.name, self.mechanism, self.wake_frames, "wake_frames")
        return self


class LINWakeOutput(FLYNCBaseModel):
    """
    A wake-up sent on a LIN bus, by the master or by a slave requesting a wake-up.

    Parameters
    ----------
    type : Literal["lin"]
        Discriminator of the wake output.

    name : str
        Name of the wake output, unique within the ECU.

    port : str
        Name of the :class:`~flync.model.flync_4_ecu.lin_port.LINPort` of the ECU.

    mechanism : Literal["wakeup_pulse", "other"], optional
        ``wakeup_pulse``: the LIN wake-up signal defined by ISO 17987. Defaults to ``wakeup_pulse``.

    triggered_by : list of str, optional
        Names of the wake inputs of this ECU that trigger the output. Empty by default: the output is triggered by the
        ECU's application only.

    description : str, optional
        Free-text description.
    """

    type: Literal["lin"] = Field(default="lin")
    name: str = Field()
    port: str = Field()
    mechanism: Literal["wakeup_pulse", "other"] = Field(default="wakeup_pulse")
    triggered_by: list[str] = Field(default_factory=list)
    description: Optional[str] = Field(default=None)


WakeOutput = Annotated[
    Union[PinWakeOutput, EthernetWakeOutput, CANWakeOutput, LINWakeOutput],
    Field(discriminator="type"),
]
"""Discriminated union of the wake outputs, keyed on ``type``."""


class ECUPower(FLYNCBaseModel):
    """
    Power supply and wake-up behavior of an ECU. Stored in ``power.flync.yaml`` inside the ECU folder.

    The file is optional. Names are unique across all four lists of the ECU.

    An ECU without wake inputs is not wake-capable: it starts when its supply plane is switched on (an ignition plane
    or a switched plane). It may still have wake outputs; they are then triggered by its application only.

    Parameters
    ----------
    startup_time_ms : int, optional
        Time from a wake-up or power-up until the ECU is ready to communicate, in milliseconds. Must be greater than or
        equal to 0.

    power_inputs : list of :class:`PowerInput`, optional
        Connections of the ECU to power planes. Syntactically optional, but at least one input must have
        ``usage: supply``: an ECU without a supply cannot run, so an empty list is reported as an error.

    power_outputs : list of :class:`PowerOutput`, optional
        Outputs that feed downstream power planes.

    wake_inputs : list of :class:`PinWakeInput` | :class:`EthernetWakeInput` | :class:`CANWakeInput` | \
    :class:`LINWakeInput` | :class:`TimerWakeInput` | :class:`PowerInputWakeInput`, optional
        Events that wake the ECU. Empty by default: the ECU is not wake-capable.

    wake_outputs : list of :class:`PinWakeOutput` | :class:`EthernetWakeOutput` | :class:`CANWakeOutput` | \
    :class:`LINWakeOutput`, optional
        Wake-ups the ECU sends to other ECUs.
    """

    startup_time_ms: Optional[NonNegativeInt] = Field(default=None)
    power_inputs: list[PowerInput] = Field(default_factory=list)
    power_outputs: list[PowerOutput] = Field(default_factory=list)
    wake_inputs: list[WakeInput] = Field(default_factory=list)
    wake_outputs: list[WakeOutput] = Field(default_factory=list)

    @model_validator(mode="after")
    def validate_references(self) -> Self:
        """Validate unique names and pins, a supply input, and the references between the lists of the ECU."""

        items: list[FLYNCBaseModel] = [*self.power_inputs, *self.power_outputs, *self.wake_inputs, *self.wake_outputs]
        validate_list_items_unique([getattr(item, "name") for item in items], "ECU power (name)")
        validate_list_items_unique([pin for item in items if (pin := getattr(item, "pin", None)) is not None], "ECU power (pin)")

        supply = {i.name for i in self.power_inputs if i.usage == "supply"}
        sense = {i.name for i in self.power_inputs if i.usage == "sense"}
        if not supply:
            raise err_major(
                "ECU power defines no power input with usage 'supply'; an ECU needs at least one supply.",
                category=Category.REQUIRED,
                error_number="507",
            )
        for output in self.power_outputs:
            if output.fed_from not in supply:
                raise err_major(
                    "Power output '{output}' is fed from '{value}', which is not a supply input of the ECU.",
                    category=Category.REFERENCE,
                    error_number="501",
                    output=output.name,
                    value=output.fed_from,
                )
        for wake in self.wake_inputs:
            if isinstance(wake, PowerInputWakeInput) and wake.input not in sense:
                raise err_major(
                    "Wake input '{wake}' refers to '{value}', which is not a sense input of the ECU.",
                    category=Category.REFERENCE,
                    error_number="502",
                    wake=wake.name,
                    value=wake.input,
                )
        wake_names = {w.name for w in self.wake_inputs}
        for out in self.wake_outputs:
            for trigger in out.triggered_by:
                if trigger not in wake_names:
                    raise err_major(
                        "Wake output '{output}' is triggered by '{trigger}', which is not a wake input of the ECU.",
                        category=Category.REFERENCE,
                        error_number="503",
                        output=out.name,
                        trigger=trigger,
                    )
        return self
