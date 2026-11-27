"""Converter from the FLYNC model to LIN description files (LDF).

:func:`write_ldf_files` writes one LDF file per LIN bus of a FLYNC model.  :class:`LdfConverter` registers
this conversion as a plugin for the FLYNC to LDF direction.
"""

from ...registry import hookimpl
from .converter import LdfConverter
from .encoder import render_ldf, write_ldf_files

__all__ = ["LdfConverter", "render_ldf", "write_ldf_files"]


@hookimpl
def register_converters():
    """Register the LdfConverter with the pluggy plugin manager."""
    return [LdfConverter()]
