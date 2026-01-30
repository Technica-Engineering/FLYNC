import os
from flync.model.flync_4_someip import (
    SomeIpServiceProviderDeployment,
    ServiceInterface,
    Event,
    Eventgroup,
    Parameters,
)
from flync.model.flync_4_someip.generators import FlyncToPyVSomeipGenerator


def test_pyvsomeip_generator(
    metadata_entry, tmp_path, someip_sd_server_timings_profile_entry
):
    s = ServiceInterface(
        meta=metadata_entry,
        name="test",
        id=1,
        events=[
            Event(
                name="a",
                id=0x1,
                # e2e=E2EConfig(profile="AUTOSAR-Profile-4", data_id=0x12345678),
                parameters=[Parameters(name="p1", type="uint8")],
            )
        ],
        eventgroups=[
            Eventgroup(name="eg1", id=1, events=["a"], multicast_threshold=10)
        ],
    )
    depl = SomeIpServiceProviderDeployment(
        service=1, instance_id=1, someip_sd_timings_profile="server_default"
    )
    flync_to_pyvsomeip = FlyncToPyVSomeipGenerator()
    flync_to_pyvsomeip.generate(deployments=[depl], dest_path=tmp_path)
    generated_file = os.path.join(tmp_path, "test.py")
    assert os.path.exists(generated_file)
    with open(generated_file) as f:
        content = f.read()
        assert f"ID: typing.ClassVar[int] = 0x{s.id:01x}" in content
        for eg in s.eventgroups:
            assert f"def on_subscribe_{eg.name}" in content
