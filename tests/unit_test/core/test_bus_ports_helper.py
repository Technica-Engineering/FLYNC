"""Tests for :mod:`flync.core.utils.bus_ports`, which picks the transceiver of a port derived from its bus."""

import pytest

from flync.core.utils.bus_ports import can_transceiver_for_bus, lin_max_baud_rate_for_bus
from flync.model.flync_4_ecu.can_port import CANPort
from flync.model.flync_4_ecu.lin_port import LINPort


@pytest.mark.parametrize(
    ("baud_rate", "fd_enabled", "fd_baud_rate", "expected"),
    [
        pytest.param(125_000, False, None, ("can", 500_000), id="slow-classic"),
        pytest.param(500_000, False, None, ("can", 500_000), id="classic-500k"),
        pytest.param(1_000_000, False, None, ("can", 1_000_000), id="classic-1m"),
        pytest.param(500_000, False, 5_000_000, ("can", 500_000), id="fd-rate-ignored-when-fd-disabled"),
        pytest.param(500_000, True, 2_000_000, ("can_fd", 2_000_000), id="fd-2m"),
        pytest.param(500_000, True, 3_000_000, ("can_fd", 4_000_000), id="fd-rounds-up"),
        pytest.param(500_000, True, 8_000_000, ("can_fd", 8_000_000), id="fd-8m"),
        pytest.param(500_000, True, 12_000_000, ("can_fd", 8_000_000), id="fd-above-range-takes-the-highest"),
        pytest.param(500_000, True, None, ("can_fd", 8_000_000), id="fd-without-rate"),
        pytest.param(None, False, None, ("can", 1_000_000), id="unknown-bus"),
    ],
)
def test_can_transceiver_for_bus(baud_rate, fd_enabled, fd_baud_rate, expected):
    assert can_transceiver_for_bus(baud_rate, fd_enabled, fd_baud_rate) == expected


@pytest.mark.parametrize(("baud_rate", "expected"), [(9_600, 10_400), (10_400, 10_400), (19_200, 20_000), (None, 20_000)])
def test_lin_max_baud_rate_for_bus(baud_rate, expected):
    assert lin_max_baud_rate_for_bus(baud_rate) == expected


@pytest.mark.parametrize("baud_rate", [125_000, 500_000, 1_000_000])
@pytest.mark.parametrize("fd", [(False, None), (True, 2_000_000), (True, 5_000_000), (True, 12_000_000)])
def test_every_result_is_accepted_by_the_port_models(baud_rate, fd):
    kind, rate = can_transceiver_for_bus(baud_rate, *fd)
    assert CANPort.model_validate({"name": "P", "transceiver": {"type": kind, "max_baud_rate": rate}}).transceiver.max_baud_rate == rate
    assert LINPort.model_validate({"name": "P", "transceiver": {"max_baud_rate": lin_max_baud_rate_for_bus(baud_rate)}})
