"""Statically defined values are defined in this module."""

from enum import Enum


class Colors(Enum):
    """
    ANSI escape codes used for colorized terminal output in validation and
    model-loading diagnostics.

    These values are intended for CLI/log output where visual severity cues
    improve readability during AUTOSAR model parsing and system validation.

    Attributes
    ----------
    RED : str
        Bright red foreground. Indicates a **critical validation error** at the
        system or top-level directory level that typically prevents successful
        model loading.

    YELLOW : str
        Bright yellow foreground. Indicates a **component-level validation
        issue** (e.g., ECU, controller, or submodule) that requires attention
        but may not halt overall processing.

    GREEN : str
        Bright green foreground. Used to indicate **successful validation**,
        healthy status, or confirmation messages.

    ORANGE : str
        256-color orange foreground. Represents **non-fatal validation
        warnings** where a component fails validation but is skipped, allowing
        parsing to continue without aborting the full model load.

    RESET : str
        ANSI reset sequence. Restores the  default foreground color
        and formatting. Should be used after any colored output segment.
    """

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
    """
    Enumeration of supported AUTOSAR modeling profiles.

    These profiles define schema constraints, modeling rules, and structural
    expectations used during AUTOSAR system parsing and validation. The
    selected profile influences how ARXML content is interpreted and which
    compliance checks are applied.

    Attributes
    ----------
    AUTOSAR_PROFILE_4 : str
        Standard AUTOSAR Profile 4 configuration.

    AUTOSAR_PROFILE_4M : str
        Profile 4 variant with manufacturer- or methodology-specific
        extensions ("M" variant).

    AUTOSAR_PROFILE_7 : str
        Standard AUTOSAR Profile 7 configuration.

    AUTOSAR_PROFILE_7M : str
        Modified/extended variant of Profile 7.

    AUTOSAR_PROFILE_6 : str
        Standard AUTOSAR Profile 6 configuration.

    AUTOSAR_PROFILE_8 : str
        Standard AUTOSAR Profile 8 configuration.

    AUTOSAR_PROFILE_44 : str
        AUTOSAR Profile 4.4 configuration aligned with later schema
        revisions.

    AUTOSAR_PROFILE_44M : str
        Extended or customized variant of Profile 4.4.

    AUTOSAR_PROFILE_11 : str
        AUTOSAR Profile 11 configuration.

    AUTOSAR_PROFILE_22 : str
        AUTOSAR Profile 22 configuration.
    """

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
