"""Top-level package for flync-4-someip."""

from flync.model.datatypes import *  # noqa: F403
from .service_interface import *  # noqa: F403
from .deployment import *  # noqa: F403
from .base import *  # noqa: F403

Method.model_rebuild()  # noqa: F405
SomeIPConfig.model_rebuild()  # noqa: F405
