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
