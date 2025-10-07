from pydantic import BaseModel, field_validator, Field, ConfigDict, PrivateAttr
import typing
import logging
from typing import List, Optional, Union, Literal
import pydantic
from flync.base_model import FlyncBaseModel

"""Global classes for TimeSync Configuration"""

class PtpTimeTransmitterConfig(FlyncBaseModel):
    """
    Configuration for a PTP (Precision Time Protocol) time transmitter.

    This class defines the settings required for a device acting as a time transmitter in a PTP domain.

    Parameters:
        - log_tx_period (int): Logarithmic mean message interval for Sync messages (2^x seconds). Range: -7 (128 messages/s) to 1 (1 message every 2 seconds).
        - two_step (bool): Whether two_step synchronization is used. Default is True.
        - tlv (Optional[List[str]]): Optional list of TLV (Type-Length-Value) extensions for Sync messages.
        
    """
    model_config = {
        "extra": "forbid" 
    }
    type: typing.Literal["time_transmitter"] = pydantic.Field(default="time_transmitter")
    log_tx_period: int = pydantic.Field(..., ge=-7, le=1)
    two_step: bool = pydantic.Field(default=True)
    tlv: Optional[List[str]] = pydantic.Field([])
    
class PtpTimeReceiverConfig(FlyncBaseModel):
    """
    Configuration for a PTP (Precision Time Protocol) time receiver.

    This class defines the settings required for a device acting as a time receiver in a PTP domain.

    Parameters:
        - sync_timeout (int): Timeout (in milliseconds or implementation-specific units) for receiving Sync messages.
        - sync_followup_timeout (int): Timeout for receiving Follow_Up messages after Sync.

    """
    model_config = {
        "extra": "forbid" 
    }
    type: typing.Literal["time_receiver"] = pydantic.Field(default="time_receiver")
    sync_timeout: int
    sync_followup_timeout: int

class PtpPdelayConfig(FlyncBaseModel):
    """
    Configuration for PTP peer delay (PDelay) messages.

    This class defines the interval for transmitting peer delay measurement messages used
    to estimate path delay between devices.

    Parameters:
        - log_tx_period (int): Logarithmic mean message interval for PDelay messages (2^x seconds). Range: -4 to 3.

    """
    model_config = {
        "extra": "forbid" 
    }
    log_tx_period: int = pydantic.Field(..., ge=-4, le=3)

class PtpPort(FlyncBaseModel):
    """
    PTP port configuration for an ECU (Electronic Control Unit).

    This class defines the configuration of a PTP port that may act as a transmitter or receiver,
    and optionally support peer delay measurements.

    Parameters:
        - domain_id (int): PTP domain identifier (used to separate multiple time sync domains). Must be >= 0.
        - src_port_identity (str): Unique identity string for the source port.
        - sync_config (Union[PtpTimeTransmitterConfig, PtpTimeReceiverConfig]): Sync behavior configuration.
        - pdelay_config (Optional[PtpPdelayConfig]): Optional configuration for peer delay measurements.

    """
    model_config = {
        "extra": "forbid" 
    }
    domain_id: int = pydantic.Field(..., ge=0)
    src_port_identity: str
    sync_config: Union[PtpTimeTransmitterConfig, PtpTimeReceiverConfig]
    pdelay_config: Optional[PtpPdelayConfig] = pydantic.Field(default=None)

"""Class associated with each ECU"""  
class PtpConfig(FlyncBaseModel):
    """
    Top-level PTP configuration for an ECU.

    Parameters:
        - cmlds_linkport_enabled (bool): Enable the Common Mean Link Delay Service (CMLDS) on the physical Link Port that these PTP ports share. 
                True -> share meanLinkDelay/neighborRateRatio across all domains using delayMechanism=COMMON_P2P. False -> instance-specific peer delay.
        - ptp_ports (List[PtpPort]): List of PTP port configurations contained in this ECU.
    """
    model_config = {
        "extra": "forbid"
    }
    cmlds_linkport_enabled: bool = pydantic.Field(default=False)
    ptp_ports: List[PtpPort] = pydantic.Field([])
    