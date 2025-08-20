import os
from flync.flync_4_someip import SomeIpServiceDeployment, SomeIpServiceProviderDeployment, UDPDeployment, ServiceInterface, Event, Eventgroup, UInt8, SomeIPTimings, SDTimings
from flync.flync_4_someip.generators import FlyncToPyVSomeipGenerator

def test_pyvsomeip_generator(tmp_path):
    s = ServiceInterface(
        name="test", 
        service_id=1,
        events=[
            Event(name="a", event_id=0x1, parameters=[UInt8()])
        ],
        eventgroups=[
            Eventgroup(
                name="eg1",
                eventgroup_id=1,
                events=[
                    "a"
                ]
            )
        ]
    )
    depl = SomeIpServiceProviderDeployment(
        service=s,
        instance_id=1,
        ip_address='160.48.199.101',
        udp_endpoint= UDPDeployment(port=35401),
        someip_timings=SomeIPTimings(debounce_time=0, max_occupancy_time=0,\
            sd_timings=SDTimings(initial_delay=10, repetitions_base_delay=30, repetitions_max=3,\
            offer_cyclic_delay=1000, ttl=3000, request_response_delay=10))
        )
    flync_to_pyvsomeip = FlyncToPyVSomeipGenerator()
    flync_to_pyvsomeip.generate(deployments=[depl], dest_path=tmp_path)
    generated_file = os.path.join(tmp_path, 'test.py')
    assert os.path.exists(generated_file)
    with open(generated_file) as f:
        content = f.read()
        assert f"SERVICE_ID: typing.ClassVar[int] = 0x{s.service_id:01x}" in content
        for eg in s.eventgroups:
            assert f'def on_subscribe_{eg.name}' in content
