"""
the base data structures to define flync documents
"""

import os
import typing
import logging
import pydantic
import pydantic_yaml
from . import service_interface


class FlyncImport(pydantic.RootModel):
    """Adds import logic to Flync"""

    IMPORT_CACHE: typing.ClassVar[typing.Dict[str, typing.Any]] = {}

    root: str = pydantic.Field(description="the path to the flync-definition to import")
    _imported_value: typing.Any = pydantic.PrivateAttr(default=None)
    _logger: logging.Logger = pydantic.PrivateAttr(default=None)

    @pydantic.field_validator("root", mode="before")
    @classmethod
    def load_root(cls, v):
        v = os.path.abspath(v)
        assert os.path.exists(v), f"cannot resolve provided import: {v}"
        return v

    def model_post_init(self, __context):
        self._logger = (
            logging.getLogger("flync")
            .getChild("flync-4-someip")
            .getChild("FlyncImport")
        )
        # TODO: this currently only works for Service-objects
        imported_from_cache = self.IMPORT_CACHE.get(self.root)
        if imported_from_cache:
            self._imported_value = imported_from_cache
            return imported_from_cache
        self._logger.info(f"trying to parse {os.path.abspath(self.root)}")
        service: service_interface.ServiceInterface = pydantic_yaml.parse_yaml_file_as(
            service_interface.ServiceInterface, self.root
        )
        self._logger.info(f"successfully parsed {os.path.abspath(self.root)}")
        self.IMPORT_CACHE[self.root] = service
        self._imported_value = service
        return service


class FlyncHeader(pydantic.BaseModel):
    """The header of a Flync document containing metadata about the document.

    [extended_summary]

    :param pydantic: [description]
    :type pydantic: [type]
    """

    imports: typing.Optional[typing.List[FlyncImport]] = pydantic.Field(default=[])


class FlyncDocument(pydantic.BaseModel):
    """represents a basic flync document. This is the main building block of flync."""

    header: typing.Optional[FlyncHeader] = pydantic.Field(
        default=None, alias="__header__", description="the header of the document"
    )
