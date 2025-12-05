import yaml, pydantic
from pydantic import ValidationError
import logging
from flync.flync_4_ecu.sockets import TCPOption
from flync.flync_4_vsm.vsm import States
from flync.flync_4_someip.service_interface import SomeIPConfig
from flync.base_model import FlyncBaseModel
from flync.flync_4_signal.channels import Channel
from flync.flync_4_signal.pdu_types import *
from typing import List, Optional, Union

RED = "\033[91m"  # bright red ( validation error in one of the system level directory while loading the model)
YELLOW = "\033[93m"  # bright yellow( Details about the validation error in any of the component. For e.g. ecu or controloller)
GREEN = "\033[92m"  # bright green
ORANGE = "\033[38;5;208m"  # orange (256‑color mode) (Validation error that are warnings and skip the parsing of that component and skips to the next without actually breaking the model)
RESET = "\033[0m"  # reset to default terminal colour


class FlyncGeneralConfig(FlyncBaseModel):
    """
    The top‑level configuration object that aggregates all reusable
    FLYNC settings for the whole system.

    **Parameters**:
        - **tcp_profiles** (List[:class:`TCPOption`]):  
          List of TCP profiles that define the selectable TCP socket options.
        - **someip_config** (:class:`SomeIPConfig`):  
          Configuration block that holds the global SOME/IP service interface
          definition and SOME/IP timings and SD timings profiles used 
          by every ECU in the system.
        - **states** (Optional[:class:`States`]):  
          Optional collection of global and functional VSM states.
        - **pdus** (List[Union[:class:`StandardPdu`, :class:`E2EPdu`, \
          :class:`SecuredPdu`, :class:`MultiplexedPdu`, :class:`ContainerPdu`]]):  
          List of all PDU definitions that can be referenced by ECUs.
        - **channels** (Optional[List[:class:`Channel`]]):  
          Optional list of channel definitions (CAN, LINetc.) that can be
          imported by any ECU.
    """

    tcp_profiles: List[TCPOption] = pydantic.Field(default=[])
    someip_config: SomeIPConfig = pydantic.Field(
        default=None, description="contains the SOME/IP config for the entire system."
    )
    states: Optional[States] = pydantic.Field(default=None)

    pdus: List[
        Union[
            StandardPdu,
            E2EPdu,
            SecuredPdu,
            MultiplexedPdu,
            ContainerPdu,
        ]
    ] = pydantic.Field(default=[])
    channels: Optional[List[Channel]] = pydantic.Field(default=None)

    @classmethod
    def load_from_folder(cls, flync_general_path) -> "FlyncGeneralConfig":
        logger = logging.getLogger(cls.__name__).getChild("load_from_folder")
        logger.info("Loading general Config")

        # Load TCP profiles

        tcp_profiles = []
        path_tcp_profiles = flync_general_path / "general" / "tcp_profiles.yml"
        if not path_tcp_profiles.exists():
            path_tcp_profiles = flync_general_path / "general" / "tcp_profiles.yaml"
            if path_tcp_profiles.exists():
                tcp_profiles = TCPOption.load_from_folder(path_tcp_profiles)

        # Load VSM states

        path_states = flync_general_path / "general" / "vsm_states.yml"
        states = None
        if not path_states.exists():
            path_states = flync_general_path / "general" / "vsm_states.yaml"
            if path_states.exists():
                states = States.load_from_folder(path_states)

        # Load PDUs. Multiple files possible
        path_pdus = flync_general_path / "general" / "channels" / "pdus"

        pdus = []

        if path_pdus.exists():
            yaml_files = list(path_pdus.glob("*.yaml")) + list(path_pdus.glob("*.yml"))

            if yaml_files:
                for f in yaml_files:
                    pdus.append(Pdu.load_from_folder(f))

        path_channels = flync_general_path / "general" / "channels" / "can"
        channels = []

        if path_channels.exists():
            yaml_files = list(path_channels.glob("*.yaml")) + list(
                path_channels.glob("*.yml")
            )

            if yaml_files:
                for f in yaml_files:
                    channels.append(Channel.load_from_folder(f))

        someip_config = None
        path_someip = flync_general_path / "general" / "someip"
        if path_someip.exists():
            someip_config = SomeIPConfig.load_from_folder(path_someip)

        general_config = None
        general_config = cls.model_validate(
            dict(
                tcp_profiles=tcp_profiles,
                someip_config=someip_config,
                states=states,
                pdus=pdus,
                channels=channels,
            )
        )
        return general_config
