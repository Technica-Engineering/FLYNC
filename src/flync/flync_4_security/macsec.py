import typing
from typing import Annotated, List, Union

from pydantic import Field

from flync.base_model import FlyncBaseModel, register_flync_model


class IntegrityWithoutConfidentiality(FlyncBaseModel):
    """
    Cipher configuration representing integrity protection without
    confidentiality.

    This configuration supports authentication and integrity checks
    but does not encrypt the data.

    **Parameters**:
        - **type** (Literal["integrity_without_confidentiality"]):
            Identifier for the cipher type.
            Always "integrity_without_confidentiality".
        - **offset_preference** (Literal[0]):
            Preference for offset timing (always 0 for this cipher).

    """

    type: typing.Literal["integrity_without_confidentiality"] = Field(
        default="integrity_without_confidentiality"
    )
    offset_preference: typing.Literal[0] = Field(default=0)


class IntegrityWithConfidentiality(FlyncBaseModel):
    """
    Cipher configuration representing both integrity protection and
    confidentiality.

    This configuration includes both encryption and authentication features.

    **Parameters**:
        - **type** (Literal["integrity_with_confidentiality"]):
            Identifier for the cipher type.
            Always "integrity_with_confidentiality".
        - **offset_preference** (Literal[0, 30, 50]):
            Offset timing preference for transmission (in nanoseconds).
            Allows choosing between no offset, 30ns, or 50ns.

    """

    type: typing.Literal["integrity_with_confidentiality"] = Field(
        default="integrity_with_confidentiality"
    )
    offset_preference: typing.Literal[0, 30, 50] = Field(default=0)


DiscriminatedCipher = Annotated[
    Union["IntegrityWithoutConfidentiality", "IntegrityWithConfidentiality"],
    Field(discriminator="type"),
]


@register_flync_model(pattern="*ecus/*", multiple=True,
                      yaml_key="macsec_config")
class MacsecConfig(FlyncBaseModel):
    """
    Configuration for MACsec (Media Access Control Security).

    Includes global MKA (MACsec Key Agreement) settings and per-port security
    configuration.

    **Parameters**:
        - **vlan_bypass** (List[int]):
            VLANs which shall not be protected with MACsec.
        - **mka_enabled** (bool):
            Whether MACsec Key Agreement (MKA) is enabled. Default is True.
        - **hello_time** (int):
            MKPDU period when a connection is established,
            applicable when delay_protect is disabled (milliseconds).
        - **bounded_hello_time** (int):
            Hello time applicable with delay_protect (milliseconds).
        - **life_time** (int):
            Life time for a peer to transmit MKPDU's in order to consider
            it alive (milliseconds).
        - **sak_retire_time** (int):
            During a key rotation, time to retire the previous SAK key
            (milliseconds).
        - **hello_time_rampup** (List[int]):
            Periods between initial MKA messages after linkup (milliseconds).
        - **sak_rekey_time** (int):
            Minimum interval (in seconds) before rekeying the SAK.
        - **macsec_mode**
            (Literal["disabled", "integrity", "integrity_confidentiality"]):
            MACsec operation mode.
            Options include disabled, integrity-only, and full encryption.
        - **kay_on** (bool):
            Whether to activate the KaY (Key Agreement Entity) module.
            When disabled, MACsec is not negotiated.
        - **key_role** (Literal["key_server", "key_client"]):
            Role of the device in key negotiation (server or client).
        - **delay_protect** (bool):
            When enabled, performs frequent updates of the packet number on
            the receiving side to prevent the possibility of an attacker
            delaying MACSEC frames.
        - **participant_activation**
            (Literal["disabled", "onoperup", "always"]):
            Strategy for participant activation.
        - **sci_included** (bool):
            Whether to include the Secure Channel Identifier (SCI) in
            MACsec frames.
        - **cipher_preference** (List[DiscriminatedCipher]):
            List of preferred ciphers to negotiate, ordered by priority.
            Defaults to using integrity-only without confidentiality.
    """

    # MKA global settings
    vlan_bypass: List[Annotated[int, Field(ge=1, le=4095)]] = Field()
    mka_enabled: bool = Field(default=True)
    hello_time: int = Field()
    bounded_hello_time: int = Field()
    life_time: int = Field()
    sak_retire_time: int = Field()
    hello_time_rampup: typing.List[int] = Field([])
    sak_rekey_time: int = Field(default=3, ge=0)

    # Port/Iface settings for MKA
    macsec_mode: typing.Literal[
        "disabled", "integrity", "integrity_confidentiality"
    ] = Field()
    kay_on: bool = (
        Field()
        # Whether to enable/disable KaY module in MKA.
        # When KaY module is disabled, no MACSEC is negotiated.
    )
    key_role: typing.Literal["key_server", "key_client"] = Field()
    delay_protect: bool = Field()
    participant_activation: typing.Literal[
        "disabled", "onoperup", "always"] = Field()
    sci_included: bool = Field(default=False)
    cipher_preference: List[DiscriminatedCipher] = Field(
        default_factory=lambda: [IntegrityWithoutConfidentiality()]
    )
