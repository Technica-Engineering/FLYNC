from flync.helper_models import UniqueName
import pydantic,yaml
from pydantic import BaseModel, field_validator, Field, ConfigDict, PrivateAttr,ValidationError
import typing
import logging
from typing import List, Optional, Union, Literal, ClassVar, Dict, TYPE_CHECKING
from flync.base_model import FlyncBaseModel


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

class States(FlyncBaseModel):
    """
    List of global and fuunctional states supported in the system.

    Args:
        global_states: list of the global states.
        functional_states: list of the functional states
        
    """
    global_states: list[str]
    functional_states: list[str]
    
    def load_from_folder(base_dir):
        path_yaml=base_dir / "states"
        if path_yaml.exists():
            yaml_files = list(path_yaml.glob("*.yaml")) + list(path_yaml.glob("*.yml"))
            
            if yaml_files:
                with open(yaml_files[0], "r", encoding="utf-8") as file:
                    states = yaml.load(file, yaml.SafeLoader)
                return states
    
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
        - power_distributer_id (int): Represents the ID of the power distributer supplying the power
    
    """
    model_config = {
        "extra": "forbid" 
    }
    efuse_id: int = pydantic.Field()
    control_bit_position: int = pydantic.Field()
    global_state_participant: list[str] = pydantic.Field(default=[])
    functional_state_participant: list[str] = pydantic.Field(default=[])
    functional_state_requester: bool = pydantic.Field()
    class_id: Literal['A', 'B', 'C'] = pydantic.Field()
    shutdown_time: Optional[int] = pydantic.Field(default = None,ge=0)
    consumption_group: Optional[int] = pydantic.Field(default = None, ge=0)
    power_distributor_id: Optional[int] = pydantic.Field(default = None)
    
    @staticmethod
    def validate(ecus, all_states):
        # Check if there is only one VSM Master in the entire system. 
        vsm_masters = 0
        for ecu in ecus:
            for controller in ecu.controllers:
                for interface in controller.interfaces:
                    if interface.vsm_master:
                        vsm_masters = vsm_masters + 1            
        if vsm_masters > 1:
            raise ValueError("We cannot have more than one vsm masters in the system")
        
        # Check if the Power distributer is a class_id B or C ECU
        for ecu in ecus:
            for controller in ecu.controllers:
                if controller.power_distributor_config is not None:
                    for controller in ecu.controllers:      
                        for interface in controller.interfaces:  
                            result = interface.vsm_consumer_config.class_id =='B' or interface.vsm_consumer_config.class_id =='C'
                            if not result:
                                raise ValueError(f"We cannot have Power distributer for an ECU that is not class_id B or C. Controller {controller.name} of ECU {ecu.name} has class_id that is not B or C.")   
        
        # Check if the controllers within an ECU have same efuse id then they have the same control bit 
        all_ecu_ids=dict()
        for ecu in ecus:
            efuseids = dict()
            for controller in ecu.controllers:
                for interface in controller.interfaces:
                    if interface.vsm_consumer_config is not None and interface.vsm_consumer_config.efuse_id is not None:
                        efuse_id = interface.vsm_consumer_config.efuse_id
                        control_bit = interface.vsm_consumer_config.control_bit_position
                        if efuse_id in efuseids and efuseids[efuse_id]!= control_bit:
                            raise ValueError(f"If two consumers have the same eFuse ID, they should have the same control bit. ECU {ecu.name}")
                        if efuse_id not in efuseids:
                            efuseids.update({efuse_id: control_bit})
           
            # Check if EFuse IDs are unique across ECUs
            for key in efuseids:
                for key2 in all_ecu_ids:
                    value2 = all_ecu_ids[key2]
                    if key in value2:
                        raise ValueError(f"EFuse ID needs to be unique across different ECUs. EFuse ID {key} in {ecu.name} is repeated")
            
            # Check if control bit is unique across ECUs
            for key in efuseids:
                value = efuseids[key]
                for key2 in all_ecu_ids:
                    value2=all_ecu_ids[key2]
                    for key3 in value2:
                        value3 = value2[key3]
                        if value==value3:
                            raise ValueError(f"Control bit needs to be unique across different ECUs. Control bit {value} in {ecu.name} is repeated")
            all_ecu_ids.update({ecu.name:efuseids})

        # Check if a controller does not have its own eFuse ID, it shall share its control bit on ECU level.      
        for ecu in ecus:
            control_bit = []
            for controller in ecu.controllers:
                for interface in controller.interfaces:
                    if interface.vsm_consumer_config is not None and interface.vsm_consumer_config.control_bit_position is not None:
                        control_bit.append(interface.vsm_consumer_config.control_bit_position)
            for controller in ecu.controllers:
                for interface in controller.interfaces:
                    if interface.vsm_consumer_config is not None and interface.vsm_consumer_config.efuse_id is None:
                        if interface.vsm_consumer_config.control_bit_position and interface.vsm_consumer_config.control_bit_position not in control_bit:
                            raise ValueError(f"The controller {controller.name} does not have its own eFuse ID and it does not share its control bit on ECU {ecu.name} level.")

        
                
        
        # Check if power distributor IDs are flat 100 based numbers
        for ecu in ecus:
            for controller in ecu.controllers:
                for interface in controller.interfaces:
                    if interface.vsm_consumer_config is not None and interface.vsm_consumer_config.power_distributor_id is not None:
                        power_distributor_id = interface.vsm_consumer_config.power_distributor_id
                        if power_distributor_id % 100 != 0:
                            raise ValueError(f"The power distributor ID is not a flat 100 based number in {controller.name} of {ecu.name}")
                                       
        # Check if power distributor names are unique
        power_distributor_names = []
        power_distributor_ids = []
        for ecu in ecus:
            for controller in ecu.controllers:
                if controller.power_distributor_config is not None:
                    power_distributor_name = controller.power_distributor_config.name 
                    power_distributor_id = controller.power_distributor_config.id
                    if power_distributor_name in power_distributor_names:
                        raise ValueError(f"Power distributor names have to be unique. Controller {controller.name} of ECU {ecu.name}")
                    power_distributor_names.append(power_distributor_name)
                    power_distributor_ids.append(power_distributor_id)
        # Check if the power distributor actually exists in the system
   
        for ecu in ecus:
            for controller in ecu.controllers:
                for interface in controller.interfaces:
                    if interface.vsm_consumer_config is not None:
                        if interface.vsm_consumer_config.power_distributor_id not in power_distributor_ids:
                            raise ValueError(f"Power distributor {interface.vsm_consumer_config.power_distributor_id} should exist. VSM consumer config of interface {interface.name} of controller {controller.name} in ECU {ecu.name}")
                        
        # Check if there are no efuse configurations when there is no power distributor in the system
        efuses= 0
        power_distributors = 0
        for ecu in ecus:
            
            for controller in ecu.controllers:
                if controller.power_distributor_config is not None:
                    power_distributors = power_distributors + 1
                for interface in controller.interfaces:
                    if interface.vsm_consumer_config is not None and interface.vsm_consumer_config.efuse_id is not None:
                        efuses = efuses + 1
        if power_distributors == 0 and efuses>0:
            raise ValueError(f"The ECU {ecu.name} with no power distributor has an efuse connection") 
            
        # Check if each ECU contains a class_id
        for ecu in ecus:
            class_ids = []
            for controller in ecu.controllers:
                for interface in controller.interfaces:
                    if interface.vsm_consumer_config is not None:
                        class_ids.append(interface.vsm_consumer_config.class_id)
            if(len(class_ids))==0:
                raise ValueError(f"The ECU {ecu.name} has no class_id")

        # Check if eFuse IDs are inside Power Distribution Range
        pd_ids = [{}]
        for ecu in ecus:
            for controller in ecu.controllers:
                if controller.power_distributor_config is not None:
                    pd_ids.append(controller.power_distributor_config)
        for ecu in ecus:
            for controller in ecu.controllers:
                for interface in controller.interfaces:
                    if interface.vsm_consumer_config is not None and interface.vsm_consumer_config.efuse_id is not None:
                        efuse_id = interface.vsm_consumer_config.efuse_id
                        power_distributor_id = interface.vsm_consumer_config.power_distributor_id
                        range_efuse_id = None
                        for pd_id in pd_ids:
                            if pd_id:
                                if power_distributor_id == pd_id.id:
                                    range_efuse_id = pd_id.max_efuses_connected
                        if efuse_id is not None and power_distributor_id is not None and range_efuse_id is not None:
                            if abs(efuse_id-power_distributor_id) > range_efuse_id:
                                raise ValueError(f"eFuse Id is outside the Power distributor range for ECU {ecu.name} and controller {controller.name}")  
                            
        # Check if there is only one power distributer component per ECU or Zonal
        for ecu in ecus:
            power_distributors = 0
            for controller in ecu.controllers:
                if controller.power_distributor_config is not None:
                    power_distributors = power_distributors + 1
            if power_distributors > 1:
                raise ValueError(f"There are more than one power distributer component in {ecu.name}") 
                
        # Check if the global and functional states are defined in the global
        for ecu in ecus:
            for controller in ecu.controllers:
                for interface in controller.interfaces:
                    if interface.vsm_consumer_config is not None:
                        for state in interface.vsm_consumer_config.global_state_participant:
                            if state not in all_states.global_states:
                                raise ValueError(f"The global state {state} in VSM consumer config needs to be in the states defined. Interface {interface.name} of controller {controller.name} of ECU {ecu.name}") 
                        for state in interface.vsm_consumer_config.functional_state_participant:
                            if state not in all_states.functional_states:
                                raise ValueError(f"The functional state {state} in VSM consumer config needs to be in the states defined. Interface {interface.name} of controller {controller.name} of ECU {ecu.name}") 
                        

        




                    



                        
