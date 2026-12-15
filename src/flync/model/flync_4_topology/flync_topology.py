"""
The system topology: how the ECUs of a system are wired together, one file per medium in the workspace's ``topology/`` folder.
"""

from typing import Annotated, List, Optional

from pydantic import BeforeValidator, Field

from flync.core.annotations.external import External, OutputStrategy
from flync.core.base_models import FLYNCBaseModel
from flync.core.validators.generic import none_to_empty_list
from flync.model.flync_4_power import PowerPlane
from flync.model.flync_4_topology.can_topology import CANTopology
from flync.model.flync_4_topology.ethernet_topology import EthernetTopology
from flync.model.flync_4_topology.flexray_topology import FlexRayTopology
from flync.model.flync_4_topology.lin_topology import LINTopology


class FLYNCTopology(FLYNCBaseModel):
    """
    The complete system topology: how the ECUs are wired together, stored in the ``topology/`` folder of a workspace.

    One file per medium: the Ethernet links and multidrop segments, the CAN wiring, the LIN wiring, and the FlexRay wiring.

    Parameters
    ----------
    ethernet_topology : :class:`~flync.model.flync_4_topology.ethernet_topology.EthernetTopology`, optional
        The system-wide ethernet topology between external ports of ECUs. Optional: a workspace with no ECU-to-ECU
        Ethernet wiring (or none yet authored) does not need one, but system-wide Ethernet features (e.g. multicast
        across multiple Ethernet ECUs) require it.

    can_topology : :class:`~flync.model.flync_4_topology.can_topology.CANTopology`, optional
        Which CAN ports sit on which CAN bus, one ``can_bus`` connection per bus. Stored in ``topology/can_topology.flync.yaml``.
        Optional, but a CAN port no connection puts on a bus is reported.

    lin_topology : :class:`~flync.model.flync_4_topology.lin_topology.LINTopology`, optional
        Which LIN ports sit on which LIN bus, one ``lin_bus`` connection per bus. Stored in ``topology/lin_topology.flync.yaml``.
        Optional, but a LIN port no connection puts on a bus is reported.

    power_planes : list of :class:`~flync.model.flync_4_power.power.PowerPlane`, optional
        Supply planes of the vehicle. Stored in ``topology/power_planes.flync.yaml``.

    flexray_topology : :class:`~flync.model.flync_4_topology.flexray_topology.FlexRayTopology`, optional
        Which FlexRay ports sit on which FlexRay cluster, one ``flexray_cluster`` connection per cluster. Stored in
        ``topology/flexray_topology.flync.yaml``. Optional, but a FlexRay port no connection puts on a cluster is reported.
    """

    ethernet_topology: Annotated[
        Optional[EthernetTopology],
        External(output_structure=OutputStrategy.SINGLE_FILE | OutputStrategy.OMMIT_ROOT),
    ] = None
    can_topology: Annotated[
        Optional[CANTopology],
        External(output_structure=OutputStrategy.SINGLE_FILE | OutputStrategy.OMMIT_ROOT),
    ] = Field(default=None)
    lin_topology: Annotated[
        Optional[LINTopology],
        External(output_structure=OutputStrategy.SINGLE_FILE | OutputStrategy.OMMIT_ROOT),
    ] = Field(default=None)
    power_planes: Annotated[
        Optional[List[PowerPlane]],
        External(output_structure=OutputStrategy.SINGLE_FILE),
        BeforeValidator(none_to_empty_list),
    ] = Field(default_factory=list)
    flexray_topology: Annotated[
        Optional[FlexRayTopology],
        External(output_structure=OutputStrategy.SINGLE_FILE | OutputStrategy.OMMIT_ROOT),
    ] = Field(default=None)
