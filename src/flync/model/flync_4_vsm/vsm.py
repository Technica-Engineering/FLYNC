import logging
import typing
from typing import Literal, Optional, Any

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
    def get_all_addresses_with_context(ecu):
        """
        Return a List of all a set of:
        * ecu
        * controller
        * interface
        * virtual_interface
        * address
        """

        ret = []

        for ctrl in ecu.controllers:
            for interface in ctrl.interfaces:
                for v_int in interface.virtual_interfaces:
                    for address in v_int.addresses:
                        ret.append((ecu, ctrl, interface, v_int, address))

        return ret

    @staticmethod
    def get_all_sockets_deployments_with_context(ecu):
        """
        Return a List of all deployments with their context of an ECU,
        represented by a dict.
        The following keys should be set:
        * ecu
        * controller
        * interface
        * virtual_interface
        * address
        * socket
        * deployment
        """

        ret = []

        tmp = VsmConfig.get_all_addresses_with_context(ecu)
        for ecu, ctrl, interface, v_int, address in tmp:
            for socket in address.sockets:
                for deploy in socket.deployments:
                    tmp = dict()
                    tmp["ecu"] = ecu
                    tmp["controller"] = ctrl
                    tmp["interface"] = interface
                    tmp["virtual_interface"] = v_int
                    tmp["address"] = address
                    tmp["socket"] = socket
                    tmp["deployment"] = deploy
                    ret.append(tmp)

        return ret

    @staticmethod
    def validate(ecus, all_states):
        deployments = []

        for ecu in ecus:
            tmp = VsmConfig.get_all_sockets_deployments_with_context(ecu)
            deployments += tmp

        deployments_vsm_master = []
        deployments_vsm_consumer = []
        deployments_power_distributor = []
        for deploy in deployments:
            if deploy["deployment"].deployment_type == "vsm_master":
                deployments_vsm_master.append(deploy)
            elif deploy["deployment"].deployment_type == "vsm_consumer":
                deployments_vsm_consumer.append(deploy)
            elif deploy["deployment"].deployment_type == "power_distributor":
                deployments_power_distributor.append(deploy)

        # Check if there is only one VSM Master in the entire system.
        if len(deployments_vsm_master) > 1:
            raise ValueError(
                "We cannot have more than one vsm master in the system"
            )

        VsmConfig.check_power_dist_id_b_c(deployments_vsm_consumer)

        VsmConfig.check_only_one_consumer_per_iface(deployments_vsm_consumer)

        VsmConfig.check_ctrl_efuse_id_vs_control_bit(ecus)

        VsmConfig.check_distr_ids_flat_100_base(deployments_vsm_consumer)

        power_distributor_ids = VsmConfig.check_power_distr_name_unique(
            deployments_power_distributor
        )

        VsmConfig.check_power_distr_already_exists(
            deployments_vsm_consumer, power_distributor_ids
        )

        VsmConfig.check_efuse_id_valid_range(
            deployments_power_distributor, deployments_vsm_consumer
        )

        VsmConfig.check_single_power_distr_per_ecu(ecus)

        VsmConfig.check_global_and_functional_states(
            all_states, deployments_vsm_consumer
        )

    @staticmethod
    def check_global_and_functional_states(
        all_states, deployments_vsm_consumer: list[Any]
    ):
        # Check if the global and functional states are defined in the global
        for d in deployments_vsm_consumer:
            deployment = d["deployment"]

            for state in deployment.global_state_participant:
                if state not in all_states.global_states:
                    raise ValueError(
                        f"The global state {state} in VSM consumer config "
                        "needs to be in the states defined. "
                        f"Interface {d['interface'].name} of "
                        f"controller {d['controller'].name} of "
                        f"ECU {d['ecu'].name}"
                    )

            for state in deployment.functional_state_participant:
                if state not in all_states.functional_states:
                    raise ValueError(
                        f"The functional state {state} in VSM consumer config "
                        "needs to be in the states defined. "
                        f"Interface {d['interface'].name} of "
                        f"controller {d['controller'].name} of "
                        f"ECU {d['ecu'].name}"
                    )

    @staticmethod
    def check_single_power_distr_per_ecu(ecus):
        # Check if there is only one power distributer component per ECU or
        # Zonal
        for ecu in ecus:
            power_distributors = 0
            for d in VsmConfig.get_all_sockets_deployments_with_context(ecu):
                deployment = d["deployment"]

                if deployment.deployment_type == "power_distributor":
                    power_distributors = power_distributors + 1
            if power_distributors > 1:
                raise ValueError(
                    "There are more than one power distributer component "
                    f"in {ecu.name}"
                )

    @staticmethod
    def get_pd_ids_from_deployments(
        deployments_power_distributor: list[Any],
    ) -> list[Any]:
        pd_ids = [{}]
        for d in deployments_power_distributor:
            pd_ids.append(d["deployment"])
        return pd_ids

    @staticmethod
    def check_efuse_id_valid_range(
        deployments_power_distributor: list[Any],
        deployments_vsm_consumer: list[Any],
    ):
        # Check if eFuse IDs are inside Power Distribution Range
        pd_ids = VsmConfig.get_pd_ids_from_deployments(
            deployments_power_distributor
        )

        for d in deployments_vsm_consumer:
            deployment = d["deployment"]
            if deployment.efuse_id is not None:
                efuse_id = deployment.efuse_id
                power_distributor_id = deployment.power_distributor_id
                range_efuse_id = None
                for pd_id in pd_ids:
                    if pd_id and power_distributor_id == pd_id.id:
                        range_efuse_id = pd_id.max_efuses_connected
                if (
                    efuse_id is not None
                    and power_distributor_id is not None
                    and range_efuse_id is not None
                    and abs(efuse_id - power_distributor_id) > range_efuse_id
                ):
                    raise ValueError(
                        "eFuse Id is outside the Power distributor range "
                        f"for ECU {d['ecu'].name} and "
                        f"controller {d['controller'].name}"
                    )

    @staticmethod
    def check_power_distr_already_exists(
        deployments_vsm_consumer: list[Any], power_distributor_ids: list[Any]
    ):
        # Check if the power distributor actually exists in the system
        for d in deployments_vsm_consumer:
            deployment = d["deployment"]

            if deployment.power_distributor_id not in power_distributor_ids:
                raise ValueError(
                    f"Power distributor {deployment.power_distributor_id} "
                    f"of controller {d['controller'].name} of "
                    f"ECU {d['ecu'].name} should exist. "
                    f"Interface {d['interface'].name}."
                )

    @staticmethod
    def check_power_distr_name_unique(
        deployments_power_distributor: list[Any],
    ) -> list[Any]:
        # Check if power distributor names are unique
        power_distributor_names = []
        power_distributor_ids = []

        for d in deployments_power_distributor:
            deployment = d["deployment"]

            power_distributor_name = deployment.name
            power_distributor_id = deployment.id
            if power_distributor_name in power_distributor_names:
                raise ValueError(
                    "Power distributor names have to be unique! "
                    f"Controller {d['controller'].name} of ECU {d['ecu'].name}"
                )
            power_distributor_names.append(power_distributor_name)
            power_distributor_ids.append(power_distributor_id)
        return power_distributor_ids

    @staticmethod
    def check_distr_ids_flat_100_base(deployments_vsm_consumer: list[Any]):
        # Check if power distributor IDs are flat 100 based numbers
        for d in deployments_vsm_consumer:
            deployment = d["deployment"]

            if (
                deployment.power_distributor_id is not None
                and deployment.power_distributor_id % 100 != 0
            ):
                raise ValueError(
                    "The power distributor ID is not a flat 100 based "
                    f"number in {d['controller'].name} of "
                    f"ECU {d['ecu'].name}"
                )

    @staticmethod
    def check_ctrl_efuse_id_vs_control_bit(ecus):
        # Check if the controllers within an ECU have same efuse id then they
        # have the same control bit
        all_ecu_ids = dict()
        for ecu in ecus:
            efuseids = dict()

            VsmConfig.get_all_sockets_deployments_with_context(ecu)

            VsmConfig.check_ctrl_efuse_id_for_conflict(ecu, efuseids)

            VsmConfig.check_efuse_ids_and_control_bits_access_ecus(
                all_ecu_ids, ecu, efuseids
            )

            all_ecu_ids.update({ecu.name: efuseids})

    @staticmethod
    def check_efuse_ids_and_control_bits_access_ecus(
        all_ecu_ids, ecu, efuseids
    ):
        for key in efuseids:
            value = efuseids[key]
            for key2, value2 in all_ecu_ids.items():

                # Check if EFuse IDs are unique across ECUs
                if key in value2:
                    raise ValueError(
                        "EFuse ID needs to be unique across different "
                        f"ECUs. EFuse ID {key} in {ecu.name} is repeated"
                    )

                # Check if control bit is unique across ECUs
                for key3, value3 in value2.items():
                    if value == value3:
                        raise ValueError(
                            "Control bit needs to be unique across "
                            f"different ECUs. Control bit {value} in "
                            f"{ecu.name} is repeated"
                        )

    @staticmethod
    def check_ctrl_efuse_id_for_conflict(ecu, efuseids: dict[Any, Any]):
        for d in VsmConfig.get_all_sockets_deployments_with_context(ecu):
            deployment = d["deployment"]

            if (
                deployment.deployment_type == "vsm_consumer"
                and deployment.efuse_id is not None
            ):
                efuse_id = deployment.efuse_id
                control_bit = deployment.control_bit_position

                if efuse_id in efuseids and efuseids[efuse_id] != control_bit:
                    raise ValueError(
                        "If two consumers have the same eFuse ID, "
                        "they should have the same control bit. "
                        f"ECU {ecu.name}"
                    )

                if efuse_id not in efuseids:
                    efuseids.update({efuse_id: control_bit})

    @staticmethod
    def check_only_one_consumer_per_iface(deployments_vsm_consumer: list[Any]):
        # Check if there are more than one VSM consumers per interface.
        tmp_interface = []

        for d in deployments_vsm_consumer:
            this_interface = d["interface"]
            if this_interface in tmp_interface:
                raise ValueError(
                    "We cannot have more than one VSM consumer in a "
                    "controller interface."
                    f"Interface {this_interface.name} "
                    f"Controller {d['controller'].name} "
                    f"of ECU {d['ecu'].name} ."
                )
            else:
                tmp_interface.append(this_interface)

    @staticmethod
    def check_power_dist_id_b_c(deployments_vsm_consumer: list[Any]):
        # Check if the Power distributer is a class_id B or C ECU
        for d in deployments_vsm_consumer:
            deployment = d["deployment"]

            if deployment.power_distributor_id is not None:
                if deployment.class_id not in ("B", "C"):
                    raise ValueError(
                        "We cannot have a power distributer for an ECU that "
                        "is not class_id B or C. "
                        f"Controller {d['controller'].name} of "
                        f"ECU {d['ecu'].name} "
                        "has class_id that is not B or C."
                    )
