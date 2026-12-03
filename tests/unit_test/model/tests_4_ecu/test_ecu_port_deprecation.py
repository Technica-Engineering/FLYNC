import warnings

import pytest

from flync.model.flync_4_ecu.ethernet_port import EthernetPort
from flync.model.flync_4_ecu.phy import BASET1


def _port() -> EthernetPort:
    return EthernetPort(name="p", mdi_config=BASET1())


def test_internal_component_without_argument_does_not_warn():
    with warnings.catch_warnings():
        warnings.simplefilter("error")
        assert _port().get_internal_connected_component() is None


def test_internal_component_none_argument_does_not_warn():
    with warnings.catch_warnings():
        warnings.simplefilter("error")
        assert _port().get_internal_connected_component(None) is None


def test_internal_component_ecus_argument_is_deprecated():
    port = _port()
    with pytest.warns(DeprecationWarning, match="ecus"):
        result = port.get_internal_connected_component([])
    assert result is None
