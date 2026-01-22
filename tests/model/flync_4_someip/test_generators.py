import os

from flync.model.flync_4_someip import (
    Event,
    Eventgroup,
    SDTimings,
    ServiceInterface,
    SomeIpServiceDeployment,
    SomeIpServiceProviderDeployment,
    SomeIPTimings,
    UDPDeployment,
    UInt8,
)
from flync.model.flync_4_someip.generators import FlyncToPyVSomeipGenerator


def test_pyvsomeip_generator(
    metadata_entry, tmp_path, someip_timings_profile_entry
):
    s = ServiceInterface(
        meta=metadata_entry,
        name="test",
        service_id=1,
        events=[Event(name="a", event_id=0x1, parameters=[UInt8()])],
        eventgroups=[Eventgroup(name="eg1", eventgroup_id=1, events=["a"])],
    )
    depl = SomeIpServiceProviderDeployment(
        service=1, instance_id=1, someip_timings_profile=1
    )
    flync_to_pyvsomeip = FlyncToPyVSomeipGenerator()
    flync_to_pyvsomeip.generate(deployments=[depl], dest_path=tmp_path)
    generated_file = os.path.join(tmp_path, "test.py")
    assert os.path.exists(generated_file)
    with open(generated_file) as f:
        content = f.read()
        assert (
            f"SERVICE_ID: typing.ClassVar[int] = 0x{s.service_id:01x}"
            in content
        )
        for eg in s.eventgroups:
            assert f"def on_subscribe_{eg.name}" in content
