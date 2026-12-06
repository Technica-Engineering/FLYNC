.. _flexray_model:

FlexRay
#######

A FlexRay network is described by a **cluster** and the **frames** scheduled on it.
A frame is located by the slot it occupies in the communication cycle and by the cycles
in which that slot repeats. ECUs attach to the cluster through a
:class:`~flync.model.flync_4_ecu.flexray_interface.FlexRayInterface`.

The minimal description is:

* the cluster timing (``cycle``, ``macrotick_duration``),
* the segment sizes (``static_slot_count``, ``static_payload_length``, ``minislot_count``,
  ``minislot_duration``),
* one ``timings`` entry per frame (``slot_id``, ``base_cycle``, ``cycle_repetition``, ``channel``),
* the node attachment (``bus_ref``, ``channels``, optional key slot and wake-up channel).

.. admonition:: Expand for a YAML example - 📄 ``communication/channels/flexray/PowertrainFlexRay.flync.yaml``
   :collapsible: closed

   .. literalinclude:: ../../../../examples/flync_example/communication/channels/flexray/PowertrainFlexRay.flync.yaml
      :language: yaml

FlexRay cluster
===============

.. autoclass:: flync.model.flync_4_flexray.FlexRayCluster()

.. autoclass:: flync.model.flync_4_flexray.FlexRayChannelName()

.. autoclass:: flync.model.flync_4_flexray.FlexRayKeySlotUsage()

FlexRay frame and schedule
==========================

A frame carries a list of :class:`~flync.model.flync_4_flexray.FlexRayFrameTiming` entries.
Several entries describe cycle multiplexing (different ``base_cycle`` / ``cycle_repetition``)
or in-cycle repetition (different ``slot_id``). The payload is packed from the same
:class:`~flync.model.flync_4_signal.PDUInstance` objects as every other FLYNC frame.

.. autoclass:: flync.model.flync_4_flexray.FlexRayFrame()

.. autoclass:: flync.model.flync_4_flexray.FlexRayFrameTiming()

.. autoclass:: flync.model.flync_4_flexray.FlexRayFrameChannel()

FlexRay interface
=================

.. admonition:: Expand for a YAML example - 📄 ``ecus/engine_ecu/controllers/engine_ecu_controller1/flexray_interfaces/powertrain_flexray_interface.flync.yaml``
   :collapsible: closed

   .. literalinclude:: ../../../../examples/flync_example/ecus/engine_ecu/controllers/engine_ecu_controller1/flexray_interfaces/powertrain_flexray_interface.flync.yaml
      :language: yaml

.. autoclass:: flync.model.flync_4_ecu.flexray_interface.FlexRayInterface()

.. autoclass:: flync.model.flync_4_ecu.flexray_interface.FlexRayFrameRef()
