.. _flync_4_power:

#############
flync_4_power
#############

Optional modeling of system-wide power planes, ECU power supply, and wake-up.

.. note::
   The supply planes of the vehicle are defined once in ``topology/power_planes.flync.yaml``.
   Each ECU describes its power inputs and outputs and its wake inputs and outputs in ``power.flync.yaml`` inside the ECU folder.

   Network management (:ref:`flync_4_nm`) models the *logical* sleep and wake state of a group. This module models the *physical* aspect.

Power planes
############

.. autoclass:: flync.model.flync_4_power.PowerPlane()

.. admonition:: Expand for a YAML example - 📄 ``power_planes.flync.yaml``
   :collapsible: closed

   .. literalinclude:: ../../_static/flync_example/topology/power_planes.flync.yaml
      :language: yaml

ECU power
#########

``power.flync.yaml`` is optional for every ECU. Names are unique across the ECU file.

.. autoclass:: flync.model.flync_4_power.ECUPower()
.. autoclass:: flync.model.flync_4_power.PowerInput()
.. autoclass:: flync.model.flync_4_power.PowerOutput()
.. autoclass:: flync.model.flync_4_power.PowerOutputActivation()

Wake inputs
***********

.. autoclass:: flync.model.flync_4_power.PinWakeInput()
.. autoclass:: flync.model.flync_4_power.EthernetWakeInput()
.. autoclass:: flync.model.flync_4_power.CANWakeInput()
.. autoclass:: flync.model.flync_4_power.LINWakeInput()
.. autoclass:: flync.model.flync_4_power.TimerWakeInput()
.. autoclass:: flync.model.flync_4_power.PowerInputWakeInput()

Wake outputs
************

.. autoclass:: flync.model.flync_4_power.PinWakeOutput()
.. autoclass:: flync.model.flync_4_power.EthernetWakeOutput()
.. autoclass:: flync.model.flync_4_power.CANWakeOutput()
.. autoclass:: flync.model.flync_4_power.LINWakeOutput()

CAN partial networking
======================

With ``mechanism: partial_networking`` (selective wake-up, ISO 11898-2), a CAN wake input lists its ``wake_filters``
and a CAN wake output lists the ``wake_frames`` it sends. A frame passes a filter when its identifier matches ``can_id``
in every bit set in ``id_mask`` and, if a ``data_mask`` is given, at least one bit set in the data mask is also set in
the frame's data. A transceiver with several filters wakes on any of them. J1939 frames are not matched.

.. code-block:: yaml

   wake_inputs:
     - name: wake_can
       type: can
       port: zgw_can_p1
       mechanism: partial_networking
       wake_filters:
         - can_id: 0x511
           id_format: standard_11bit
           id_mask: 0x7FF            # optional, default: every bit must match
           data_mask: [0x00, 0x00, 0x01]  # optional
   wake_outputs:
     - name: wake_can_out
       type: can
       port: zgw_can_p1
       mechanism: partial_networking
       wake_frames:
         - frame_ref: 0x510
           id_format: standard_11bit

.. autoclass:: flync.model.flync_4_power.CANWakeFilter()
   :members: matches

.. admonition:: Expand for a YAML example - 📄 ``power.flync.yaml``
   :collapsible: closed

   .. literalinclude:: ../../_static/flync_example/ecus/zonal_gateway/power.flync.yaml
      :language: yaml

Validation
##########

Besides the checks of each class, the assembled system is checked for:

- **References**: every input names a known plane, every output a known plane that has no ``source`` and no other
  feeder, and every switched plane has a feeder. ``fed_from``, ``triggered_by``, and power-input wake-ups resolve within
  the ECU. Ethernet, CAN, and LIN wake-ups name a port of their kind on the ECU, and ``active_in`` names a state
  management group and flags of its NM PDU.
- **Plane hierarchy**: the planes form a tree, so no output feeds, directly or indirectly, the plane it is fed from.
- **Electrical fit**: the plane's nominal voltage lies inside each input's ``operating_voltage_range``. A warning is
  raised when the nominal currents on a switched plane exceed the rating of its output.
- **Wake links**: ``OPEN-TC10`` needs a ``base_t1`` port and ``OPEN-TC14`` a ``base_t1s`` port. A warning is raised when an
  Ethernet wake output reaches a wake-capable link partner that has no wake input on that port.
- **CAN wake frames**: on a port that is on a bus, every frame in ``wake_frames`` is a frame of that bus, and every wake
  filter matches at least one frame of the bus. A warning is raised when a filter's ``data_mask`` is longer than the
  shortest frame it matches.
