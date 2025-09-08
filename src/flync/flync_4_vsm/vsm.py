from flync.helper_models import UniqueName
import pydantic
from pydantic import BaseModel, field_validator, Field, ConfigDict, PrivateAttr,ValidationError
import typing
import logging
from typing import List, Optional, Union, Literal, ClassVar, Dict, TYPE_CHECKING
from flync.base_model import FlyncBaseModel

class GlobalStates(FlyncBaseModel):
    """
    Represents the Global state parameters that can be set in the VSM consumer config.

    Args:
        - parking (bool): 
        - veh_off_user_on (bool):
        - veh_on_user_on (bool):
        - veh_on_user_off (bool):
    """
    model_config = {
        "extra": "forbid" 
    }
    
    parking: bool = pydantic.Field()
    veh_off_user_on: bool = pydantic.Field()
    veh_on_user_on: bool = pydantic.Field()
    veh_on_user_off: bool = pydantic.Field()
    
class FunctionalStates(FlyncBaseModel):
    """
    Represents the Functional state parameters that can be set in the VSM consumer config.

    Args:
        - entertainment_system (bool):
        - critical_ps (bool):
        - ext_lights (bool): 
        - int_lights (bool):
        
    """
    model_config = {
        "extra": "forbid" 
    }
    entertainment_system: bool = pydantic.Field()
    critical_ps: bool = pydantic.Field()
    ext_lights: bool = pydantic.Field()
    int_lights: bool = pydantic.Field()

class PowerDistributor(FlyncBaseModel):
    """
    Represent the attributes of the power distributor if present in the VSM consumer config.
    
    Args:
        - name(str): name of the power distributor.
        - id(int): unique ID of the power distributor.
        - max_efuses_connected(int): max number of controllers powered by the power distributor.
    """
    model_config = {
        "extra": "forbid" 
    }
    name: str = pydantic.Field()
    id: int = pydantic.Field()
    max_efuses_connected: int = pydantic.Field()
    
class VSMConfig(FlyncBaseModel):
    """
    Represents a consumer vsm config on a controller interface. The consumer can have only a Power distributor, a power distributor and other services, or a ECU without 
    a power distributor and with an efuse. 

    Parameters:
        - efuse_id (int): The unique ID of the efuse powering on the controller.
        - control_bit_position (int) : The bit position in the ECU control message used for powering on the controller.
        - global_state_participant (GlobalStates): Represents the Global States services that are part of the controller.
        - functional_state_participant (FunctionalStates): Represents the Function States services that are part of the controller.
        - functional_state_requester (bool): Allows an ECU to request functional states of other ECU
        - class_id(Literal): represents the class of ECU. A,B or C.
        - shutdown_time (int): The time ECU takes to shut down after the last control message is received
        - consumption_group (int): Represents the consumption group the controller is a part of.
    
    """
    model_config = {
        "extra": "forbid" 
    }
    efuse_id: int = pydantic.Field()
    control_bit_position: int = pydantic.Field()
    global_state_participant: GlobalStates = pydantic.Field()
    functional_state_participant: FunctionalStates = pydantic.Field()
    functional_state_requester: bool = pydantic.Field()
    class_id: Literal['A', 'B', 'C'] = pydantic.Field()
    shutdown_time: Optional[int] = pydantic.Field(default = None)
    consumption_group: Optional[int] = pydantic.Field(default = None)
    power_distributor: Optional[PowerDistributor] = pydantic.Field(default = None)
    
    @staticmethod
    def validate(ecus):
        # Check if there is only one VSM Master in the entire system. 
        vsm_masters = 0
        for ecu in ecus:
            for controller in ecu.controllers:
                for interface in controller.interfaces:
                    if interface.vsm_master:
                        vsm_masters = vsm_masters + 1
                        if interface.vsm_consumer_config and interface.vsm_consumer_config.power_distributor is not None:
                            raise ValueError(f"The same controller cannot be a VSM master and have a power distributor. Controller {controller.name} of ECU {ecu.name}")
                        
                    
        # Check if there is only one VSM Master in the entire system.                
        if vsm_masters > 1:
            raise ValueError("We cannot have more than one vsm masters in the system")
        
        # Check if there is more than one vsm consumers per ECU
        for ecu in ecus:
            vsm_consumer = 0
            for controller in ecu.controllers:
                for interface in controller.interfaces:
                    if interface.vsm_consumer_config is not None:
                        vsm_consumer = vsm_consumer + 1
            if vsm_consumer > 1:
                raise ValueError(f"We cannot have more than 1 one vsm consumer config per ECU. Controller {controller.name} of ECU {ecu.name}")                   
        
        # Efuses Id are unique
        # Control bits are unique
        efuses = []
        control_bits = []
        for ecu in ecus:
            for controller in ecu.controllers:
                for interface in controller.interfaces:
                    if interface.vsm_consumer_config is not None:
                        control_bit = interface.vsm_consumer_config.control_bit_position
                        efuse_id = interface.vsm_consumer_config.efuse_id 
                        if control_bit in control_bits:
                            raise ValueError(f"Control Bits have to be unique for VSM config. Controller {controller.name} of ECU {ecu.name}")
                        control_bits.append(control_bit)
                        
                        if efuse_id in efuses:
                            raise ValueError(f"EFuse ID have to be unique. Controller {controller.name} of ECU {ecu.name}")
                        
                        efuses.append(efuse_id)
        
        