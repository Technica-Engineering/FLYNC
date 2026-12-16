.. _bus:

***********
flync_4_bus
***********

The ``flync_4_bus`` module defines the physical communication buses
(CAN, LIN, and FlexRay clusters) that carry :ref:`Frames <frame_model>`
across the vehicle network.
Each bus configuration file lives in its own sub-folder under
``communication/channels/`` and contains the bus-level parameters, the
participating nodes, and the full list of frames transmitted on that
bus.

.. hint::

   Frames referenced inside a bus configuration are defined inline
   within the bus YAML file.  They reference PDUs by name
   (``pdu_ref``) — the PDU definitions themselves live in
   ``communication/channels/pdus/`` (see :ref:`pdu_model`).


.. _can_bus:

CAN Bus
#######

.. admonition:: Expand for Schematic
   :collapsible: closed

   .. mermaid:: ../../_static/mermaid/can.mmd

.. admonition:: Expand for a YAML example - 📄 ``communication/channels/can/<bus_name>.flync.yaml``
   :collapsible: closed

   .. note::
      Each CAN or CAN FD bus is stored in its own ``.flync.yaml``
      file under ``communication/channels/can/``.  The bus identity comes
      from the ``name`` field inside the file, not from the file name.
      This directory is **optional** — omit it when the system has no
      CAN buses.

   .. literalinclude:: ../../../../examples/flync_example/communication/channels/can/powertrain_can.flync.yaml
      :language: yaml

.. autoclass:: flync.model.flync_4_bus.CANBus()

The ``frames`` of a CAN bus may mix classical :class:`~flync.model.flync_4_signal.CANFrame`,
:class:`~flync.model.flync_4_signal.CANFDFrame` and :class:`~flync.model.flync_4_signal.J1939Frame`
entries. J1939 frames (CAN 2.0B extended identifiers) are identified by their PGN fields rather than a
``can_id``, so only the classical CAN/CAN-FD frames are considered for the duplicate ``can_id`` check.
J1939 frame names must be unique on the bus: a node addresses a J1939 frame by name
(``J1939FrameRef.frame_ref``), so a duplicate would shadow the frame declared earlier.


.. _lin_bus:

LIN Bus
#######

.. admonition:: Expand for Schematic
   :collapsible: closed

   .. mermaid:: ../../_static/mermaid/lin.mmd

.. admonition:: Expand for a YAML example - 📄 ``communication/channels/lin/<bus_name>.flync.yaml``
   :collapsible: closed

   .. note::
      Each LIN bus is stored in its own ``.flync.yaml`` file under
      ``communication/channels/lin/``.  A LIN bus must have **exactly one**
      master node and any number of slave nodes.  Schedule tables
      reference frames by name — all frame names used in
      ``schedule_tables`` must be defined in ``frames``.
      This directory is **optional** — omit it when the system has no
      LIN buses.

   .. literalinclude:: ../../../../examples/flync_example/communication/channels/lin/body_lin.flync.yaml
      :language: yaml

.. autoclass:: flync.model.flync_4_bus.LINBus()

Schedule Tables
===============

.. autoclass:: flync.model.flync_4_bus.LINScheduleTable()

.. autoclass:: flync.model.flync_4_bus.LINScheduleEntry()


.. _flexray_model:

FlexRay Cluster
###############

A FlexRay network is a **cluster** (``communication/channels/flexray/``) and the **frames** scheduled on it. A frame is
placed by its slot and by the cycles in which that slot repeats. ECUs attach like CAN and LIN nodes: a
:class:`~flync.model.flync_4_ecu.flexray_interface.FlexRayInterface` runs on one
:ref:`FlexRay port <flexray_ports>` per channel (A, B), and the :ref:`bus_wiring` puts those ports on the cluster. The
interface's cluster (``bus_ref``) and channels follow from that wiring.

The minimal description is:

* the segment sizes: ``static_slot_count``, ``static_payload_length``, and, for a dynamic segment, ``minislot_count``,
* one ``timings`` entry per frame placement: ``slot_id``, ``base_cycle``, ``cycle_repetition``, and ``channel``,
* per node: its ports, its key slot (``key_slot_id``, ``key_slot_usage``), and the placements it sends and receives.

The protocol durations go in the optional ``timing`` container, grouped by segment. Every field in it is optional:
``cycle`` and ``macrotick_duration`` default to 5 ms and 1 µs, and the other durations are left to the FlexRay driver.
Each check runs when its values are supplied, and a warning names every missing part, so an incomplete timing is never
silently accepted.

Names and ranges follow the FlexRay Protocol Specification. Every sync node sends its own frame in
its key slot, in every cycle, on every channel it is on.

.. admonition:: Expand for a YAML example - 📄 ``communication/channels/flexray/PowertrainFlexRay.flync.yaml``
   :collapsible: closed

   .. literalinclude:: ../../../../examples/flync_example/communication/channels/flexray/PowertrainFlexRay.flync.yaml
      :language: yaml

Cluster
=======

.. autoclass:: flync.model.flync_4_bus.FlexRayCluster()

.. autoclass:: flync.model.flync_4_bus.FlexRayClusterTiming()

.. autoclass:: flync.model.flync_4_bus.FlexRayStaticSegmentTiming()

.. autoclass:: flync.model.flync_4_bus.FlexRayDynamicSegmentTiming()

.. autoclass:: flync.model.flync_4_bus.FlexRayChannelName()

.. autoclass:: flync.model.flync_4_bus.FlexRayKeySlotUsage()

Frames and Schedule
===================

A frame carries a list of :class:`~flync.model.flync_4_bus.FlexRayFrameTiming` entries. A timing is active in
every cycle ``c`` with ``c mod cycle_repetition == base_cycle``. Several entries describe cycle multiplexing
(different ``base_cycle`` / ``cycle_repetition``) or in-cycle repetition (different ``slot_id``). The payload is packed
from the same :class:`~flync.model.flync_4_signal.PDUInstance` objects as every other FLYNC frame.

A node references a **placement**, not a frame: its ``sender_frames`` and ``receiver_frames`` list the ``slot_id``,
``base_cycle``, ``cycle_repetition``, and ``channel`` of each timing it uses, just as a CAN or LIN node references a frame
identifier. Each reference must match one timing exactly; the frame carried there follows from the schedule. A frame with
several timings is referenced once per timing, so different nodes may send different placements of the same frame, while
each placement has one sender.

.. autoclass:: flync.model.flync_4_bus.FlexRayFrame()

.. autoclass:: flync.model.flync_4_bus.FlexRayFrameTiming()

.. autoclass:: flync.model.flync_4_bus.FlexRaySlotSchedule()

.. autoclass:: flync.model.flync_4_bus.FlexRayFrameChannel()
