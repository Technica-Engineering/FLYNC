"""The LDF converter class (encode glue)."""

import logging
from typing import Optional

from flync.model import FLYNCModel

from ...base import ConverterConfig
from ...base.base_converter import BaseConverter
from .encoder import write_ldf_files

logger = logging.getLogger(__name__)


class LdfConverter(BaseConverter):
    """Converter from FLYNCModel to LIN description files (LDF).

    Writes one LDF file per LIN bus.  Its report lists the LDF files written and the content that could not
    be converted: ``unsupported`` for content LDF cannot represent, ``skipped`` for content left out or
    replaced.

    The converter is write-only: ``ldf`` is a valid target format but not a source format, and a
    conversion from LDF fails with :class:`NotImplementedError`.
    """

    name = "ldf"
    report_loggers = ("flync_converter.converters.ldf",)
    config: Optional[ConverterConfig] = None

    def can_decode(self) -> bool:
        """Return False: reading LDF files is not supported yet."""
        return False

    def encode(self, source: FLYNCModel):
        """Write ``source`` as LDF files to the configured path.

        Args:
            source (FLYNCModel): The model to encode.
        """
        if self.config is None:
            raise ValueError("config must be set before encoding")

        logger.info("Encoding FLYNCModel to LDF at: %s", self.config.config_path)
        written = write_ldf_files(source, self.config.config_path, self.report)
        logger.info("LDF encode complete: %d file(s) written to %s", len(written), self.config.config_path)

    def decode(self) -> FLYNCModel:
        """Reading LDF files is not supported yet.

        Raises:
            NotImplementedError: Always.
        """
        raise NotImplementedError("the LDF converter writes LDF files only")
