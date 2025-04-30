from pydantic import BaseModel, field_validator, Field, ConfigDict, PrivateAttr
import typing
from typing import List, Optional, Union, ClassVar, Dict, TYPE_CHECKING
from ipaddress import IPv4Address, IPv6Address
import pydantic
from flync.base_model import FlyncBaseModel
if TYPE_CHECKING:
    from flync.flync_4_ecu.port import EcuPort
    from flync.flync_4_ecu.switch import SwitchPort
    from flync.flync_4_ecu.controller import ControllerInterface
    from flync.flync_4_ecu.ecu import Ecu


# BASE CLASSES FOR INTERNAL TOPOLOGY

class InternalConnection(FlyncBaseModel):
    type: str
    id: str
    component1_name: typing.Optional[str] = None
    component2_name: typing.Optional[str] = None
    _ecu: 'Ecu' = pydantic.PrivateAttr(default=None)

    def validate(self, ecu: 'Ecu'):
        self._ecu = ecu

class EcuPortToXConnection(InternalConnection):
    ecu_port_name: str = pydantic.Field(alias='ecu_port')
    _ecu_port: 'EcuPort' = pydantic.PrivateAttr(default=None)

    @property
    def ecu_port(self) -> 'EcuPort':
        return self._ecu_port
    
    @ecu_port.setter
    def ecu_port(self, val: 'EcuPort'):
        """
        this allows me to do <connection>.ecu_port = <some-other-port>
        """
        # we would have to make sure that "val" is a child of "our" Ecu --> run validation on assignment
        self.ecu_port_name = val.name
        self._ecu_port = val
        self.validate(self._ecu)

    def validate(self, ecu: 'Ecu'):
        self._ecu_port = {p.name: p for p in ecu.ports}[self.ecu_port_name]
        return super().validate(ecu)

class SwitchPortToXConnection(InternalConnection):
    ecu_switch_port_name: str = pydantic.Field(alias='switch_port')
    _ecu_switch_port: 'SwitchPort' = pydantic.PrivateAttr(default=None)

    @property
    def ecu_switch_port(self) -> 'SwitchPort':
        return self._ecu_switch_port
    
    @ecu_switch_port.setter
    def ecu_switch_port(self, val: 'SwitchPort'):
        """
        this allows me to do <connection>.ecu_switch_port = <some-other-port>
        """
        # we would have to make sure that "val" is a child of "our" Ecu --> run validation on assignment
        self.ecu_switch_port_name = val.name
        self._ecu_switch_port = val
        self.validate(self._ecu)

    def validate(self, ecu: 'Ecu'):
        self._ecu_switch_port = {p.name: p for p in ecu.get_all_switch_internal_ports()}[self.ecu_switch_port_name]
        return super().validate(ecu)

class EcuPortToSwitchPort(EcuPortToXConnection):
    type: typing.Literal["ecu_port_to_switch_port"] = pydantic.Field("ecu_port_to_switch_port")
    
    switch_port_name: str = pydantic.Field(alias='switch_port')

    _switch_port: 'SwitchPort' = pydantic.PrivateAttr(default=None)

    @property
    def switch_port(self) -> 'SwitchPort':
        return self._switch_port

    def validate(self, ecu: 'Ecu'):
        super().validate(ecu)
        self._switch_port = {s.name: s for s in ecu.get_all_switch_external_ports()}[self.switch_port_name]
        
        mii_port = self.ecu_port.mii_config
        mii_sw_port = self.switch_port.mii_config

        # Look for wrong config variants: neither external or internal PHYs used
        if (not mii_port or mii_port is None) and (mii_sw_port and mii_sw_port is not None):
            raise ValueError(f"Invalid MII config in connection {self.id}: {self.ecu_port_name} ↔ {self.switch_port_name} which is not correct neither for external or internal PHY variants.")
        if (mii_port and mii_port is not None) and (not mii_sw_port or mii_sw_port is None):
            raise ValueError(f"Invalid MII config in connection {self.id}: {self.ecu_port_name} ↔ {self.switch_port_name} which is not correct neither for external or internal PHY variants.")
        
        # External PHY is used for this connection
        if (mii_port and mii_port is not None) and (mii_sw_port and mii_sw_port is not None):
            if mii_port.mode == mii_sw_port.mode:
                    raise ValueError(f"Incompatible MII Mode: {self.ecu_port.name} ({mii_port.mode}) ↔ {self.switch_port.name}({mii_sw_port.mode})")
            if mii_port.speed != mii_sw_port.speed:
                    raise ValueError(f"Incompatible MII Speed: {self.ecu_port.name} ({mii_port.speed}) ↔ {self.switch_port.name}({mii_sw_port.speed})")
            if mii_port.type != mii_sw_port.type:
                    raise ValueError(f"Incompatible MII Type: {self.ecu_port.name} ({mii_port.type}) ↔ {self.switch_port.name}({mii_sw_port.type})")
            
            self.logger.info(f"MII Config for connection {self.id} of ECU '{ecu.name}' using an external PHY are correct and compatible")
            
        # Internal PHY on the controller side is used for this connection
        if (not mii_port or mii_port is None) and (not mii_sw_port or mii_sw_port is None):
            self.logger.info(f"MII Config for connection {self.id} of ECU '{ecu.name}' using an internal PHY are correct and compatible")


class EcuPortToControllerInterface(EcuPortToXConnection):
    type: typing.Literal["ecu_port_to_controller_interface"] = pydantic.Field("ecu_port_to_controller_interface")

    _iface: 'ControllerInterface' = pydantic.PrivateAttr(default=None)
    iface_name: str = pydantic.Field(alias="controller_interface")

    @property
    def iface(self) -> 'ControllerInterface':
        return self._iface
    
    def validate(self, ecu: 'Ecu'):
        self._iface = {c.name: c for c in ecu.get_all_interfaces()}[self.iface_name]
        super().validate(ecu)

        '''Validation of the MII compatibility of the connection'''

        mii_port = self.ecu_port.mii_config
        mii_iface = self.iface.mii_config

        # Case: Invalid config (only one has MII Config, neither purely external nor internal PHY)
        if (mii_port is None and mii_iface is not None) or (mii_port is not None and mii_iface is None):
            raise ValueError(f"Invalid MII config in connection {self.id}: {self.ecu_port.name} ↔ {self.iface.name} (MII mismatch for PHY type).")

        # Case: External PHY - both must have MII Config and be compatible
        if mii_port and mii_iface:
            if mii_port.mode == mii_iface.mode:
                raise ValueError(f"Incompatible MII Mode: {self.ecu_port.name} ({mii_port.mode}) ↔ {self.iface.name} ({mii_iface.mode})")
            if mii_port.speed != mii_iface.speed:
                raise ValueError(f"Incompatible MII Speed: {self.ecu_port.name} ({mii_port.speed}) ↔ {self.iface.name} ({mii_iface.speed})")
            if mii_port.type != mii_iface.type:
                raise ValueError(f"Incompatible MII Type: {self.ecu_port.name} ({mii_port.type}) ↔ {self.iface.name} ({mii_iface.type})")

            self.logger.info(f"MII Config for connection {self.id} of ECU '{ecu.name}' using an external PHY are correct and compatible.")

        # Case: Internal PHY - neither should have MII Config
        if not mii_port and not mii_iface:
            self.logger.info(f"MII Config for connection {self.id} of ECU '{ecu.name}' using an internal PHY are correct and compatible.")
        


class SwitchPortToControllerInterface(SwitchPortToXConnection):
    type: typing.Literal["switch_port_to_controller_interface"] = pydantic.Field("switch_port_to_controller_interface")

    _iface: 'ControllerInterface' = pydantic.PrivateAttr(default=None)
    iface_name: str = pydantic.Field(alias="controller_interface")

    @property
    def iface(self) -> 'ControllerInterface':
        return self._iface
    
    def validate(self, ecu: 'Ecu'):
        self._iface = {c.name: c for c in ecu.get_all_interfaces()}[self.iface_name]
        super().validate(ecu)
        mii_switch_port = self.ecu_switch_port.mii_config
        mii_iface = self.iface.mii_config

        # Case: Correct - both must have MII Config and be compatible
        if mii_switch_port and mii_iface:
            if mii_switch_port.mode == mii_iface.mode:
                raise ValueError(f"Incompatible MII Mode: {self.ecu_switch_port.name} ({mii_switch_port.mode}) ↔ {self.iface.name} ({mii_iface.mode})")
            if mii_switch_port.speed != mii_iface.speed:
                raise ValueError(f"Incompatible MII Speed: {self.ecu_switch_port.name} ({mii_switch_port.speed}) ↔ {self.iface.name} ({mii_iface.speed})")
            if mii_switch_port.type != mii_iface.type:
                raise ValueError(f"Incompatible MII Type: {self.ecu_switch_port.name} ({mii_switch_port.type}) ↔ {self.iface.name} ({mii_iface.type})")

            self.logger.info(f"MII Config for connection {self.id} of ECU '{ecu.name}' are correct and compatible.")

        # Case: Not correct MII config
        if not mii_switch_port or not mii_iface:
            raise ValueError(f"Invalid MII config in connection {self.id}: {self.ecu_switch_port.name} ↔ {self.iface.name} (MII configuration missing).")


class SwitchPortToSwitchPort(SwitchPortToXConnection):
    type: typing.Literal["switch_to_switch_same_ecu"] = pydantic.Field("switch_to_switch_same_ecu")

    _switch2_port: 'SwitchPort' = pydantic.PrivateAttr(default=None)
    switch2_port_name: str = pydantic.Field(alias="switch2_port")

    @property
    def switch2_port(self) -> 'SwitchPort':
        return self._switch2_port
    
    def validate(self, ecu: 'Ecu'):
        self._switch2_port = {c.name: c for c in ecu.get_all_switch_internal_ports()}[self.switch2_port_name]
        super().validate(ecu)
        mii_switch_port = self.ecu_switch_port.mii_config
        mii_switch2_port = self.switch2_port.mii_config

        # Case: Correct - both must have MII Config and be compatible
        if mii_switch_port and mii_switch2_port:
            if mii_switch_port.mode == mii_switch2_port.mode:
                raise ValueError(f"Incompatible MII Mode: {self.ecu_switch_port.name} ({mii_switch_port.mode}) ↔ {self.switch2_port.name} ({mii_switch2_port.mode})")
            if mii_switch_port.speed != mii_switch2_port.speed:
                raise ValueError(f"Incompatible MII Speed: {self.ecu_switch_port.name} ({mii_switch_port.speed}) ↔ {self.switch2_port.name} ({mii_switch2_port.speed})")
            if mii_switch_port.type != mii_switch2_port.type:
                raise ValueError(f"Incompatible MII Type: {self.ecu_switch_port.name} ({mii_switch_port.type}) ↔ {self.switch2_port.name} ({mii_switch2_port.type})")

            self.logger.info(f"MII Config for connection {self.id} of ECU '{ecu.name}' are correct and compatible.")

        # Case: Not correct MII config
        if not mii_switch_port or not mii_switch2_port:
            raise ValueError(f"Invalid MII config in connection {self.id}: {self.ecu_switch_port.name} ↔ {self.switch2_port.name} (MII configuration missing).")
        
class ControllerInterfaceToControllerInterface(InternalConnection):
    type: typing.Literal["controller_interface_to_controller_interface"] = pydantic.Field("controller_interface_to_controller_interface")
    ecu_iface1_name: str = pydantic.Field(alias='controller_interface1')
    _ecu_iface1: 'ControllerInterface' = pydantic.PrivateAttr(default=None)

    ecu_iface2_name: str = pydantic.Field(alias='controller_interface2')
    _ecu_iface2: 'ControllerInterface' = pydantic.PrivateAttr(default=None)

    @property
    def ecu_iface1(self) -> 'ControllerInterface':
        return self._ecu_iface1
    
    @ecu_iface1.setter
    def ecu_iface1(self, val: 'ControllerInterface'):
        """
        this allows me to do <connection>.ecu_iface1 = <some-other-port>
        """
        # we would have to make sure that "val" is a child of "our" Ecu --> run validation on assignment
        self.ecu_iface1_name = val.name
        self._ecu_iface1 = val
        self.validate(self._ecu)

    @property
    def ecu_iface2(self) -> 'ControllerInterface':
        return self._ecu_iface2
    
    @ecu_iface2.setter
    def ecu_iface2(self, val: 'ControllerInterface'):
        """
        this allows me to do <connection>.ecu_iface2 = <some-other-port>
        """
        # we would have to make sure that "val" is a child of "our" Ecu --> run validation on assignment
        self.ecu_iface2_name = val.name
        self._ecu_iface2 = val
        self.validate(self._ecu)

    def validate(self, ecu: 'Ecu'):
        self._ecu_iface1 = {p.name: p for p in ecu.get_all_interfaces()}[self.ecu_iface1_name]
        self._ecu_iface2 = {p.name: p for p in ecu.get_all_interfaces()}[self.ecu_iface2_name]
        super().validate(ecu)
    
        mii_iface1 = self.ecu_iface1.mii_config
        mii_iface2 = self.ecu_iface2.mii_config

        # Case: Correct - both must have MII Config and be compatible
        if mii_iface1 and mii_iface2:
            if mii_iface1.mode == mii_iface2.mode:
                raise ValueError(f"Incompatible MII Mode: {self.ecu_iface1.name} ({mii_iface1.mode}) ↔ {self.ecu_iface2.name} ({mii_iface2.mode})")
            if mii_iface1.speed != mii_iface2.speed:
                raise ValueError(f"Incompatible MII Speed: {self.ecu_iface1.name} ({mii_iface1.speed}) ↔ {self.ecu_iface2.name} ({mii_iface2.speed})")
            if mii_iface1.type != mii_iface2.type:
                raise ValueError(f"Incompatible MII Type: {self.ecu_iface1.name} ({mii_iface1.type}) ↔ {self.ecu_iface2.name} ({mii_iface2.type})")

            self.logger.info(f"MII Config for connection {self.id} of ECU '{ecu.name}' are correct and compatible.")

        # Case: Not correct MII config
        if not mii_iface1 or not mii_iface2:
            raise ValueError(f"Invalid MII config in connection {self.id}: {self.ecu_iface1.name} ↔ {self.ecu_iface2.name} (MII configuration missing).")
    
class InternalConnectionUnion(pydantic.RootModel):
    root: Union[EcuPortToSwitchPort, EcuPortToControllerInterface, SwitchPortToControllerInterface, 
                            SwitchPortToSwitchPort, ControllerInterfaceToControllerInterface] = pydantic.Field(discriminator='type')

class InternalTopology(FlyncBaseModel):
    connections: List[InternalConnectionUnion] = pydantic.Field([])

    def get_all_connections(self):
        return self.connections