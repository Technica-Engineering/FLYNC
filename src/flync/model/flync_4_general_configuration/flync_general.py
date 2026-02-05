import logging
from typing import Annotated, List, Optional

from pydantic import Field, BeforeValidator

from flync.core.annotations.external import (
    External,
    NamingStrategy,
    OutputStrategy,
)
from flync.core.base_models import FLYNCBaseModel
from flync.model.flync_4_ecu import TCPOption
from flync.model.flync_4_someip import SOMEIPConfig
import flync.core.utils.common_validators as common_validators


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

    someip_config : :class:`~flync.model.flync_4_someip.SOMEIPConfig`
        Configuration block that holds the global SOME/IP service
        interface definition, SOME/IP timings, and SD timings profiles
        used by every ECU in the system.
    """

    tcp_profiles: Annotated[
        List[TCPOption],
        External(output_structure=OutputStrategy.SINGLE_FILE),
        BeforeValidator(common_validators.none_to_empty_list),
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

        someip_config = None
        path_someip = flync_general_path / "general" / "someip"
        if path_someip.exists():
            someip_config = SOMEIPConfig.load_from_folder(path_someip)

        general_config = None
        general_config = cls.model_validate(
            dict(
                tcp_profiles=tcp_profiles,
                someip_config=someip_config,
            )
        )
        return general_config
