"""
Schema to map the yaml config to the model classes.
Each class in the model can be decorated with @register_flync_model and thus
be added to the FLYNC_CONFIG_SCHEMA.
The registry can then be used as an import:
    'from flync.base_model import FLYNC_CONFIG_SCHEMA'.
"""

from pydantic import BaseModel
from typing import Type, Any, Optional


class BaseSchemaEntry(BaseModel):
    """Schema Entry

    Args:
        pattern (str):
            define a pattern to match the path against (e.g. *ecus/*).
        model:
            Flync class to map.
        multiple (bool, optional):
            True if the folder could contain multiple files for the same class.
        mandatory (bool, optional):
            True if the folder or file is mandatory.
        yaml_key (_type_, optional):
            Specific key inside a yaml file.
    """

    pattern: str
    model: Type[BaseModel]
    multiple: Optional[bool] = False
    mandatory: Optional[bool] = False
    yaml_key: Optional[str] = None


class SchemaRegistry:
    def __init__(self):
        self.entries: list[BaseSchemaEntry] = []

    def register(self, entry: BaseSchemaEntry):
        self.entries.append(entry)


FLYNC_CONFIG_SCHEMA = SchemaRegistry()


def register_flync_model(pattern: Any, multiple=False, yaml_key=None,
                         mandatory=False):
    """This method can be used as a decorator for Flync classes.

    Args:
        pattern (str):
            define a pattern to match the path against (e.g. *ecus/*).
        multiple (bool, optional):
            True if the folder could contain multiple files for the same class.
        yaml_key (_type_, optional):
            Specific key inside a yaml file.
        mandatory (bool, optional):
            True if the folder or file is mandatory.
    """

    def decorator(cls: Type[BaseModel]):
        entry = BaseSchemaEntry(
            pattern=pattern,
            model=cls,
            multiple=multiple,
            yaml_key=yaml_key,
            mandatory=mandatory,
        )

        FLYNC_CONFIG_SCHEMA.register(entry)
        return cls

    return decorator
