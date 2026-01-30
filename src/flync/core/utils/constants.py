"""Statically defined values are defined in this module."""

from enum import Enum


class Colors(Enum):
    # bright red ( validation error in one of the system level directory while
    # loading the model)
    RED = "\033[91m"
    # bright yellow( Details about the validation error in any of the
    # component. For e.g. ecu or controloller)
    YELLOW = "\033[93m"
    GREEN = "\033[92m"  # bright green
    # orange (256‑color mode) (Validation error that are warnings and skip the
    # parsing of that component and skips to the next without actually breaking
    # the model)
    ORANGE = "\033[38;5;208m"
    RESET = "\033[0m"  # reset to default terminal colour


class AUTOSARProfiles(Enum):
    AUTOSAR_PROFILE_4 = "AUTOSAR-Profile-4"
    AUTOSAR_PROFILE_4M = "AUTOSAR-Profile-4M"
    AUTOSAR_PROFILE_7 = "AUTOSAR-Profile-7"
    AUTOSAR_PROFILE_7M = "AUTOSAR-Profile-7M"
    AUTOSAR_PROFILE_6 = "AUTOSAR-Profile-6"
    AUTOSAR_PROFILE_8 = "AUTOSAR-Profile-8"
    AUTOSAR_PROFILE_44 = "AUTOSAR-Profile-44"
    AUTOSAR_PROFILE_44M = "AUTOSAR-Profile-44M"
    AUTOSAR_PROFILE_11 = "AUTOSAR-Profile-11"
    AUTOSAR_PROFILE_22 = "AUTOSAR-Profile-22"
