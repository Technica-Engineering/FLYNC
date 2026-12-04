"""Choosing the transceiver of a port that is derived from the bus it sits on."""

from __future__ import annotations

from typing import Optional

#: Data-phase rates of a CAN FD transceiver, in bits/s (``CANFDTransceiver.max_baud_rate``).
CAN_FD_RATES = (2_000_000, 4_000_000, 5_000_000, 8_000_000)
#: Rates of a classic CAN transceiver, in bits/s (``CANTransceiver.max_baud_rate``).
CAN_CLASSIC_RATES = (500_000, 1_000_000)
#: Rates of a LIN transceiver, in bits/s (``LINTransceiver.max_baud_rate``).
LIN_RATES = (10_400, 20_000)


def _at_least(rates: tuple[int, ...], needed: object) -> int:
    """The smallest of ``rates`` that covers ``needed``; the highest one when none does or ``needed`` is not a number."""

    if isinstance(needed, int) and not isinstance(needed, bool):
        return next((rate for rate in rates if rate >= needed), rates[-1])
    return rates[-1]


def can_transceiver_for_bus(baud_rate: object = None, fd_enabled: object = False, fd_baud_rate: object = None) -> tuple[str, int]:
    """
    Return ``(type, max_baud_rate)`` of a CAN transceiver able to run a bus.

    A bus with ``fd_enabled`` needs CAN FD, at the lowest rate that covers its ``fd_baud_rate``. Any other bus gets classic CAN at the lowest
    rate that covers its ``baud_rate``. A missing or non-numeric rate yields the highest rate of the type.
    """

    if fd_enabled is True:
        return "can_fd", _at_least(CAN_FD_RATES, fd_baud_rate)
    return "can", _at_least(CAN_CLASSIC_RATES, baud_rate)


def lin_max_baud_rate_for_bus(baud_rate: Optional[object] = None) -> int:
    """Return the ``max_baud_rate`` of a LIN transceiver able to run a bus at ``baud_rate``."""

    return _at_least(LIN_RATES, baud_rate)
