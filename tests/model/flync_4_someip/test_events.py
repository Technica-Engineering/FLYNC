"""tests for events and eventgroups"""

import pytest

from flync.model.flync_4_someip import Event, Eventgroup, UInt8, events_unique


@pytest.mark.parametrize(
    "events",
    [
        (
            Event(name="t", event_id=0x1, parameters=[UInt8()]),
            Event(name="t", event_id=0x1, parameters=[UInt8()]),
        )
    ],
)
def test_events_unique(events):
    """check if the function detects duplicate events"""
    with pytest.raises(AssertionError):
        events_unique(events)


class TestEventgroup(object):
    """test flync.model.flync_4_someip.Eventgroup"""

    def test_lookup_event_by_name(self):
        """check if lookup of event by name works"""
        e = Event(name="t", event_id=0x1, parameters=[UInt8()])
        e_lookup = Eventgroup._Eventgroup__lookup_event_by_name("t")
        assert e == e_lookup
