import pydantic_yaml

from flync.model.flync_4_someip import ServiceInterface


def test_ets():
    ets_high: ServiceInterface = pydantic_yaml.parse_yaml_file_as(
        ServiceInterface,
        "./examples/flync_basic_example/general/someip/services/ets.flync.yml",
    )
    assert ets_high.service_id == 0x101
