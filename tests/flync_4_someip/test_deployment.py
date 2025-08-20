from flync.flync_4_someip import SomeIpServiceDeployment, SomeIpServiceProviderDeployment, ServiceInterface, UDPDeployment, TCPDeployment, SomeIPTimings, SDTimings

def test_someip_service_deployment():
    s = ServiceInterface(name="s", service_id=1)
    SomeIpServiceProviderDeployment(service=s, instance_id=1, ip_address="127.0.0.1", udp_endpoint=UDPDeployment(port=123),\
                                    someip_timings=SomeIPTimings(debounce_time=0, max_occupancy_time=0,\
                                    sd_timings=SDTimings(initial_delay=10, repetitions_base_delay=30, repetitions_max=3,\
                                    offer_cyclic_delay=1000, ttl=3000, request_response_delay=10)))

def test_someip_service_deployment_lookup_service_from_name_or_tuple():
    s = ServiceInterface(name="s", service_id=1)
    lookup = SomeIpServiceDeployment._lookup_service_from_name_or_tuple(s)
    assert lookup == s
    lookup_by_name = SomeIpServiceDeployment._lookup_service_from_name_or_tuple('__anchor__!!!service_0x1_0')
    assert lookup_by_name == s

def test_someip_service_deployment_serialize_field_as_service():
    s = ServiceInterface(name="s", service_id=1)
    sd = SomeIpServiceProviderDeployment(service=s, instance_id=1, ip_address="127.0.0.1", tcp_endpoint=TCPDeployment(port=123),\
                                    someip_timings=SomeIPTimings(debounce_time=0, max_occupancy_time=0,\
                                    sd_timings=SDTimings(initial_delay=10, repetitions_base_delay=30, repetitions_max=3,\
                                    offer_cyclic_delay=1000, ttl=3000, request_response_delay=10)))
    name = sd._serialize_field_as_service(s)
    assert name == 's'
