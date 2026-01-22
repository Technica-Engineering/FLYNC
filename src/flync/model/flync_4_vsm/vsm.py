import logging
import typing
from typing import Literal, Optional

import pydantic
from pydantic import ValidationError

import flync.core.utils.base_utils as utils
from flync.core.utils.constants import Colors as color
from flync.core.base_models.base_model import (
    FlyncBaseModel,
    register_flync_model,
)


class PowerDistributor(FlyncBaseModel):
    """
    Represents the attributes of a power distributor if present in the
    VSM consumer configuration.

    Parameters
    ----------
    deployment_type : Literal["power_distributor"]
        Fixed type identifier for schema recognition.

    name : str
        Name of the power distributor.

    id : int
        Unique ID of the power distributor.

    max_efuses_connected : int
        Maximum number of controllers powered by the power distributor.
    """

    deployment_type: typing.Literal["power_distributor"] = "power_distributor"
    name: str = pydantic.Field()
    id: int = pydantic.Field()
    max_efuses_connected: int = pydantic.Field()


@register_flync_model(pattern="*vsm_states.y*ml")
class States(FlyncBaseModel):
    """
    Represents the global and functional states supported in the system.

    Parameters
    ----------
    global_states : list
        List of global states available in the system.

    functional_states : list
        List of functional states available in the system.
    """

    global_states: list[str]
    functional_states: list[str]

    @classmethod
    def load_from_folder(cls, path_states):
        logger = logging.getLogger(cls.__name__).getChild("load_from_folder")
        logger.info(f"Found VSM States: {path_states} ")
        vsm_states = None
        vsm_states = utils.read_yaml(path_states)

        try:
            vsm_states = cls.model_validate(vsm_states)
        except (ValueError, ValidationError) as e:
            # FIXME this should be done in the model validation
            logger.warning(
                f"{color.ORANGE.value}"
                f"Validation error in VSM States, not added to the config {e}."
                f"{color.RESET.value}"
            )
        logger.info("Successfully loaded VSM States")
        return vsm_states


class VsmMaster(FlyncBaseModel):
    """
    Represents a VSM (Vehicle State Manager) Master deployed on a
    specific socket.

    Parameters
    ----------
    deployment_type : Literal["vsm_master"]
        Literal identifier specifying that this instance is a
        VSM Master.
    """

    deployment_type: typing.Literal["vsm_master"] = "vsm_master"


class VsmConfig(FlyncBaseModel):
    """
    Represents a VSM (Vehicle State Manager) consumer configuration
    on a controller interface.

    A consumer can be an ECU **with** a power distributor (and
    possibly other services), or an ECU **without** a power distributor
    but with an efuse.

    Parameters
    ----------
    deployment_type : Literal["vsm_consumer"]
        Literal identifier specifying that this instance is a VSM
        consumer.

    efuse_id : int
        Unique identifier of the efuse that powers the controller.

    control_bit_position : int
        Bit position in the ECU control message used to turn the
        controller on/off.

    global_state_participant : list of str
        List of global states attached to the controller.

    functional_state_participant : list of str
        List of functional states attached to the controller.

    functional_state_requester : bool
        If True, the ECU may request functional states from other ECUs.

    class_id : Literal["A", "B", "C"]
        Classification of the ECU (class A, B, or C).

    shutdown_time : int, optional
        Time (in seconds) the ECU needs to shut down after the last
        control message is received.

    consumption_group : int, optional
        Identifier of the consumption group to which the controller
        belongs.

    power_distributor_id : int, optional
        Identifier of the power distributor that supplies this
        controller.
    """

    deployment_type: typing.Literal["vsm_consumer"] = "vsm_consumer"
    efuse_id: int = pydantic.Field()
    control_bit_position: int = pydantic.Field()
    global_state_participant: list[str] = pydantic.Field(default=[])
    functional_state_participant: list[str] = pydantic.Field(default=[])
    functional_state_requester: bool = pydantic.Field()
    class_id: Literal["A", "B", "C"] = pydantic.Field()
    shutdown_time: Optional[int] = pydantic.Field(default=None, ge=0)
    consumption_group: Optional[int] = pydantic.Field(default=None, ge=0)
    power_distributor_id: Optional[int] = pydantic.Field(default=None)

    @staticmethod
    def validate(ecus, all_states):
        # Check if there is only one VSM Master in the entire system.
        vsm_masters = 0
        for ecu in ecus:
            for controller in ecu.controllers:
                for interface in controller.interfaces:
                    for vint in interface.virtual_interfaces:
                        for address in vint.addresses:
                            for socket in address.sockets:
                                for deployment in socket.deployments:
                                    if (
                                        deployment.deployment_type
                                        == "vsm_master"
                                    ):
                                        vsm_masters = vsm_masters + 1
        if vsm_masters > 1:
            raise ValueError(
                "We cannot have more than one vsm masters in the system"
            )

        # Check if the Power distributer is a class_id B or C ECU
        for ecu in ecus:
            for controller in ecu.controllers:
                for interface in controller.interfaces:
                    for v_int in interface.virtual_interfaces:
                        for address in v_int.addresses:
                            for socket in address.sockets:
                                for deployment in socket.deployments:
                                    if (
                                        deployment.deployment_type
                                        == "vsm_consumer"
                                    ):
                                        if (
                                            deployment.power_distributor_id
                                            is not None
                                        ):
                                            result = (
                                                deployment.class_id == "B"
                                                or deployment.class_id == "C"
                                            )
                                            if not result:
                                                raise ValueError(
                                                    f"We cannot have Power distributer for an ECU that is not class_id B or C. Controller {controller.name} of ECU {ecu.name} has class_id that is not B or C."
                                                )

        # Check if there are more than one VSM consumers per interface.
        for ecu in ecus:
            for controller in ecu.controllers:
                for interface in controller.interfaces:
                    count = 0
                    for v_int in interface.virtual_interfaces:
                        for address in v_int.addresses:
                            for socket in address.sockets:
                                for deployment in socket.deployments:
                                    if (
                                        deployment.deployment_type
                                        == "vsm_consumer"
                                    ):
                                        count = count + 1
                    if count > 1:
                        raise ValueError(
                            f"We cannot have more than one VSM consumer in a controller interface. Interface {interface.name} Controller {controller.name} of ECU {ecu.name} ."
                        )

        # Check if the controllers within an ECU have same efuse id then they have the same control bit
        all_ecu_ids = dict()
        for ecu in ecus:
            efuseids = dict()
            for controller in ecu.controllers:
                for interface in controller.interfaces:
                    for v_int in interface.virtual_interfaces:
                        for address in v_int.addresses:
                            for socket in address.sockets:
                                for deployment in socket.deployments:

                                    if (
                                        deployment.deployment_type
                                        == "vsm_consumer"
                                        and deployment.efuse_id is not None
                                    ):
                                        efuse_id = deployment.efuse_id
                                        control_bit = (
                                            deployment.control_bit_position
                                        )
                                        if (
                                            efuse_id in efuseids
                                            and efuseids[efuse_id]
                                            != control_bit
                                        ):
                                            raise ValueError(
                                                f"If two consumers have the same eFuse ID, they should have the same control bit. ECU {ecu.name}"
                                            )
                                        if efuse_id not in efuseids:
                                            efuseids.update(
                                                {efuse_id: control_bit}
                                            )

            # Check if EFuse IDs are unique across ECUs
            for key in efuseids:
                for key2 in all_ecu_ids:
                    value2 = all_ecu_ids[key2]
                    if key in value2:
                        raise ValueError(
                            f"EFuse ID needs to be unique across different ECUs. EFuse ID {key} in {ecu.name} is repeated"
                        )

            # Check if control bit is unique across ECUs
            for key in efuseids:
                value = efuseids[key]
                for key2 in all_ecu_ids:
                    value2 = all_ecu_ids[key2]
                    for key3 in value2:
                        value3 = value2[key3]
                        if value == value3:
                            raise ValueError(
                                f"Control bit needs to be unique across different ECUs. Control bit {value} in {ecu.name} is repeated"
                            )
            all_ecu_ids.update({ecu.name: efuseids})

        # Check if power distributor IDs are flat 100 based numbers
        for ecu in ecus:
            for controller in ecu.controllers:
                for interface in controller.interfaces:
                    for v_int in interface.virtual_interfaces:
                        for address in v_int.addresses:
                            for socket in address.sockets:
                                for deployment in socket.deployments:
                                    if (
                                        deployment.deployment_type
                                        == "vsm_consumer"
                                    ):
                                        if (
                                            deployment.power_distributor_id
                                            is not None
                                            and deployment.power_distributor_id
                                            % 100
                                            != 0
                                        ):

                                            raise ValueError(
                                                f"The power distributor ID is not a flat 100 based number in {controller.name} of {ecu.name}"
                                            )

        # Check if power distributor names are unique
        power_distributor_names = []
        power_distributor_ids = []
        for ecu in ecus:
            for controller in ecu.controllers:
                for interface in controller.interfaces:
                    for v_int in interface.virtual_interfaces:
                        for address in v_int.addresses:
                            for socket in address.sockets:
                                for deployment in socket.deployments:

                                    if (
                                        deployment.deployment_type
                                        == "power_distributor"
                                    ):
                                        power_distributor_name = (
                                            deployment.name
                                        )
                                        power_distributor_id = deployment.id
                                        if (
                                            power_distributor_name
                                            in power_distributor_names
                                        ):
                                            raise ValueError(
                                                f"Power distributor names have to be unique. Controller {controller.name} of ECU {ecu.name}"
                                            )
                                        power_distributor_names.append(
                                            power_distributor_name
                                        )
                                        power_distributor_ids.append(
                                            power_distributor_id
                                        )

        # Check if the power distributor actually exists in the system

        for ecu in ecus:
            for controller in ecu.controllers:
                for interface in controller.interfaces:
                    for v_int in interface.virtual_interfaces:
                        for address in v_int.addresses:
                            for socket in address.sockets:
                                for deployment in socket.deployments:
                                    if (
                                        deployment.deployment_type
                                        == "vsm_consumer"
                                    ):
                                        if (
                                            deployment.power_distributor_id
                                            not in power_distributor_ids
                                        ):
                                            raise ValueError(
                                                f"Power distributor {deployment.power_distributor_id} in controller {controller.name} of ECU {ecu.name} should exist. VSM consumer config of interface {interface.name} of controller {controller.name} in ECU {ecu.name}"
                                            )

        # Check if eFuse IDs are inside Power Distribution Range
        pd_ids = [{}]
        for ecu in ecus:
            for controller in ecu.controllers:
                for interface in controller.interfaces:
                    for v_int in interface.virtual_interfaces:
                        for address in v_int.addresses:
                            for socket in address.sockets:
                                for deployment in socket.deployments:

                                    if (
                                        deployment.deployment_type
                                        == "power_distributor"
                                    ):
                                        pd_ids.append(deployment)
        for ecu in ecus:
            for controller in ecu.controllers:
                for interface in controller.interfaces:
                    for v_int in interface.virtual_interfaces:
                        for address in v_int.addresses:
                            for socket in address.sockets:
                                for deployment in socket.deployments:
                                    if (
                                        deployment.deployment_type
                                        == "vsm_consumer"
                                        and deployment.efuse_id is not None
                                    ):
                                        efuse_id = deployment.efuse_id
                                        power_distributor_id = (
                                            deployment.power_distributor_id
                                        )
                                        range_efuse_id = None
                                        for pd_id in pd_ids:
                                            if pd_id:
                                                if (
                                                    power_distributor_id
                                                    == pd_id.id
                                                ):
                                                    range_efuse_id = (
                                                        pd_id.max_efuses_connected
                                                    )
                                        if (
                                            efuse_id is not None
                                            and power_distributor_id
                                            is not None
                                            and range_efuse_id is not None
                                        ):
                                            if (
                                                abs(
                                                    efuse_id
                                                    - power_distributor_id
                                                )
                                                > range_efuse_id
                                            ):
                                                raise ValueError(
                                                    f"eFuse Id is outside the Power distributor range for ECU {ecu.name} and controller {controller.name}"
                                                )

        # Check if there is only one power distributer component per ECU or Zonal
        for ecu in ecus:
            power_distributors = 0
            for controller in ecu.controllers:
                for interface in controller.interfaces:
                    for v_int in interface.virtual_interfaces:
                        for address in v_int.addresses:
                            for socket in address.sockets:
                                for deployment in socket.deployments:
                                    if (
                                        deployment.deployment_type
                                        == "power_distributor"
                                    ):
                                        power_distributors = (
                                            power_distributors + 1
                                        )
            if power_distributors > 1:
                raise ValueError(
                    f"There are more than one power distributer component in {ecu.name}"
                )

        # Check if the global and functional states are defined in the global
        for ecu in ecus:
            for controller in ecu.controllers:
                for interface in controller.interfaces:
                    for v_int in interface.virtual_interfaces:
                        for address in v_int.addresses:
                            for socket in address.sockets:
                                for deployment in socket.deployments:
                                    if (
                                        deployment.deployment_type
                                        == "vsm_consumer"
                                    ):

                                        for (
                                            state
                                        ) in (
                                            deployment.global_state_participant
                                        ):
                                            if (
                                                state
                                                not in all_states.global_states
                                            ):
                                                raise ValueError(
                                                    f"The global state {state} in VSM consumer config needs to be in the states defined. Interface {interface.name} of controller {controller.name} of ECU {ecu.name}"
                                                )
                                        for (
                                            state
                                        ) in (
                                            deployment.functional_state_participant
                                        ):
                                            if (
                                                state
                                                not in all_states.functional_states
                                            ):
                                                raise ValueError(
                                                    f"The functional state {state} in VSM consumer config needs to be in the states defined. Interface {interface.name} of controller {controller.name} of ECU {ecu.name}"
                                                )
