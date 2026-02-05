import logging
from typing import Optional

import pydantic
from pydantic import PrivateAttr  # noqa F401
from pydantic import BaseModel, ConfigDict


class FLYNCBaseModel(BaseModel):
    _logger: Optional[logging.Logger] = pydantic.PrivateAttr(default=None)
    model_config = ConfigDict(extra="forbid")

    @property
    def logger(self):
        return self._logger

    def model_post_init(self, __context):
        self._logger = logging.getLogger(self.__class__.__name__)
        return super().model_post_init(__context)

    def rollback(self):
        """Function to be executed in case the model is no longer being added."""  # noqa
        for field_name in self.model_fields.keys():
            value = getattr(self, field_name)
            if isinstance(value, list):
                for list_item in value:
                    if isinstance(list_item, FLYNCBaseModel):
                        list_item.rollback()
            elif isinstance(value, dict):
                for dict_value in value.values():
                    if isinstance(dict_value, FLYNCBaseModel):
                        dict_value.rollback()
            if isinstance(value, FLYNCBaseModel):
                value.rollback()
