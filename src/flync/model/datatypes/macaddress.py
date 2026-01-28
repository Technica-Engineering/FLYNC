from pydantic import Field, AfterValidator
from typing import Annotated
import flync.core.utils.common_validators as common_validators
from flync.core.base_models.base_model import FlyncBaseModel
from pydantic_extra_types.mac_address import MacAddress


class MacAddressEntry(FlyncBaseModel):
    """
    Represents an MAC address entry for a network interface.

    Parameters:
        - address (str):
            Source MAC address to filter by. Format: "xx:xx:xx:xx:xx:xx"
        - macmask (str):
            The mask in MAC format. Format: "xx:xx:xx:xx:xx:xx"
    """

    model_config = {"extra": "forbid"}
    address: MacAddress = Field()
    macmask: str = Field()


class UnicastMacAddressEntry(MacAddressEntry):
    """
    Represents a Unicast MAC address entry for a network interface.
    """

    address: Annotated[
        MacAddress,
        AfterValidator(common_validators.validate_mac_unicast),
    ] = Field()


class MulticastMacAddressEntry(MacAddressEntry):
    """
    Represents a Multicast MAC address entry for a network interface.
    """

    address: Annotated[
        MacAddress,
        AfterValidator(common_validators.validate_mac_multicast),
    ] = Field()
