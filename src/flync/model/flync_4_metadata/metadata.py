from logging import getLogger
from pydantic import Field
from typing import Optional, Dict, Literal

import flync.core.utils.base_utils as utils
from flync.core.base_models.base_model import (
    FlyncBaseModel,
    register_flync_model,
)


class BaseMetadata(FlyncBaseModel):
    """
    Base class for model and system metadata definitions.

    This class provides common metadata attributes shared across
    different configuration artifacts, such as systems, ECUs, PDUs, and
    services.
    It defines identifying and versioning information used for traceability
    and documentation.

    Parameters
    ----------
    type : str
        Type identifier of the metadata object.

    version : str
        Version identifier of the entity.

    author : str
        Author or organization responsible for the entity definition.

    compatible_flync_version : str
        FLYNC version with which this model is compatible.

    extensions : dict of str to str, optional
        Optional map of extension keys and values for custom or
        tool-specific metadata.
    """

    type: str = Field()
    version: str = Field()
    author: str = Field()
    compatible_flync_version: str = Field()
    extensions: Optional[Dict[str, str]] = Field(default=None)


@register_flync_model("*system_metadata.y*ml")
class SystemMetadata(BaseMetadata):
    """
    Represents system-level metadata.

    This metadata describes the overall system context, including OEM
    and platform information.

    Parameters
    ----------
    oem : str
        Original Equipment Manufacturer responsible for the system.

    platform : str, optional
        Target platform or system family identifier.
    """

    type: Literal["system"] = Field("system")
    oem: str = Field()
    platform: Optional[str] = Field(default=None)

    @classmethod
    def load_from_folder(cls, Base_dir):
        path_yaml = Base_dir / "system_metadata.yml"  # FIXME hardcoded yml ???
        info = utils.read_yaml(path_yaml)
        info = cls.model_validate(info)
        return info


class HardwareMetadata(FlyncBaseModel):
    """
    Represents hardware-related metadata.

    This model describes supplier and versioning information for
    hardware components.

    Parameters
    ----------
    supplier : str, optional
        Name of the hardware supplier.

    part_number : str, optional
        Supplier-specific part number.

    hw_version : str
        Hardware version identifier.
    """

    supplier: Optional[str] = Field(default=None)
    part_number: Optional[str] = Field(default=None)
    hw_version: str = Field()


class VersionBaseClass(FlyncBaseModel):
    """
    Represents the different components of a SW version:
    major, minor, patch.

    Parameters
    ----------
    major: int, optional
        SW Major version.

    minor: int, optional
        SW minor version.

    patch: int, optional
        SW patch version.
    """

    major: Optional[int] = Field()
    minor: Optional[int] = Field()
    patch: Optional[int] = Field()


class ComponentSoftwareMetadata(FlyncBaseModel):
    """
    Represents software-related metadata.

    This model defines software platform and versioning information associated
    with an ECU or networked device.

    **Parameters**:
        - **os_platform** (str | None): Operating system or runtime platform.
        - **sw_version** (str): Software version identifier.
    """

    app_version: Optional[VersionBaseClass] = Field(default=None)
    bootloader_version: Optional[VersionBaseClass] = Field(default=None)


@register_flync_model("*ecu_metadata.y*ml")
class EcuMetadata(BaseMetadata):
    """
    Represents metadata for an Electronic Control Unit (ECU).

    This metadata combines system-level identification with optional hardware
    and software descriptions.

    **Parameters**:
        - **type** (Literal["ecu"]):
            Literal identifier specifying ECU metadata.
        - **hardware**
            (:class:`~flync.model.flync_4_metadata.info.HardwareMetadata` \
            | None):
            Optional hardware metadata associated with the ECU.
        - **software** +
            (:class:\
            `~flync.model.flync_4_metadata.info.ComponentSoftwareMetadata` \
            | None):
            Optional software metadata associated with the ECU.
    """

    type: Literal["ecu"] = Field("ecu")
    hardware: Optional[HardwareMetadata] = Field(default=None)
    software: Optional[VersionBaseClass] = Field(default=None)

    @classmethod
    def load_from_folder(cls, metadata_ecu_file_path):
        logger = getLogger(cls.__name__).getChild("load_from_folder")

        if metadata_ecu_file_path:
            metadata = utils.read_yaml(metadata_ecu_file_path[0])
            metadata = cls.model_validate(metadata)
            logger.info(f"Parsed metadata: {metadata}")
        return metadata


class ControllerMetadata(BaseMetadata):
    """
    Represents metadata for an Ethernet controller.

    **Parameters**:
        - **type** (Literal["controller"]):
            Literal identifier specifying controller metadata.
        - **hardware**
            (:class:`~flync.model.flync_4_metadata.info.HardwareMetadata` \
            | None):
            Optional hardware metadata.
        - **software**
            (:class:\
            `~flync.model.flync_4_metadata.info.ComponentSoftwareMetadata` \
            |None):
            Optional software metadata.
    """

    type: Literal["controller"] = Field("controller")
    hardware: Optional[HardwareMetadata] = Field(default=None)
    software: Optional[ComponentSoftwareMetadata] = Field(default=None)


class SwitchMetadata(BaseMetadata):
    """
    Represents metadata for an Ethernet network switch.

    **Parameters**:
        - **type** (Literal["switch"]):
            Literal identifier specifying switch metadata.
        - **hardware**
            (:class:`~flync.model.flync_4_metadata.info.HardwareMetadata` \
            | None):
            Optional hardware metadata.
        - **software**
            (:class:\
            `~flync.model.flync_4_metadata.info.ComponentSoftwareMetadata` \
            | None):
            Optional software metadata.
    """

    type: Literal["switch"] = Field("switch")
    hardware: Optional[HardwareMetadata] = Field(default=None)
    software: Optional[ComponentSoftwareMetadata] = Field(default=None)


class PduMetadata(BaseMetadata):
    """
    Represents metadata for a PDU definition.

    **Parameters**:
        - **type** (Literal["pdu"]):
            Literal identifier specifying PDU metadata.
    """

    type: Literal["pdu"] = Field("pdu")


class SocketsPerVlanMetadata(BaseMetadata):
    """
    Represents metadata for sockets-per-VLAN configuration.

    **Parameters**:
        - **type** (Literal["sockets_per_vlan"]):
            Literal identifier specifying sockets-per-VLAN metadata.
    """

    type: Literal["sockets_per_vlan"] = Field("sockets_per_vlan")


class SomeIpServiceMetadata(BaseMetadata):
    """
    Represents metadata for a SOME/IP service interface.

    **Parameters**:
        - **type** (Literal["someip_service"]):
            Literal identifier specifying SOME/IP service metadata.
    """

    type: Literal["someip_service"] = Field("someip_service")


class CanBusMetadata(BaseMetadata):
    """
    Represents metadata for a CAN bus definition.

    **Parameters**:
        - **type** (Literal["can_bus"]):
            Literal identifier specifying CAN bus metadata.
    """

    type: Literal["can_bus"] = Field("can_bus")
