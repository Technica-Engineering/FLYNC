from pathlib import Path

from flync.sdk.workspace.flync_workspace import FLYNCWorkspace


def test_consumed_services():
    example_path = Path(__file__).parents[4] / "examples/flync_example"
    loaded_ws = FLYNCWorkspace.load_workspace("flync_example", example_path)
    ecu = loaded_ws.flync_model.get_ecu_by_name("high_performance_compute")
    consumed_services = ecu.get_consumed_services()

    assert len(consumed_services) == 3
    for service_info in consumed_services:
        assert service_info.service is not None
        assert service_info.service.name == "Enhanced Testability Services"
        assert (service_info.service.id, service_info.service.major_version, service_info.service.minor_version) == (0x0101, 1, 0)
        assert service_info.deployment.instance_id == int("0xf4", 16)
        assert service_info.deployment.major_version == 1
        assert service_info.ecu_name == "high_performance_compute"
        assert service_info.controller_name == "hpc_controller1"
        assert service_info.interface_name == "hpc_c1_iface1"
        assert service_info.vlan_id == 20
        assert service_info.ip_address == "10.0.20.5/24"

    assert {(info.protocol, info.endpoint_type, info.port) for info in consumed_services} == {
        ("udp", "unicast", 30491),
        ("udp", "multicast", 30511),
        ("tcp", "unicast", 30491),
    }


def test_provided_services():
    example_path = Path(__file__).parents[4] / "examples/flync_example"
    loaded_ws = FLYNCWorkspace.load_workspace("flync_example", example_path)
    ecu = loaded_ws.flync_model.get_ecu_by_name("high_performance_compute")
    provided_services = ecu.get_provided_services()

    assert len(provided_services) == 2
    for service_info in provided_services:
        assert service_info.service is not None
        assert service_info.service.name == "Enhanced Testability Services"
        assert (service_info.service.id, service_info.service.major_version, service_info.service.minor_version) == (0x0101, 1, 0)
        assert service_info.deployment.instance_id == 2
        assert service_info.deployment.major_version == 1
        assert service_info.deployment.minor_version == 0
        assert service_info.ecu_name == "high_performance_compute"
        assert service_info.controller_name == "hpc_controller1"
        assert service_info.interface_name == "hpc_c1_iface1"
        assert service_info.vlan_id == 20
        assert service_info.ip_address == "10.0.20.5/24"

    assert {(info.protocol, info.endpoint_type, info.port) for info in provided_services} == {
        ("udp", "unicast", 30501),
        ("tcp", "unicast", 30501),
    }
