"""
Power planes, power supply and wake-up for FLYNC.
"""

from flync.model.flync_4_power.power import (
    CANWakeFilter,
    CANWakeInput,
    CANWakeOutput,
    ECUPower,
    EthernetWakeInput,
    EthernetWakeOutput,
    LINWakeInput,
    LINWakeOutput,
    PinWakeInput,
    PinWakeOutput,
    PowerInput,
    PowerInputWakeInput,
    PowerOutput,
    PowerOutputActivation,
    PowerPlane,
    TimerWakeInput,
    WakeInput,
    WakeOutput,
)
from flync.model.flync_4_power.validators import validate_ecu_power, validate_system_power

KEY = "PWR"

__all__ = [
    "CANWakeFilter",
    "CANWakeInput",
    "CANWakeOutput",
    "ECUPower",
    "EthernetWakeInput",
    "EthernetWakeOutput",
    "LINWakeInput",
    "LINWakeOutput",
    "PinWakeInput",
    "PinWakeOutput",
    "PowerInput",
    "PowerInputWakeInput",
    "PowerOutput",
    "PowerOutputActivation",
    "PowerPlane",
    "TimerWakeInput",
    "WakeInput",
    "WakeOutput",
    "validate_ecu_power",
    "validate_system_power",
]
