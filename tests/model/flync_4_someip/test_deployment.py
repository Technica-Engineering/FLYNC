from flync.model.flync_4_someip import (
    ServiceInterface,
    SOMEIPServiceDeployment,
    SOMEIPServiceProviderDeployment,
)


def test_someip_service_deployment(
    metadata_entry, someip_sd_server_timings_profile_entry
):
    s = ServiceInterface(meta=metadata_entry, name="s", id=1)
    sd = SOMEIPServiceProviderDeployment(
        service=1, instance_id=1, someip_sd_timings_profile="server_default"
    )
    sd._serialize_field_as_service(s)


def test_someip_service_deployment_lookup_service_from_id(metadata_entry):
    s = ServiceInterface(meta=metadata_entry, name="s", id=1)
    lookup = SOMEIPServiceDeployment._lookup_service_from_id(1)
    assert lookup == s
    lookup_by_name = SOMEIPServiceDeployment._lookup_service_from_id(1)
    assert lookup_by_name == s


def test_someip_service_deployment_serialize_field_as_service(
    metadata_entry, someip_sd_server_timings_profile_entry
):
    s = ServiceInterface(meta=metadata_entry, name="s", id=1)
    sd = SOMEIPServiceProviderDeployment(
        service=1, instance_id=1, someip_sd_timings_profile="server_default"
    )
    id = sd._serialize_field_as_service(s)
    assert id == 1


def test_someip_service_deployment_profile_serialize(
    metadata_entry, someip_sd_server_timings_profile_entry
):
    s = ServiceInterface(meta=metadata_entry, name="s", id=1)
    sd = SOMEIPServiceProviderDeployment(
        service=1, instance_id=1, someip_sd_timings_profile="server_default"
    )
    assert (
        sd.someip_sd_timings_profile
        == someip_sd_server_timings_profile_entry.INSTANCES[
            "server_default"
        ].profile_id
    )
