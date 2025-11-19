import yaml, pydantic
from flync.flync_4_ecu.sockets import TCPOption
from flync.flync_4_fdn.fdn import Channel
from flync.flync_4_vsm.vsm import States
from flync.flync_4_someip.service_interface import SomeIPTimings
from flync.base_model import FlyncBaseModel
from typing import List, Optional


class FlyncGeneralConfig(FlyncBaseModel):
    """
        The general FLYNC configs for te entire system

    Parameters:
        FlyncBaseModel (_type_): _description_
    """

    tcp_profiles: List[TCPOption] = pydantic.Field(default=[])
    someip_timings_profiles: List[SomeIPTimings] = pydantic.Field(default=[])
    states: Optional[States] = pydantic.Field(default=None)
    channels: List[Channel] = pydantic.Field(default=[])

    @classmethod
    def load_from_folder(cls, base_dir):
        print("Loading general Config")
        channels = []
        path_channels = base_dir / "general" / "channels.yml"
        if not path_channels.exists():
            path_channels = base_dir / "general" / "channels.yaml"
            if path_channels.exists():
                print("Found channels")
                with open(path_channels, "r", encoding="utf-8") as file:
                    channels_yaml = yaml.load(file, yaml.SafeLoader)
                    for channel in channels_yaml["channels"]:
                        channel = Channel.model_validate(channel)
                        channels.append(channel)
                    print("Parsed Channels")

        someip_times = []
        path_someip_timings = base_dir / "general" / "someip_timings.yml"
        if not path_someip_timings.exists():
            path_someip_timings = base_dir / "general" / "someip_timings.yaml"
            if path_someip_timings.exists():
                print("Found SOME/IP timings")
                with open(path_someip_timings, "r", encoding="utf-8") as file:
                    someip_timings_yaml = yaml.load(file, yaml.SafeLoader)
                    for timings in someip_timings_yaml["someip_timings_profiles"]:
                        validated_someip_times = SomeIPTimings.model_validate(timings)
                        someip_times.append(validated_someip_times)
                print("Parsed SOME/IP timings")

        tcp_profiles = []
        path_tcp_profiles = base_dir / "general" / "tcp_profiles.yml"
        if not path_tcp_profiles.exists():
            path_tcp_profiles = base_dir / "general" / "tcp_profiles.yaml"
            if path_tcp_profiles.exists():
                with open(path_tcp_profiles, "r", encoding="utf-8") as file:
                    tcp_yaml = yaml.load(file, yaml.SafeLoader)
                    for profile in tcp_yaml["tcp_profiles"]:
                        profile = TCPOption.model_validate(profile)
                        tcp_profiles.append(profile)

        path_states = base_dir / "general" / "vsm_states.yml"
        states = None
        if not path_states.exists():
            path_states = base_dir / "general" / "vsm_states.yaml"
            if path_states.exists():
                with open(path_states, "r", encoding="utf-8") as file:
                    states_yaml = yaml.load(file, yaml.SafeLoader)
                    states = States.model_validate(states_yaml)
        general_config = None
        general_config = cls.model_validate(
            dict(
                tcp_profiles=tcp_profiles,
                someip_timings_profiles=someip_times,
                states=states,
                channels=channels,
            )
        )
        print(general_config)
        return general_config
