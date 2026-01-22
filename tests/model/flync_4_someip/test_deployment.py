from flync.model.flync_4_someip import (
    SDTimings,
    ServiceInterface,
    SomeIpServiceDeployment,
    SomeIpServiceProviderDeployment,
    SomeIPTimings,
    TCPDeployment,
    UDPDeployment,
)


def test_someip_service_deployment(
    metadata_entry, someip_timings_profile_entry
):
    s = ServiceInterface(meta=metadata_entry, name="s", service_id=1)
    SomeIpServiceProviderDeployment(
        service=1, instance_id=1, someip_timings_profile=1
    )


def test_someip_service_deployment_lookup_service_from_id(metadata_entry):
    s = ServiceInterface(meta=metadata_entry, name="s", service_id=1)
    lookup = SomeIpServiceDeployment._lookup_service_from_id(1)
    assert lookup == s
    lookup_by_name = SomeIpServiceDeployment._lookup_service_from_id(1)
    assert lookup_by_name == s


def test_someip_service_deployment_serialize_field_as_service(
    metadata_entry, someip_timings_profile_entry
):
    s = ServiceInterface(meta=metadata_entry, name="s", service_id=1)
    sd = SomeIpServiceProviderDeployment(
        service=1, instance_id=1, someip_timings_profile=1
    )
    id = sd._serialize_field_as_service(s)
    assert id == 1
