import pydantic
from flync.core.base_models.base_model import FlyncBaseModel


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
    address: str = pydantic.Field()
    macmask: str = pydantic.Field()
