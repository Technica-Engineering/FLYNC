"""
Configuration module for Flync SDK.

Provides a simple configuration object.
"""

from dataclasses import dataclass


@dataclass(frozen=True)
class WorkspaceConfiguration:
    """
    Configuration object for the Flync SDK.
    """

    flync_file_extension: str = ".flync.yaml"
