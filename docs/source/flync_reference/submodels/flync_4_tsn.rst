.. _tsn:

***********
flync_4_tsn
***********

.. _time_sync:

Time Synchronization (gPTP)
###########################

.. admonition:: Expand for Schematic
   :collapsible: closed

   .. image:: ../../_static/images/schematics/timesync_schematic.png
      :width: 1700px
      :align: left

.. autoclass:: flync.model.flync_4_tsn.timesync.PTPTimeTransmitterConfig()
.. autoclass:: flync.model.flync_4_tsn.timesync.PTPTimeReceiverConfig()
.. autoclass:: flync.model.flync_4_tsn.timesync.PTPPdelayConfig()
.. autoclass:: flync.model.flync_4_tsn.timesync.PTPPort()
.. autoclass:: flync.model.flync_4_tsn.timesync.PTPConfig()

.. _qos:

Quality of Service (QoS)
#########################

.. admonition:: Expand for Schematic
   :collapsible: closed

   .. image:: ../../_static/images/schematics/qos_schematic.png
      :width: 1700px
      :align: left

.. autoclass:: flync.model.flync_4_tsn.qos.FrameFilter()

Ingress Per-Stream Filtering and Policing
==========================================

.. autoclass:: flync.model.flync_4_tsn.qos.Stream()
.. autoclass:: flync.model.flync_4_tsn.qos.ATSInstance()
.. autoclass:: flync.model.flync_4_tsn.qos.SingleRateTwoColorMarker()
.. autoclass:: flync.model.flync_4_tsn.qos.SingleRateThreeColorMarker()
.. autoclass:: flync.model.flync_4_tsn.qos.DoubleRateThreeColorMarker()


Egress Traffic Shaping
######################

.. autoclass:: flync.model.flync_4_tsn.qos.TrafficClass()

Shapers
========

.. autoclass:: flync.model.flync_4_tsn.qos.CBSShaper()
.. autoclass:: flync.model.flync_4_tsn.qos.ATSShaper()

.. autoclass:: flync.model.flync_4_tsn.qos.HTBInstance()
.. autoclass:: flync.model.flync_4_tsn.qos.HTBFilter()
.. autoclass:: flync.model.flync_4_tsn.qos.ChildClass()

