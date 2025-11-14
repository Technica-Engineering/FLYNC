from pydantic import BaseModel, field_validator, Field, ConfigDict, PrivateAttr
import typing
import logging
from typing import List, Optional, Union, Literal, ClassVar, Dict, Annotated
import pydantic, yaml
from flync.base_model import FlyncBaseModel, register_flync_model


@register_flync_model("*info.y*ml")
class Information(FlyncBaseModel):
    """
    Metadata about the ECUs or the model

    **Parameters**:
        - **name** (str): name of the ECU/model
        - **version** (str): version of the ECU/model
        - **date** (str): date created/updated
    """

    model_config = {"extra": "forbid"}
    name: str = pydantic.Field()
    version: str = pydantic.Field()
    date: str = pydantic.Field()

    def load_from_folder(Base_dir):
        path_yaml = Base_dir / "info"
        if not path_yaml.exists():
            raise FileNotFoundError("'info' folder not found")

        yaml_files = list(path_yaml.glob("*.yaml")) + list(path_yaml.glob("*.yml"))
        if yaml_files:
            with open(yaml_files[0], "r", encoding="utf-8") as file:
                info = yaml.load(file, yaml.SafeLoader)
            return info
