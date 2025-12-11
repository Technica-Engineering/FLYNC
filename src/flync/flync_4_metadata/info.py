import logging

import pydantic

import utils.base_utils as utils
from flync.base_model import FlyncBaseModel, register_flync_model


class Metadata(FlyncBaseModel):
    """
    General metadata for the FLYNC model, ecus, CAN channels, etc.

    **Parameters**:
        - **name** (str): name of the ECU/model
        - **version** (str): version of the ECU/model
        - **date** (str): date created/updated
    """

    name: str = pydantic.Field()
    date: str = pydantic.Field()


@register_flync_model("*metadata_flync.y*ml")
class MetadataFlync(Metadata):
    """
    Metadata about the ECUs or the model

    **Parameters**:
        - **model_version** (str): The model version of the FLYNC for your system.
        - **required_flync_version** (str): The required flync version to parse your model.
    """

    model_version: str = pydantic.Field()
    required_flync_version: str = pydantic.Field()

    @classmethod
    def load_from_folder(cls, Base_dir):
        path_yaml = Base_dir / "flync_metadata.yml"  # FIXME hardcoded yml ???
        info = utils.read_yaml(path_yaml)
        info = cls.model_validate(info)
        return info


@register_flync_model("*metadata_ecu.y*ml")
class MetadataECU(Metadata):
    """
    Metadata about the ECUs or the model

    **Parameters**:
        - **ecu_version** (str): The current configuration version of the ECU.
        - **number_of_controllers** (int): Number of host controllers defined in the ECU.
        - **number_of_switches** (int): Number of switches defined in the ECU
    """

    ecu_version: str = pydantic.Field()
    number_of_controllers: int = pydantic.Field(default=1)
    number_of_switches: int = pydantic.Field(default=0)

    @classmethod
    def load_from_folder(cls, metadata_ecu_file_path):
        logger = logging.getLogger(cls.__name__).getChild("load_from_folder")

        if metadata_ecu_file_path:
            metadata = utils.read_yaml(metadata_ecu_file_path[0])
            metadata = cls.model_validate(metadata)
            logger.info(f"Parsed metadata: {metadata}")
        return metadata


# ToDo: Define more metadata classes for channels, SOME/IP
