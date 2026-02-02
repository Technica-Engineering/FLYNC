import logging
from typing import Annotated, List, Optional, Union

from pydantic import Field

import flync.core.utils.base_utils as utils
from flync.core.annotations.external import (
    External,
    NamingStrategy,
    OutputStrategy,
)
from flync.core.base_models import FLYNCBaseModel
from flync.model.flync_4_ecu import TCPOption
from flync.model.flync_4_signal import (
    Channel,
    ContainerPDU,
    E2EPDU,
    MultiplexedPDU,
    PDU,
    SecuredPDU,
    StandardPDU,
)
from flync.model.flync_4_someip import SOMEIPConfig
from flync.model.flync_4_vsm import States


class FLYNCGeneralConfig(FLYNCBaseModel):
    """
    The top-level configuration object that aggregates all reusable
    FLYNC settings for the whole system.

    Parameters
    ----------
    tcp_profiles : list of \
    :class:`~flync.model.flync_4_ecu.sockets.TCPOption`
        List of TCP profiles that define the selectable
        TCP socket options.

    someip_config : :class:`SOMEIPConfig`
        Configuration block that holds the global SOME/IP service
        interface definition, SOME/IP timings, and SD timings profiles
        used by every ECU in the system.

    states : :class:`~flync.model.flync_4_vsm.vsm.States`, optional
        Optional collection of global and functional VSM states.

    pdus : list of \
    :class:`~flync.model.flync_4_signal.pdu_types.StandardPDU` or \
    :class:`~flync.model.flync_4_signal.pdu_types.E2EPDU` or \
    :class:`~flync.model.flync_4_signal.pdu_types.SecuredPDU` or \
    :class:`~flync.model.flync_4_signal.pdu_types.MultiplexedPDU` or \
    :class:`~flync.model.flync_4_signal.pdu_types.ContainerPDU`
        List of all PDU definitions that can be referenced by ECUs.

    channels : list of :class:`~flync.flync_4_signal.channels.Channel`, \
    optional
        Optional list of channel definitions (CAN, LIN, etc.) that can be
        imported by any ECU.
    """

    tcp_profiles: Annotated[
        List[TCPOption], External(output_structure=OutputStrategy.SINGLE_FILE)
    ] = Field(default=[])
    someip_config: Annotated[
        Optional[SOMEIPConfig],
        External(
            output_structure=OutputStrategy.FOLDER,
            naming_strategy=NamingStrategy.FIXED_PATH,
            path="someip",
        ),
    ] = Field(
        default=None,
        description="contains the SOME/IP config for the entire system.",
    )
    states: Annotated[
        Optional[States],
        External(
            output_structure=OutputStrategy.SINGLE_FILE
            | OutputStrategy.OMMIT_ROOT,
            naming_strategy=NamingStrategy.FIXED_PATH,
            path="vsm_states",
        ),
    ] = Field(default=None)

    pdus: Annotated[
        List[
            Union[
                StandardPDU,
                E2EPDU,
                SecuredPDU,
                MultiplexedPDU,
                ContainerPDU,
            ]
        ],
        External(
            output_structure=OutputStrategy.FOLDER,
            naming_strategy=NamingStrategy.FIXED_PATH,
            path="channels/pdus",
        ),
    ] = Field(default=[])
    channels: Annotated[
        Optional[List[Channel]],
        External(
            output_structure=OutputStrategy.FOLDER,
            naming_strategy=NamingStrategy.FIXED_PATH,
            path="channels/can",
        ),
    ] = Field(default=None)

    @classmethod
    def load_from_folder(cls, flync_general_path) -> "FLYNCGeneralConfig":
        logger = logging.getLogger(cls.__name__).getChild("load_from_folder")
        logger.info("Loading general Config")

        # Load TCP profiles

        tcp_profiles = []
        path_tcp_profiles = (
            flync_general_path / "general" / "tcp_profiles.flync..yml"
        )
        if not path_tcp_profiles.exists():
            path_tcp_profiles = (
                flync_general_path / "general" / "tcp_profiles.flync.yaml"
            )
            if path_tcp_profiles.exists():
                tcp_profiles = TCPOption.load_from_folder(path_tcp_profiles)

        # Load VSM states

        path_states = flync_general_path / "general" / "vsm_states.flync.yml"
        states = None
        if not path_states.exists():
            path_states = (
                flync_general_path / "general" / "vsm_states.flync.yaml"
            )
            # FIXME if vsm_states in yml: model will break.
            if path_states.exists():
                states = States.load_from_folder(path_states)
                logger.info("States loaded.")

        # FIXME why is this a comment and not a validation rule???
        # Load PDUs. Multiple files possible
        path_pdus = flync_general_path / "general" / "channels" / "pdus"

        pdus = []

        if path_pdus.exists():
            yaml_files = utils.get_yaml_paths(path_pdus)

            if yaml_files:
                for f in yaml_files:
                    pdus.append(PDU.load_from_folder(f))

        path_channels = flync_general_path / "general" / "channels" / "can"
        channels = []

        if path_channels.exists():
            yaml_files = utils.get_yaml_paths(path_channels)

            if yaml_files:
                for f in yaml_files:
                    channels.append(Channel.load_from_folder(f))

        someip_config = None
        path_someip = flync_general_path / "general" / "someip"
        if path_someip.exists():
            someip_config = SOMEIPConfig.load_from_folder(path_someip)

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
