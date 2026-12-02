"""The unconnected-port warning reads the wired ports off the system topology."""

from types import SimpleNamespace

from flync.core.utils.exceptions import _validation_warnings
from flync.model.flync_4_ecu.port import ECUPort
from flync.model.flync_4_topology.ethernet_topology import ECUPortToSwitchPortConnection, warn_unconnected_ports


def _capture_warnings(fn) -> list[dict]:
    token = _validation_warnings.set([])
    try:
        fn()
        return _validation_warnings.get() or []
    finally:
        _validation_warnings.reset(token)


def test_unbound_switch_link_still_counts_as_wired() -> None:
    """A link keeps its port out of the report even when binding could not resolve it; the bind error speaks for it."""
    port = ECUPort(name="P1")
    object.__setattr__(port, "_ecu", SimpleNamespace(name="E1"))
    link = ECUPortToSwitchPortConnection(id="cp-1", ecu_port="P1", switch="SW1", switch_port="SWP1")

    warnings = _capture_warnings(lambda: warn_unconnected_ports([port]))
    assert any("not connected in the system topology" in warning["msg"] for warning in warnings)

    warnings = _capture_warnings(lambda: warn_unconnected_ports([port], [link]))
    assert warnings == []
