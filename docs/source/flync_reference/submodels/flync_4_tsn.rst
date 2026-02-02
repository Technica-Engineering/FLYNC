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

.. autoclass:: flync.model.flync_4_tsn.timesync.PtpTimeTransmitterConfig()
.. autoclass:: flync.model.flync_4_tsn.timesync.PtpTimeReceiverConfig()
.. autoclass:: flync.model.flync_4_tsn.timesync.PtpPdelayConfig()
.. autoclass:: flync.model.flync_4_tsn.timesync.PtpPort()
.. autoclass:: flync.model.flync_4_tsn.timesync.PtpConfig()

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
.. autoclass:: flync.model.flync_4_tsn.qos.AtsInstance()
.. autoclass:: flync.model.flync_4_tsn.qos.SingleRateTwoColorMarker()
.. autoclass:: flync.model.flync_4_tsn.qos.SingleRateThreeColorMarker()
.. autoclass:: flync.model.flync_4_tsn.qos.DoubleRateThreeColorMarker()


Egress Traffic Shaping
######################

.. autoclass:: flync.model.flync_4_tsn.qos.TrafficClass()

Shapers
========

.. autoclass:: flync.model.flync_4_tsn.qos.CbsShaper()
.. autoclass:: flync.model.flync_4_tsn.qos.AtsShaper()

.. autoclass:: flync.model.flync_4_tsn.qos.HtbInstance()
.. autoclass:: flync.model.flync_4_tsn.qos.HtbFilter()
.. autoclass:: flync.model.flync_4_tsn.qos.ChildClass()

