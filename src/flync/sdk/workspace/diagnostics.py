"""Diagnostic information produced during analysis.

Attributes:
    message (str):
        Description of the diagnostic.
    range (Range | None):
        Location in the source where the diagnostic applies.
    severity (str):
        Severity level (e.g., 'error', 'warning', 'info').
"""

from dataclasses import dataclass

from .source import Range


@dataclass
class Diagnostic:
    """Represents a diagnostic message.

    Args:
        message (str):
            Description of the diagnostic.
        range (Range | None, optional):
            The range in the source code the diagnostic refers to.
        severity (str, optional):
            Severity level, default is "error".
    """

    message: str
    range: Range | None = None
    severity: str = "error"
