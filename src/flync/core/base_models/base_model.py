from pydantic import BaseModel
from pydantic import PrivateAttr  # noqa F401
import logging
import pydantic
from flync.core.utils.flync_config_schema import (  # noqa F401
    register_flync_model,
)


class FlyncBaseModel(BaseModel):
    _logger: logging.Logger = pydantic.PrivateAttr(default=None)
    model_config = {"extra": "forbid"}

    @property
    def logger(self):
        return self._logger

    def model_post_init(self, __context):
        self._logger = logging.getLogger(self.__class__.__name__)
        return super().model_post_init(__context)
