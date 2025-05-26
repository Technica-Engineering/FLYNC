===========
FLYNC Model
===========

***********
flync_4_ecu
***********

ECU Config
##############

Ecu
===

.. autoclass:: flync.flync_4_ecu.ecu.Ecu


ECU Ports Config
#################

EcuPort
========

.. autoclass:: flync.flync_4_ecu.port.EcuPort

Controller Config
#################

Controller
==========

.. autoclass:: flync.flync_4_ecu.controller.Controller

ControllerInterface
===================

.. autoclass:: flync.flync_4_ecu.controller.ControllerInterface

Methods
-------
.. autofunction:: flync.flync_4_ecu.controller.ControllerInterface.validate_mac_address

VirtualControllerInterface
==========================

.. autoclass:: flync.flync_4_ecu.controller.VirtualControllerInterface

Ipv6AddressEntry
================

.. autoclass:: flync.flync_4_ecu.controller.Ipv6AddressEntry

Ipv4AddressEntry
================

.. autoclass:: flync.flync_4_ecu.controller.Ipv4AddressEntry

Switch Config
#############

Switch
======

.. autoclass:: flync.flync_4_ecu.switch.Switch

SwitchPort
==========

.. autoclass:: flync.flync_4_ecu.switch.SwitchPort

VlanEntry
=========

.. autoclass:: flync.flync_4_ecu.switch.VlanEntry

MulticastGroup
==============

.. autoclass:: flync.flync_4_ecu.switch.MulticastGroup



PHY Config
##########

Media-Dependent Interfaces
==========================

BaseT1
-------

.. autoclass:: flync.flync_4_ecu.phy.BaseT1


BaseT1S
--------

.. autoclass:: flync.flync_4_ecu.phy.BaseT1S

Media-Independent Interfaces
============================

Mii
---

.. autoclass:: flync.flync_4_ecu.phy.Mii

Rmii
----

.. autoclass:: flync.flync_4_ecu.phy.Rmii

Sgmii
-----

.. autoclass:: flync.flync_4_ecu.phy.Sgmii

Rgmii
-----

.. autoclass:: flync.flync_4_ecu.phy.Rgmii


****************
flync_4_topology
****************

System Topology Config
######################

SystemTopology
==============

.. autoclass:: flync.flync_4_topology.system_topology.SystemTopology

ExternalConnection
==================

.. autoclass:: flync.flync_4_topology.system_topology.ExternalConnection


**************
flync-4-someip
**************

Add short description about flync-4-someip.

***********
flync_4_tsn
***********

########################
Quality-of-Service (QoS)
########################

Ingress Per-Stream Filtering and Policing
#########################################

Stream
======

.. autoclass:: flync.flync_4_tsn.qos.Stream

FrameFilter
===========

.. autoclass:: flync.flync_4_tsn.qos.FrameFilter

AtsInstance
===========

.. autoclass:: flync.flync_4_tsn.qos.AtsInstance


Egress Traffic Shaping
######################

TrafficClass
============

.. autoclass:: flync.flync_4_tsn.qos.TrafficClass

CbsShaper
=========

.. autoclass:: flync.flync_4_tsn.qos.CbsShaper

AtsShaper
=========

.. autoclass:: flync.flync_4_tsn.qos.AtsShaper

