"""Statically defined values are defined in this module."""

from enum import Enum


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
        AUTOSAR E2E Profile 4 configuration.

    AUTOSAR_PROFILE_4M : str
        AUTOSAR E2E Profile 4 variant with SOME/IP Method support.

    AUTOSAR_PROFILE_7 : str
        AUTOSAR E2E Profile 7 configuration.

    AUTOSAR_PROFILE_7M : str
        AUTOSAR E2E Profile 7 variant with SOME/IP Method support.
    """

    AUTOSAR_PROFILE_4 = "AUTOSAR-Profile-4"
    AUTOSAR_PROFILE_4M = "AUTOSAR-Profile-4M"
    AUTOSAR_PROFILE_7 = "AUTOSAR-Profile-7"
    AUTOSAR_PROFILE_7M = "AUTOSAR-Profile-7M"
