import logging
import typing
from typing import TYPE_CHECKING, List, Union

import pydantic

import flync.core.utils.base_utils as utils
import flync.core.utils.common_validators as common_validators
from flync.core.base_models.base_model import (
    FlyncBaseModel,
    register_flync_model,
)

if TYPE_CHECKING:
    from flync.model.flync_4_ecu.controller import ControllerInterface
    from flync.model.flync_4_ecu.ecu import Ecu
    from flync.model.flync_4_ecu.port import EcuPort
    from flync.model.flync_4_ecu.switch import SwitchPort


class InternalConnection(FlyncBaseModel):
    """
    Represents a base internal connection between two
    ECU components.

    Parameters
    ----------
    type : str
        The type of the connection.

    id : str
        Unique identifier for the connection.

    component1_name : str, optional
        Name of the first component in the connection.

    component2_name : str, optional
        Name of the second component in the connection.

    Private Attributes
    ------------------
    _ecu : :class:`~flync.model.flync_4_ecu.ecu.Ecu`
        The ECU object to which this connection belongs.
        Managed internally.
    """

    type: str
    id: str
    component1_name: typing.Optional[str] = None
    component2_name: typing.Optional[str] = None
    _ecu: "Ecu" = pydantic.PrivateAttr(default=None)

    def validate(self, ecu: "Ecu"):
        self._ecu = ecu


class EcuPortToXConnection(InternalConnection):
    """
    Base class for connections from an ECU port to another
    ECU component.

    Parameters
    ----------
    ecu_port_name : str
        Name of the ECU port (alias: ``ecu_port``).

    Private Attributes
    ------------------
    _ecu_port : :class:`~flync.model.flync_4_ecu.port.EcuPort`
        Internal reference to the actual ECU port object.
        Managed privately.
    """

    ecu_port_name: str = pydantic.Field(alias="ecu_port")
    _ecu_port: "EcuPort" = pydantic.PrivateAttr(default=None)

    @property
    def ecu_port(self) -> "EcuPort":
        return self._ecu_port

    @ecu_port.setter
    def ecu_port(self, val: "EcuPort"):
        """
        this allows to do <connection>.ecu_port = <some-other-port>
        """
        # we would have to make sure that "val" is a child of "our" Ecu
        # --> run validation on assignment
        self.ecu_port_name = val.name
        self._ecu_port = val
        self.validate(self._ecu)

    def validate(self, ecu: "Ecu"):
        self._ecu_port = {p.name: p for p in ecu.ports}[self.ecu_port_name]
        return super().validate(ecu)


class SwitchPortToXConnection(InternalConnection):
    """
    Base class for connections from an ECU switch port to another component.

    Parameters
    ----------
    ecu_switch_port_name : str
        Name of the ECU switch port (alias: ``switch_port``).

    Private Attributes
    ------------------
    _ecu_switch_port : :class:`~flync.model.flync_4_ecu.switch.SwitchPort`
        Internal reference to the actual switch port object.
        Managed privately.
    """

    ecu_switch_port_name: str = pydantic.Field(alias="switch_port")
    _ecu_switch_port: "SwitchPort" = pydantic.PrivateAttr(default=None)

    @property
    def ecu_switch_port(self) -> "SwitchPort":
        return self._ecu_switch_port

    @ecu_switch_port.setter
    def ecu_switch_port(self, val: "SwitchPort"):
        """
        this allows to do <connection>.ecu_switch_port = <some-other-port>
        """
        # we would have to make sure that "val" is a child of "our" Ecu
        # --> run validation on assignment
        self.ecu_switch_port_name = val.name
        self._ecu_switch_port = val
        self.validate(self._ecu)

    def validate(self, ecu: "Ecu"):
        self._ecu_switch_port = {
            p.name: p for p in ecu.get_all_switch_ports()
        }[self.ecu_switch_port_name]
        return super().validate(ecu)


class EcuPortToSwitchPort(EcuPortToXConnection):
    """
    Represents a connection from an ECU port to a switch port.

    Parameters
    ----------
    type : Literal["ecu_port_to_switch_port"]
        Type of the connection. Fixed to ``"ecu_port_to_switch_port"``.

    switch_port_name : str
        Name of the switch port (alias: ``switch_port``).

    Private Attributes
    ------------------
    _switch_port : :class:`~flync.model.flync_4_ecu.switch.SwitchPort`
        Internal reference to the actual SwitchPort object.
        Managed privately.
    """

    type: typing.Literal["ecu_port_to_switch_port"] = pydantic.Field(
        "ecu_port_to_switch_port"
    )

    switch_port_name: str = pydantic.Field(alias="switch_port")

    _switch_port: "SwitchPort" = pydantic.PrivateAttr(default=None)

    @property
    def switch_port(self) -> "SwitchPort":
        return self._switch_port

    def validate(self, ecu: "Ecu"):
        super().validate(ecu)
        self._switch_port = {s.name: s for s in ecu.get_all_switch_ports()}[
            self.switch_port_name
        ]

        mii_port = self.ecu_port.mii_config
        mii_sw_port = self.switch_port.mii_config

        # Look for wrong config variants: neither external nor internal PHYs
        # used
        if (not mii_port or mii_port is None) and (
            mii_sw_port and mii_sw_port is not None
        ):
            raise ValueError(
                f"Invalid MII config in connection {self.id}: "
                f"{self.ecu_port_name} ↔ {self.switch_port_name} which is not "
                f"correct neither for external or internal PHY variants."
            )
        if (mii_port and mii_port is not None) and (
            not mii_sw_port or mii_sw_port is None
        ):
            raise ValueError(
                f"Invalid MII config in connection {self.id}: "
                f"{self.ecu_port_name} ↔ {self.switch_port_name} which is not"
                f" correct neither for external or internal PHY variants."
            )

        # External PHY is used for this connection
        if (mii_port and mii_port is not None) and (
            mii_sw_port and mii_sw_port is not None
        ):
            if mii_port.mode == mii_sw_port.mode:
                raise ValueError(
                    f"Incompatible MII Mode: {self.ecu_port.name} "
                    f"({mii_port.mode}) ↔ {self.switch_port.name}"
                    f"({mii_sw_port.mode})"
                )
            if mii_port.speed != mii_sw_port.speed:
                raise ValueError(
                    f"Incompatible MII Speed: {self.ecu_port.name} "
                    f"({mii_port.speed}) ↔ {self.switch_port.name}"
                    f"({mii_sw_port.speed})"
                )
            if mii_port.type != mii_sw_port.type:
                raise ValueError(
                    f"Incompatible MII Type: {self.ecu_port.name} "
                    f"({mii_port.type}) ↔ {self.switch_port.name}"
                    f"({mii_sw_port.type})"
                )

            self.logger.info(
                f"MII Config for connection {self.id} of ECU '{ecu.name}' "
                f"using an external PHY are correct and compatible"
            )

        # Internal PHY on the controller side is used for this connection
        if (not mii_port or mii_port is None) and (
            not mii_sw_port or mii_sw_port is None
        ):
            self.logger.info(
                f"MII Config for connection {self.id} of ECU '{ecu.name}' "
                f"using an internal PHY are correct and compatible"
            )

        if self.ecu_port.mdi_config and self.switch_port.traffic_classes:
            common_validators.validate_traffic_classes(
                self.switch_port.traffic_classes,
                self.ecu_port.mdi_config.speed,
            )

        # Once everything is validated, copy MDI config to Switch Port from
        # ECU Port.
        self.switch_port.copy_mdi_config_to_switch(self.ecu_port.mdi_config)


class EcuPortToControllerInterface(EcuPortToXConnection):
    """
    Represents a connection from an ECU port to a controller interface.

    Parameters
    ----------
    type : Literal["ecu_port_to_controller_interface"]
        Type of the connection. Fixed to ``"ecu_port_to_controller_interface"``.

    iface_name : str
        Name of the controller interface (alias: ``controller_interface``).

    Private Attributes
    ------------------
    _iface : :class:`~flync.model.flync_4_ecu.controller.ControllerInterface`
        Internal reference to the actual ControllerInterface object.
        Managed privately.
    """

    type: typing.Literal["ecu_port_to_controller_interface"] = pydantic.Field(
        "ecu_port_to_controller_interface"
    )

    _iface: "ControllerInterface" = pydantic.PrivateAttr(default=None)
    iface_name: str = pydantic.Field(alias="controller_interface")

    @property
    def iface(self) -> "ControllerInterface":
        return self._iface

    def validate(self, ecu: "Ecu"):
        self._iface = {c.name: c for c in ecu.get_all_interfaces()}[
            self.iface_name
        ]
        super().validate(ecu)

        """Validation of the MII compatibility of the connection"""

        mii_port = self.ecu_port.mii_config
        mii_iface = self.iface.mii_config

        # Case: Invalid config (only one has MII Config,
        # neither purely external nor internal PHY)
        if (mii_port is None and mii_iface is not None) or (
            mii_port is not None and mii_iface is None
        ):
            raise ValueError(
                f"Invalid MII config in connection {self.id}: "
                f"{self.ecu_port.name} ↔ {self.iface.name} "
                f"(MII mismatch for PHY type)."
            )

        # Case: External PHY - both must have MII Config and be compatible
        if mii_port and mii_iface:
            if mii_port.mode == mii_iface.mode:
                raise ValueError(
                    f"Incompatible MII Mode: {self.ecu_port.name} "
                    f"({mii_port.mode}) ↔ {self.iface.name} "
                    f"({mii_iface.mode})"
                )
            if mii_port.speed != mii_iface.speed:
                raise ValueError(
                    f"Incompatible MII Speed: {self.ecu_port.name} "
                    f"({mii_port.speed}) ↔ {self.iface.name} "
                    f"({mii_iface.speed})"
                )
            if mii_port.type != mii_iface.type:
                raise ValueError(
                    f"Incompatible MII Type: {self.ecu_port.name} "
                    f"({mii_port.type}) ↔ {self.iface.name} ({mii_iface.type})"
                )

            self.logger.info(
                f"MII Config for connection {self.id} of ECU '{ecu.name}' "
                f"using an external PHY are correct and compatible."
            )

        # Case: Internal PHY - neither should have MII Config
        if not mii_port and not mii_iface:
            self.logger.info(
                f"MII Config for connection {self.id} of ECU '{ecu.name}' "
                f"using an internal PHY are correct and compatible."
            )

        # Check if HTB rate in the controller interface is less than link
        # speed of the interface

        if mii_iface:
            speed = mii_iface.speed
        else:
            speed = self.ecu_port.mdi_config.speed
        if self.iface.htb:
            sum_child_rates = 0
            for child in self.iface.htb.child_classes:
                sum_child_rates = sum_child_rates + child.rate
            if sum_child_rates > speed:
                raise ValueError(
                    f"Incompatible HTB config for {self.iface_name} of "
                    f"ecu {ecu.name}. Sum of all child classes rates should "
                    f"be less than link speed."
                )


class SwitchPortToControllerInterface(SwitchPortToXConnection):
    """
    Represents a connection from a switch port to a controller interface.

    Parameters
    ----------
    type : Literal["switch_port_to_controller_interface"]
        Type of the connection.
        Fixed to ``"switch_port_to_controller_interface"``.

    iface_name : str
        Name of the controller interface (alias: ``controller_interface``).

    Private Attributes
    ------------------
    _iface : :class:`~flync.model.flync_4_ecu.controller.ControllerInterface`
        Internal reference to the actual ControllerInterface object.
        Managed privately.
    """

    type: typing.Literal["switch_port_to_controller_interface"] = (
        pydantic.Field("switch_port_to_controller_interface")
    )

    _iface: "ControllerInterface" = pydantic.PrivateAttr(default=None)
    iface_name: str = pydantic.Field(alias="controller_interface")

    @property
    def iface(self) -> "ControllerInterface":
        return self._iface

    def validate(self, ecu: "Ecu"):
        self._iface = {c.name: c for c in ecu.get_all_interfaces()}[
            self.iface_name
        ]
        super().validate(ecu)
        mii_switch_port = self.ecu_switch_port.mii_config
        mii_iface = self.iface.mii_config

        # Case: Correct - both must have MII Config and be compatible
        if mii_switch_port and mii_iface:
            if mii_switch_port.mode == mii_iface.mode:
                raise ValueError(
                    f"Incompatible MII Mode: {self.ecu_switch_port.name} "
                    f"({mii_switch_port.mode}) ↔ {self.iface.name} "
                    f"({mii_iface.mode})"
                )
            if mii_switch_port.speed != mii_iface.speed:
                raise ValueError(
                    f"Incompatible MII Speed: {self.ecu_switch_port.name} "
                    f"({mii_switch_port.speed}) ↔ {self.iface.name} "
                    f"({mii_iface.speed})"
                )
            if mii_switch_port.type != mii_iface.type:
                raise ValueError(
                    f"Incompatible MII Type: {self.ecu_switch_port.name} "
                    f"({mii_switch_port.type}) ↔ {self.iface.name} "
                    f"({mii_iface.type})"
                )

            self.logger.info(
                f"MII Config for connection {self.id} of ECU '{ecu.name}' "
                f"are correct and compatible."
            )

        # Case: Not correct MII config
        if not mii_switch_port or not mii_iface:
            raise ValueError(
                f"Invalid MII config in connection {self.id}: "
                f"{self.ecu_switch_port.name} ↔ {self.iface.name} "
                f"(MII configuration missing)."
            )

        self.logger.info("PTP config valid.")
        ptp_config_switch_port = self.ecu_switch_port.ptp_config
        ptp_config_controller_iface = self._iface.ptp_config

        if (
            ptp_config_switch_port and ptp_config_controller_iface is None
        ) or (ptp_config_controller_iface and ptp_config_switch_port is None):
            raise ValueError(
                f"Incompatible PTP config: PTP config not present in "
                f"{self.ecu_switch_port.name} or {self.iface.name} of "
                f"{ecu.name}"
            )

        if ptp_config_switch_port and ptp_config_controller_iface:
            switch_ports = ptp_config_switch_port.ptp_ports
            iface_ports = ptp_config_controller_iface.ptp_ports

            for switch_port in switch_ports:
                domain = switch_port.domain_id
                iface_port = next(
                    (p for p in iface_ports if p.domain_id == domain), None
                )
                if iface_port is None:
                    raise ValueError(
                        f"Incompatible PTP Config: Domain {domain} "
                        f"not present in {self._iface.name} of {ecu.name}"
                    )
                if switch_port.sync_config.type == iface_port.sync_config.type:
                    raise ValueError(
                        f"Incompatible PTP Config: Same sync type in domain "
                        f"{domain} on both {self.ecu_switch_port.name} and "
                        f"{self._iface.name} of {ecu.name}"
                    )

            for iface_port in iface_ports:
                domain = iface_port.domain_id
                switch_port = next(
                    (p for p in switch_ports if p.domain_id == domain), None
                )
                if switch_port is None:
                    raise ValueError(
                        f"Incompatible PTP Config: Domain {domain} "
                        f"not present in {self.ecu_switch_port.name} "
                        f"of {ecu.name}"
                    )
                if iface_port.sync_config.type == switch_port.sync_config.type:
                    raise ValueError(
                        f"Incompatible PTP Config: Same sync type in domain "
                        f"{domain} on both {self._iface.name} and "
                        f"{self.ecu_switch_port.name} of {ecu.name}"
                    )

            if (
                ptp_config_switch_port.cmlds_linkport_enabled
                != ptp_config_controller_iface.cmlds_linkport_enabled
            ):
                self.logger.warning(
                    f"CMLDS mismatch: {self.ecu_switch_port.name} has "
                    f"cmlds_linkport_enabled="
                    f"{ptp_config_switch_port.cmlds_linkport_enabled}, but "
                    f"{self._iface.name} has "
                    f"{ptp_config_controller_iface.cmlds_linkport_enabled}"
                )

            self.logger.info(f"PTP config of {ecu.name} is valid.")

        # Check if macsec_config is compatible

        macsec_switch = self.ecu_switch_port.macsec_config
        macsec_interface = self.iface.macsec_config

        if (macsec_switch and not macsec_interface) or (
            macsec_interface and not macsec_switch
        ):
            raise ValueError(
                f"Incomplete MACSec Config. Both switch port "
                f"{self.ecu_switch_port.name} and interface {self.iface_name} "
                f"should have macsec config"
            )
        if macsec_switch and macsec_interface:
            if not macsec_switch.mka_enabled and macsec_interface.mka_enabled:
                raise ValueError(
                    f"MacSec should be enabled in both - port "
                    f"{self.ecu_switch_port.name} and interface "
                    f"{self.iface_name}"
                )
            if macsec_switch.mka_enabled and not macsec_interface.mka_enabled:
                raise ValueError(
                    f"MacSec should be enabled in both - port "
                    f"{self.ecu_switch_port.name} and interface "
                    f"{self.iface_name}"
                )
            if macsec_switch.macsec_mode != macsec_interface.macsec_mode:
                raise ValueError(
                    f"Both port {self.ecu_switch_port.name} and interface "
                    f"{self.iface_name} should have similar macsec_mode"
                )

        self.logger.info(f"MACSec config of {ecu.name} valid.")

        # Check if HTB rate in the controller interface is less than
        # link speed of the interface

        speed = mii_iface.speed
        if self.iface.htb:
            sum_child_rates = 0
            for child in self.iface.htb.child_classes:
                sum_child_rates = sum_child_rates + child.rate
            if sum_child_rates > speed:
                raise ValueError(
                    f"Incompatible HTB config for {self.iface_name} of ecu "
                    f"{ecu.name}. Sum of all child classes rates should be "
                    f"less than link speed."
                )


class SwitchPortToSwitchPort(SwitchPortToXConnection):
    """
    Represents a connection between two switch ports on the same ECU.

    Parameters
    ----------
    type : Literal["switch_to_switch_same_ecu"]
        Type of the connection. Fixed to ``"switch_to_switch_same_ecu"``.

    switch2_port_name : str
        Name of the second switch port (alias: ``switch2_port``).

    Private Attributes
    ------------------
    _switch2_port : :class:`~flync.model.flync_4_ecu.switch.SwitchPort`
        Internal reference to the second switch port object.
        Managed privately.
    """

    type: typing.Literal["switch_to_switch_same_ecu"] = pydantic.Field(
        "switch_to_switch_same_ecu"
    )

    _switch2_port: "SwitchPort" = pydantic.PrivateAttr(default=None)
    switch2_port_name: str = pydantic.Field(alias="switch2_port")

    @property
    def switch2_port(self) -> "SwitchPort":
        return self._switch2_port

    def validate(self, ecu: "Ecu"):
        self._switch2_port = {c.name: c for c in ecu.get_all_switch_ports()}[
            self.switch2_port_name
        ]
        super().validate(ecu)
        mii_switch_port = self.ecu_switch_port.mii_config
        mii_switch2_port = self.switch2_port.mii_config

        # Case: Correct - both must have MII Config and be compatible

        if mii_switch_port and mii_switch2_port:
            if mii_switch_port.mode == mii_switch2_port.mode:
                raise ValueError(
                    f"Incompatible MII Mode: {self.ecu_switch_port.name} "
                    f"({mii_switch_port.mode}) ↔ {self.switch2_port.name} "
                    f"({mii_switch2_port.mode})"
                )
            if mii_switch_port.speed != mii_switch2_port.speed:
                raise ValueError(
                    f"Incompatible MII Speed: {self.ecu_switch_port.name} "
                    f"({mii_switch_port.speed}) ↔ {self.switch2_port.name} "
                    f"({mii_switch2_port.speed})"
                )
            if mii_switch_port.type != mii_switch2_port.type:
                raise ValueError(
                    f"Incompatible MII Type: {self.ecu_switch_port.name} "
                    f"({mii_switch_port.type}) ↔ {self.switch2_port.name} "
                    f"({mii_switch2_port.type})"
                )

            self.logger.info(
                f"MII Config for connection {self.id} of ECU '{ecu.name}' "
                f"are correct and compatible."
            )

        # Case: Not correct MII config
        if not mii_switch_port or not mii_switch2_port:
            raise ValueError(
                f"Invalid MII config in connection {self.id}: "
                f"{self.ecu_switch_port.name} ↔ {self.switch2_port.name} "
                f"(MII configuration missing)."
            )

        # verify ptp config between two switch ports
        ptp_config_switch_port_1 = self.ecu_switch_port.ptp_config
        ptp_config_switch_port_2 = self.switch2_port.ptp_config

        if (ptp_config_switch_port_1 and ptp_config_switch_port_2 is None) or (
            ptp_config_switch_port_2 and ptp_config_switch_port_1 is None
        ):
            raise ValueError(
                f"Incompatible PTP config. PTP config not present in "
                f"{self.ecu_switch_port.name} or "
                f"{self.switch2_port.name} of {ecu.name}"
            )

        if ptp_config_switch_port_1 and ptp_config_switch_port_2:
            ports_1 = ptp_config_switch_port_1.ptp_ports
            ports_2 = ptp_config_switch_port_2.ptp_ports

            for port_1 in ports_1:
                domain = port_1.domain_id
                port_2 = next(
                    (p for p in ports_2 if p.domain_id == domain), None
                )
                if port_2 is None:
                    raise ValueError(
                        f"Incompatible PTP Config: Domain {domain} not "
                        f"present in {self.switch2_port.name} of {ecu.name}"
                    )
                if port_1.sync_config.type == port_2.sync_config.type:
                    raise ValueError(
                        f"Incompatible PTP Config: Domain ID {domain} in "
                        f"{self.ecu_switch_port.name} and "
                        f"{self.switch2_port.name} of {ecu.name}"
                    )

            for port_2 in ports_2:
                domain = port_2.domain_id
                port_1 = next(
                    (p for p in ports_1 if p.domain_id == domain), None
                )
                if port_1 is None:
                    raise ValueError(
                        f"Incompatible PTP domain: {domain} not present in "
                        f"{self.ecu_switch_port.name}"
                    )
                if port_2.sync_config.type == port_1.sync_config.type:
                    raise ValueError(
                        f"Incompatible PTP Config: Domain ID {domain} in "
                        f"{self.ecu_switch_port.name} and "
                        f"{self.switch2_port.name} of {ecu.name}"
                    )

            # check cmlds_linkport_enabled match between the two ports
            if (
                ptp_config_switch_port_1.cmlds_linkport_enabled
                != ptp_config_switch_port_2.cmlds_linkport_enabled
            ):
                self.logger.warning(
                    f"CMLDS mismatch: {self.ecu_switch_port.name} "
                    f"has cmlds_linkport_enabled="
                    f"{ptp_config_switch_port_1.cmlds_linkport_enabled}, "
                    f"but {self.switch2_port.name} has "
                    f"{ptp_config_switch_port_2.cmlds_linkport_enabled}"
                )

        self.logger.info(f"PTP config of {ecu.name} valid.")

        # Check if macsec_config is compatible

        macsec_switch = self.ecu_switch_port.macsec_config
        macsec_switch2 = self.switch2_port.macsec_config

        if (macsec_switch and not macsec_switch2) or (
            macsec_switch2 and not macsec_switch
        ):
            raise ValueError(
                f"Incomplete MACsec Config. Both switch port "
                f"{self.ecu_switch_port.name} and port "
                f"{self.switch2_port.name} should have macsec config"
            )
        if macsec_switch and macsec_switch2:
            if not macsec_switch.mka_enabled and macsec_switch2.mka_enabled:
                raise ValueError(
                    f"MACsec should be enabled in both - port "
                    f"{self.ecu_switch_port.name} and port "
                    f"{self.switch2_port.name}"
                )
            if macsec_switch.mka_enabled and not macsec_switch2.mka_enabled:
                raise ValueError(
                    f"MacSec should be enabled in both - "
                    f"port {self.ecu_switch_port.name} and "
                    f"port {self.switch2_port.name}"
                )
            if macsec_switch.macsec_mode != macsec_switch2.macsec_mode:
                raise ValueError(
                    f"Both port {self.ecu_switch_port.name} and "
                    f"port {self.switch2_port.name} should have "
                    f"similar macsec_mode"
                )

        self.logger.info(f"MACSec config of {ecu.name} valid.")


class ControllerInterfaceToControllerInterface(InternalConnection):
    """
    Represents a direct connection between two controller interfaces in an ECU.

    Parameters
    ----------
    type : Literal["controller_interface_to_controller_interface"]
        Type of the connection. Fixed to \
        ``"controller_interface_to_controller_interface"``.

    ecu_iface1_name : str
        Name of the first controller 
        interface (alias: ``controller_interface1``).

    ecu_iface2_name : str
        Name of the second controller 
        interface (alias: ``controller_interface2``).

    Private Attributes
    ------------------
    _ecu_iface1 : :class:`~flync.model.flync_4_ecu.controller.ControllerInterface`
        Internal reference to the first controller interface. 
        Managed privately.

    _ecu_iface2 : :class:`~flync.model.flync_4_ecu.controller.ControllerInterface`
        Internal reference to the second controller interface. 
        Managed privately.
    """

    type: typing.Literal["controller_interface_to_controller_interface"] = (
        pydantic.Field("controller_interface_to_controller_interface")
    )
    ecu_iface1_name: str = pydantic.Field(alias="controller_interface1")
    _ecu_iface1: "ControllerInterface" = pydantic.PrivateAttr(default=None)

    ecu_iface2_name: str = pydantic.Field(alias="controller_interface2")
    _ecu_iface2: "ControllerInterface" = pydantic.PrivateAttr(default=None)

    @property
    def ecu_iface1(self) -> "ControllerInterface":
        return self._ecu_iface1

    @ecu_iface1.setter
    def ecu_iface1(self, val: "ControllerInterface"):
        """
        this allows me to do <connection>.ecu_iface1 = <some-other-port>
        """
        # we would have to make sure that "val" is a child of "our" Ecu
        # --> run validation on assignment
        self.ecu_iface1_name = val.name
        self._ecu_iface1 = val
        self.validate(self._ecu)

    @property
    def ecu_iface2(self) -> "ControllerInterface":
        return self._ecu_iface2

    @ecu_iface2.setter
    def ecu_iface2(self, val: "ControllerInterface"):
        """
        this allows me to do <connection>.ecu_iface2 = <some-other-port>
        """
        # we would have to make sure that "val" is a child of "our" Ecu
        # --> run validation on assignment
        self.ecu_iface2_name = val.name
        self._ecu_iface2 = val
        self.validate(self._ecu)

    def validate(self, ecu: "Ecu"):
        self._ecu_iface1 = {p.name: p for p in ecu.get_all_interfaces()}[
            self.ecu_iface1_name
        ]
        self._ecu_iface2 = {p.name: p for p in ecu.get_all_interfaces()}[
            self.ecu_iface2_name
        ]
        super().validate(ecu)

        mii_iface1 = self.ecu_iface1.mii_config
        mii_iface2 = self.ecu_iface2.mii_config

        # Case: Correct - both must have MII Config and be compatible
        if mii_iface1 and mii_iface2:
            if mii_iface1.mode == mii_iface2.mode:
                raise ValueError(
                    f"Incompatible MII Mode: {self.ecu_iface1.name} "
                    f"({mii_iface1.mode}) ↔ {self.ecu_iface2.name} "
                    f"({mii_iface2.mode})"
                )
            if mii_iface1.speed != mii_iface2.speed:
                raise ValueError(
                    f"Incompatible MII Speed: {self.ecu_iface1.name} "
                    f"({mii_iface1.speed}) ↔ {self.ecu_iface2.name} "
                    f"({mii_iface2.speed})"
                )
            if mii_iface1.type != mii_iface2.type:
                raise ValueError(
                    f"Incompatible MII Type: {self.ecu_iface1.name} "
                    f"({mii_iface1.type}) ↔ {self.ecu_iface2.name} "
                    f"({mii_iface2.type})"
                )

            self.logger.info(
                f"MII Config for connection {self.id} of ECU '{ecu.name}' "
                f"are correct and compatible."
            )

        # Case: Not correct MII config
        if not mii_iface1 or not mii_iface2:
            raise ValueError(
                f"Invalid MII config in connection {self.id}: "
                f"{self.ecu_iface1.name} ↔ {self.ecu_iface2.name} "
                f"(MII configuration missing)."
            )

        # verify ptp config
        ptp_config_interface1 = self.ecu_switch_port.ptp_config
        ptp_config_interface2 = self.switch2_port.ptp_config

        if (ptp_config_interface1 and ptp_config_interface2 is None) or (
            ptp_config_interface2 and ptp_config_interface1 is None
        ):
            raise ValueError(
                f"Incompatible PTP config. PTP config not present in "
                f"{self.ecu_iface1.name} or {self.ecu_iface2.name} of "
                f"{ecu.name}"
            )

        if ptp_config_interface1 and ptp_config_interface2:

            ptp_ports_interface1 = ptp_config_interface1.ptp_ports
            ptp_ports_interface2 = ptp_config_interface2.ptp_ports

            for ptp_port_iface1 in ptp_ports_interface1:
                domain = ptp_port_iface1.domain_id
                ptp_port_iface2 = next(
                    (p for p in ptp_ports_interface2 if p.domain_id == domain),
                    None,
                )
                if ptp_port_iface2 is None:
                    raise ValueError(
                        f"Incompatible PTP Config: Domain {domain} "
                        f"not present in {self.ecu_iface2.name} of {ecu.name}"
                    )
                if (
                    ptp_port_iface1.sync_config.type
                    == ptp_port_iface2.sync_config.type
                ):
                    raise ValueError(
                        f"Incompatible PTP Config: Domain ID {domain} "
                        f"in {self.ecu_iface1.name} and "
                        f"{self.ecu_iface2.name} of {ecu.name}"
                    )

            for ptp_port_iface2 in ptp_ports_interface2:
                domain = ptp_port_iface2.domain_id
                ptp_port_iface1 = next(
                    (p for p in ptp_ports_interface1 if p.domain_id == domain),
                    None,
                )

                if ptp_port_iface1 is None:
                    raise ValueError(
                        f"Incompatible PTP Config: Domain {domain} "
                        f"not present in {self.ecu_iface1.name} of {ecu.name}"
                    )

                if (
                    ptp_port_iface2.sync_config.type
                    == ptp_port_iface1.sync_config.type
                ):
                    raise ValueError(
                        f"Incompatible PTP Config: Domain ID {domain} in "
                        f"{self.ecu_iface1.name} and {self.ecu_iface2.name} "
                        f"of {ecu.name}"
                    )

            if (
                ptp_config_interface1.cmlds_linkport_enabled
                != ptp_config_interface2.cmlds_linkport_enabled
            ):
                raise ValueError(
                    f"CMLDS mismatch: {self.ecu_iface1.name} has "
                    f"cmlds_linkport_enabled="
                    f"{ptp_config_interface1.cmlds_linkport_enabled}, but "
                    f"{self.ecu_iface2.name} has "
                    f"{ptp_config_interface2.cmlds_linkport_enabled}"
                )

        self.logger.info(f"PTP config of {ecu} valid.")

        # Check if macsec_config is compatible

        macsec_i1 = self.ecu_iface1.macsec_config
        macsec_i2 = self.ecu_iface2.macsec_config

        if (macsec_i1 and not macsec_i2) or (macsec_i2 and not macsec_i1):
            raise ValueError(
                f"Incomplete MACsec Config. Both switch port "
                f"{self.ecu_iface1.name} and port {self.ecu_iface2.name} "
                f"should have macsec config"
            )
        if macsec_i1 and macsec_i2:
            if not macsec_i1.mka_enabled and macsec_i2.mka_enabled:
                raise ValueError(
                    f"MACsec should be enabled in both - "
                    f"port {self.ecu_iface1.name} and "
                    f"port {self.ecu_iface2.name}"
                )
            if macsec_i1.mka_enabled and not macsec_i2.mka_enabled:
                raise ValueError(
                    f"MACsec should be enabled in both - "
                    f"port {self.ecu_iface1.name} and "
                    f"port {self.ecu_iface2.name}"
                )
            if macsec_i1.macsec_mode != macsec_i2.macsec_mode:
                raise ValueError(
                    f"Both port {self.ecu_iface1.name} and port "
                    f"{self.ecu_iface2.name} should have similar macsec_mode"
                )

        self.logger.info(f"MACSec config of {ecu.name} valid.")

        # Check if HTB rate in the controller interface is less than
        # link speed of the interface

        speed1 = self.mii_iface1.speed
        speed2 = self.mii_iface2.speed

        if self.ecu_iface1.htb:
            sum_child_rates = 0
            for child in self.ecu_iface1.htb.child_classes:
                sum_child_rates = sum_child_rates + child.rate
            if sum_child_rates > speed1:
                raise ValueError(
                    f"Incompatible HTB config for {self.ecu_iface1.name} of "
                    f"ecu {self.ecu.name}. Sum of all child classes rates "
                    f"should be less than link speed."
                )

        if self.ecu_iface2.htb:
            sum_child_rates = 0
            for child in self.ecu_iface2.htb.child_classes:
                sum_child_rates = sum_child_rates + child.rate
            if sum_child_rates > speed1:
                raise ValueError(
                    f"Incompatible HTB config for {self.ecu_iface2.name} of "
                    f"ecu {ecu.name}. Sum of all child classes rates should "
                    f"be less than link speed."
                )


class InternalConnectionUnion(pydantic.RootModel):
    """
    Union type representing a connection between two internal
    ECU components.

    This model wraps a union of different internal connection
    types and uses the ``type`` field as a discriminator to
    determine which specific connection type is present.

    Possible types
    --------------
    :class:`~flync.model.flync_4_ecu.internal_topology.EcuPortToSwitchPort`
        Connection from an ECU port to a switch port.

    :class:`~flync.model.flync_4_ecu.internal_topology.EcuPortToControllerInterface`
        Connection from an ECU port to a controller interface.

    :class:`~flync.model.flync_4_ecu.internal_topology.SwitchPortToControllerInterface`
        Connection from a switch port to a controller interface.

    :class:`~flync.model.flync_4_ecu.internal_topology.SwitchPortToSwitchPort`
        Connection between two switch ports on the same ECU.

    :class:`~flync.model.flync_4_ecu.internal_topology.ControllerInterfaceToControllerInterface`
        Connection between two controller interfaces.
    """

    root: Union[
        EcuPortToSwitchPort,
        EcuPortToControllerInterface,
        SwitchPortToControllerInterface,
        SwitchPortToSwitchPort,
        ControllerInterfaceToControllerInterface,
    ] = pydantic.Field(discriminator="type")


@register_flync_model(pattern="*ecus/*/internal_topology/*", mandatory=True)
class InternalTopology(FlyncBaseModel):
    """
    Parameters
    ----------
    connections : list of :class:`InternalConnectionUnion`
        List of internal connections between ECU components.
        Defaults to an empty list.
    """

    connections: List[InternalConnectionUnion] = pydantic.Field([])

    def get_all_connections(self):
        return self.connections

    @classmethod
    def load_from_folder(cls, int_topology_file_path):
        logger = logging.getLogger(cls.__name__).getChild("load_from_folder")
        if len(int_topology_file_path) > 1:
            raise ValueError(
                "Multiple internal topology files found."
            )  # FIXME this should be a validation rule
        int_topology = utils.read_yaml(int_topology_file_path[0])
        int_topology = cls.model_validate(int_topology)
        logger.info(
            f"Parsed Internal Topology file: {int_topology_file_path[0]}"
        )
        return int_topology
