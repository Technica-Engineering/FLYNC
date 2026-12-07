import pytest
from pydantic_core import PydanticCustomError

from flync.model.flync_4_someip import (
    SOMEIPEvent,
    SOMEIPEventgroup,
    SOMEIPParameter,
    SOMEIPServiceConsumer,
    SOMEIPServiceInterface,
    SOMEIPServiceProvider,
    UInt8,
)
from tests.error_assertions import assert_bind_error


def test_someip_service_deployment_lookup_service_from_id_and_major(metadata_entry, someip_sd_server_timings_profile_entry):
    si = SOMEIPServiceInterface(meta=metadata_entry, name="s", id=1, major_version=1)
    sp = SOMEIPServiceProvider(
        service=1,
        instance_id=1,
        major_version=1,
        someip_sd_timings_profile="server_default",
    )
    sp.bind(
        services_by_key={(si.id, si.major_version): si},
        sd_timings_by_id={"server_default": someip_sd_server_timings_profile_entry},
    )
    assert sp._service_ref is si


def test_someip_service_deployment_uses_default_sd_timings(metadata_entry, someip_sd_server_timings_profile_entry):
    service = SOMEIPServiceInterface(meta=metadata_entry, name="s", id=1, major_version=1)
    timings = someip_sd_server_timings_profile_entry.model_copy(update={"default_for": "server"})
    provider = SOMEIPServiceProvider(service=1, instance_id=1, major_version=1)
    services_by_key = {(service.id, service.major_version): service}
    timings_by_id = {timings.profile_id: timings}

    provider.bind(services_by_key=services_by_key, sd_timings_by_id=timings_by_id)

    assert provider.someip_sd_timings_profile is None
    assert provider._sd_timing_ref is timings


def test_someip_service_deployments_use_role_specific_sd_timing_defaults(metadata_entry, someip_sd_server_timings_profile_entry):
    service = SOMEIPServiceInterface(meta=metadata_entry, name="s", id=1, major_version=1)
    server_timings = someip_sd_server_timings_profile_entry.model_copy(update={"default_for": "server"})
    client_timings = someip_sd_server_timings_profile_entry.model_copy(update={"profile_id": "client_default", "default_for": "client"})
    timings_by_id = {timing.profile_id: timing for timing in (server_timings, client_timings)}
    services_by_key = {(service.id, service.major_version): service}

    provider = SOMEIPServiceProvider(service=1, instance_id=1, major_version=1)
    consumer = SOMEIPServiceConsumer(service=1, instance_id=1, major_version=1)
    provider.bind(services_by_key=services_by_key, sd_timings_by_id=timings_by_id)
    consumer.bind(services_by_key=services_by_key, sd_timings_by_id=timings_by_id)

    assert provider._sd_timing_ref is server_timings
    assert consumer._sd_timing_ref is client_timings


def test_someip_service_deployment_requires_default_when_profile_omitted(metadata_entry, someip_sd_server_timings_profile_entry):
    service = SOMEIPServiceInterface(meta=metadata_entry, name="s", id=1, major_version=1)
    deployment = SOMEIPServiceProvider(service=1, instance_id=1, major_version=1)

    with pytest.raises(PydanticCustomError) as exc_info:
        deployment.bind(
            services_by_key={(service.id, service.major_version): service},
            sd_timings_by_id={someip_sd_server_timings_profile_entry.profile_id: someip_sd_server_timings_profile_entry},
        )

    assert_bind_error(exc_info, "FLYNC-SOM-MAJ-REF-342", "No SD timings profile 'server default'")


def test_someip_service_deployment_serialize_field_as_service(metadata_entry, someip_sd_server_timings_profile_entry):
    SOMEIPServiceInterface(meta=metadata_entry, name="s", id=1, major_version=1)
    sd = SOMEIPServiceProvider(
        service=1,
        instance_id=1,
        major_version=1,
        someip_sd_timings_profile="server_default",
    )
    assert sd._serialize_field_as_service(sd.service) == 1


def test_someip_service_deployment_profile_serialize(metadata_entry, someip_sd_server_timings_profile_entry):
    s = SOMEIPServiceInterface(meta=metadata_entry, name="s", id=1, major_version=1)
    sd = SOMEIPServiceProvider(
        service=1,
        instance_id=1,
        major_version=1,
        someip_sd_timings_profile="server_default",
    )
    assert sd.someip_sd_timings_profile == someip_sd_server_timings_profile_entry.profile_id
    assert isinstance(sd, SOMEIPServiceProvider)


def test_someip_service_consumer_deployment_empty_eventgroups(metadata_entry, someip_sd_server_timings_profile_entry):
    s = SOMEIPServiceInterface(meta=metadata_entry, name="s", id=1)
    sd = SOMEIPServiceConsumer(service=1, instance_id=1, someip_sd_timings_profile="server_default")


def test_someip_service_consumer_deployment_with_eventgroups(metadata_entry, someip_sd_server_timings_profile_entry):
    e1 = SOMEIPEvent(
        name="a",
        id=1,
        parameters=[SOMEIPParameter(name="p1", datatype=UInt8())],
    )
    e2 = SOMEIPEvent(
        name="b",
        id=2,
        parameters=[SOMEIPParameter(name="p1", datatype=UInt8())],
    )
    eg1 = SOMEIPEventgroup(name="eg_e1", id=1, events=[e1])
    eg2 = SOMEIPEventgroup(name="eg_e2", id=2, events=[e2])
    s = SOMEIPServiceInterface(
        meta=metadata_entry,
        name="s",
        id=1,
        major_version=1,
        events=[e1, e2],
        eventgroups=[eg1, eg2],
    )
    sd = SOMEIPServiceConsumer(
        service=1,
        instance_id=1,
        major_version=1,
        consumed_eventgroups=["eg_e3", "eg_e1"],
        someip_sd_timings_profile="server_default",
    )
    with pytest.raises(PydanticCustomError) as exc_info:
        sd.bind(
            services_by_key={(s.id, s.major_version): s},
            sd_timings_by_id={"server_default": someip_sd_server_timings_profile_entry},
        )
    assert_bind_error(exc_info, "FLYNC-SOM-MAJ-REF-343", "Did not find eventgroups with names")
