from flync.flync_4_someip import SomeIpServiceDeployment, SomeIpServiceProviderDeployment, ServiceInterface, UDPDeployment, TCPDeployment

def test_someip_service_deployment():
    s = ServiceInterface(name="s", service_id=1)
    SomeIpServiceProviderDeployment(service=s, instance_id=1, ip_address="127.0.0.1", udp_endpoint=UDPDeployment(port=123))

def test_someip_service_deployment_lookup_service_from_name_or_tuple():
    s = ServiceInterface(name="s", service_id=1)
    lookup = SomeIpServiceDeployment._lookup_service_from_name_or_tuple(s)
    assert lookup == s
    lookup_by_name = SomeIpServiceDeployment._lookup_service_from_name_or_tuple('__anchor__!!!service_0x1_0')
    assert lookup_by_name == s

def test_someip_service_deployment_serialize_field_as_service():
    s = ServiceInterface(name="s", service_id=1)
    sd = SomeIpServiceProviderDeployment(service=s, instance_id=1, ip_address="127.0.0.1", tcp_endpoint=TCPDeployment(port=123))
    name = sd._serialize_field_as_service(s)
    assert name == 's'
