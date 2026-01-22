.. _api_reference:

=============
API Reference
=============

****************
FLYNC Base Model
****************

.. autoclass:: flync.model.flync_model.FlyncModel

***********
flync_4_ecu
***********

ECU Config
##########

Ecu
===

.. autoclass:: flync.model.flync_4_ecu.ecu.Ecu


ECU Ports Config
################

EcuPort
=======

.. autoclass:: flync.model.flync_4_ecu.port.EcuPort

Controller Config
#################

Controller
==========

.. autoclass:: flync.model.flync_4_ecu.controller.Controller

ControllerInterface
===================

.. autoclass:: flync.model.flync_4_ecu.controller.ControllerInterface


VirtualControllerInterface
==========================

.. autoclass:: flync.model.flync_4_ecu.controller.VirtualControllerInterface


Sockets Config
##############


.. autoclass:: flync.model.flync_4_ecu.sockets.Socket

TCPOption
=========

.. autoclass:: flync.model.flync_4_ecu.sockets.TCPOption


UDPOption
=========

.. autoclass:: flync.model.flync_4_ecu.sockets.UDPOption

SocketUDP
=========

.. autoclass:: flync.model.flync_4_ecu.sockets.SocketUDP

SocketTCP
=========

.. autoclass:: flync.model.flync_4_ecu.sockets.SocketTCP

Ipv4AddressEndpoint
===================

.. autoclass:: flync.model.flync_4_ecu.sockets.Ipv4AddressEndpoint

Ipv6AddressEndpoint
===================

.. autoclass:: flync.model.flync_4_ecu.sockets.Ipv6AddressEndpoint

Switch Config
#############

Switch
======

.. autoclass:: flync.model.flync_4_ecu.switch.Switch

SwitchPort
==========

.. autoclass:: flync.model.flync_4_ecu.switch.SwitchPort

VlanEntry
=========

.. autoclass:: flync.model.flync_4_ecu.switch.VlanEntry

MulticastGroup
==============

.. autoclass:: flync.model.flync_4_ecu.switch.MulticastGroup

TcamRule
========

.. autoclass:: flync.model.flync_4_ecu.switch.TcamRule

Drop
====

.. autoclass:: flync.model.flync_4_ecu.switch.Drop

Mirror
======

.. autoclass:: flync.model.flync_4_ecu.switch.Mirror

ForceEgress
===========

.. autoclass:: flync.model.flync_4_ecu.switch.ForceEgress

VlanOverwrite
=============

.. autoclass:: flync.model.flync_4_ecu.switch.VlanOverwrite

RemoveVlan
==========

.. autoclass:: flync.model.flync_4_ecu.switch.RemoveVlan


PHY Config
##########

.. _mdi_config:

Media-Dependent Interfaces
==========================

BaseT1
------

.. autoclass:: flync.model.flync_4_ecu.phy.BaseT1


BaseT1S
-------

.. autoclass:: flync.model.flync_4_ecu.phy.BaseT1S


.. _mii_config:

Media-Independent Interfaces
============================

Mii
---

.. autoclass:: flync.model.flync_4_ecu.phy.Mii

Rmii
----

.. autoclass:: flync.model.flync_4_ecu.phy.Rmii

Sgmii
-----

.. autoclass:: flync.model.flync_4_ecu.phy.Sgmii

Rgmii
-----

.. autoclass:: flync.model.flync_4_ecu.phy.Rgmii

Xfi
---

.. autoclass:: flync.model.flync_4_ecu.phy.Xfi

.. _internal_topology:

ECU Internal Topology Config
############################

Internal Connection
===================

.. autoclass:: flync.model.flync_4_ecu.internal_topology.InternalTopology

.. autoclass:: flync.model.flync_4_ecu.internal_topology.InternalConnectionUnion

.. autoclass:: flync.model.flync_4_ecu.internal_topology.InternalConnection


Types of Internal Connections
=============================

.. autoclass:: flync.model.flync_4_ecu.internal_topology.EcuPortToXConnection
.. autoclass:: flync.model.flync_4_ecu.internal_topology.SwitchPortToXConnection
.. autoclass:: flync.model.flync_4_ecu.internal_topology.EcuPortToSwitchPort
.. autoclass:: flync.model.flync_4_ecu.internal_topology.EcuPortToControllerInterface
.. autoclass:: flync.model.flync_4_ecu.internal_topology.SwitchPortToControllerInterface
.. autoclass:: flync.model.flync_4_ecu.internal_topology.SwitchPortToSwitchPort
.. autoclass:: flync.model.flync_4_ecu.internal_topology.ControllerInterfaceToControllerInterface


****************
flync_4_topology
****************

Flync Topology Config
#####################

FlyncTopology
=============

.. autoclass:: flync.model.flync_4_topology.system_topology.FlyncTopology

SystemTopology
==============

.. autoclass:: flync.model.flync_4_topology.system_topology.SystemTopology

ExternalConnection
==================

.. autoclass:: flync.model.flync_4_topology.system_topology.ExternalConnection

MulticastPaths
==============
.. autoclass:: flync.model.flync_4_topology.multicast_paths.MulticastConfig
.. autoclass:: flync.model.flync_4_topology.multicast_paths.MulticastPath

***********
flync_4_tsn
***********

Time Synchronization (gPTP)
###########################

.. autoclass:: flync.model.flync_4_tsn.timesync.PtpTimeTransmitterConfig
.. autoclass:: flync.model.flync_4_tsn.timesync.PtpTimeReceiverConfig
.. autoclass:: flync.model.flync_4_tsn.timesync.PtpPdelayConfig
.. autoclass:: flync.model.flync_4_tsn.timesync.PtpPort
.. autoclass:: flync.model.flync_4_tsn.timesync.PtpConfig


Ingress Per-Stream Filtering and Policing
#########################################

Stream
======

.. autoclass:: flync.model.flync_4_tsn.qos.Stream

FrameFilter
===========

.. autoclass:: flync.model.flync_4_tsn.qos.FrameFilter

Policer
=======

.. autoclass:: flync.model.flync_4_tsn.qos.SingleRateTwoColorMarker

.. autoclass:: flync.model.flync_4_tsn.qos.SingleRateThreeColorMarker

.. autoclass:: flync.model.flync_4_tsn.qos.DoubleRateThreeColorMarker

AtsInstance
===========

.. autoclass:: flync.model.flync_4_tsn.qos.AtsInstance


Egress Traffic Shaping
######################

TrafficClass
============

.. autoclass:: flync.model.flync_4_tsn.qos.TrafficClass

CbsShaper
=========

.. autoclass:: flync.model.flync_4_tsn.qos.CbsShaper

AtsShaper
=========

.. autoclass:: flync.model.flync_4_tsn.qos.AtsShaper

HTB Shaper
========

.. autoclass:: flync.model.flync_4_tsn.qos.HTBInstance

.. autoclass:: flync.model.flync_4_tsn.qos.HTBFilter

.. autoclass:: flync.model.flync_4_tsn.qos.ChildClass




**************
flync_4_someip
**************

Service Discovery
#################

.. autoclass:: flync.model.flync_4_someip.service_interface.SDConfig

Service Interface
#################

.. autoclass:: flync.model.flync_4_someip.service_interface.ServiceInterface

Method
======

.. autoclass:: flync.model.flync_4_someip.service_interface.Method
.. autoclass:: flync.model.flync_4_someip.service_interface.FireAndForgetMethod
.. autoclass:: flync.model.flync_4_someip.service_interface.RequestResponseMethod

Eventgroup
==========

.. autoclass:: flync.model.flync_4_someip.service_interface.Eventgroup

Event
=====

.. autoclass:: flync.model.flync_4_someip.service_interface.Event

Service Deployment
##################

.. autoclass:: flync.model.flync_4_someip.deployment.SomeIpServiceDeployment

.. autoclass:: flync.model.flync_4_someip.deployment.MulticastEndpoint

.. autoclass:: flync.model.flync_4_someip.deployment.TCPDeployment

.. autoclass:: flync.model.flync_4_someip.deployment.UDPDeployment

.. autoclass:: flync.model.flync_4_someip.deployment.BaseUDPDeployment

.. autoclass:: flync.model.flync_4_someip.deployment._Layer4Endpoint

Service Provider
================

.. autoclass:: flync.model.flync_4_someip.deployment.SomeIpServiceProviderDeployment

Service Consumer
================

.. autoclass:: flync.model.flync_4_someip.deployment.SomeIpServiceConsumerDeployment


****************
flync_4_security
****************

MACsec Configuration
####################

.. autoclass:: flync.model.flync_4_security.macsec.MacsecConfig

.. autoclass:: flync.model.flync_4_security.macsec.IntegrityWithoutConfidentiality

.. autoclass:: flync.model.flync_4_security.macsec.IntegrityWithConfidentiality

E2E Information
###############

.. autoclass:: flync.model.flync_4_safety.e2e.E2EInformation

SecOC Configuration
###################

.. autoclass:: flync.model.flync_4_security.secoc.SecOCConfiguration

Firewall Configuration
######################

.. autoclass:: flync.model.flync_4_security.firewall.Firewall

.. autoclass:: flync.model.flync_4_security.firewall.FirewallRule


*********
datatypes
*********

Ipv6AddressEntry
================

.. autoclass:: flync.model.datatypes.ipaddress.Ipv6AddressEntry

Ipv4AddressEntry
================

.. autoclass:: flync.model.datatypes.ipaddress.Ipv4AddressEntry



ValueRange
==========

.. autoclass:: flync.model.datatypes.value_range.ValueRange

****************
flync_4_metadata
****************

.. autoclass:: flync.model.flync_4_metadata.metadata.BaseMetadata
.. autoclass:: flync.model.flync_4_metadata.metadata.SystemMetadata
.. autoclass:: flync.model.flync_4_metadata.metadata.HardwareMetadata
.. autoclass:: flync.model.flync_4_metadata.metadata.EcuMetadata
.. autoclass:: flync.model.flync_4_metadata.metadata.ControllerMetadata
.. autoclass:: flync.model.flync_4_metadata.metadata.SwitchMetadata
.. autoclass:: flync.model.flync_4_metadata.metadata.PduMetadata
.. autoclass:: flync.model.flync_4_metadata.metadata.SocketsPerVlanMetadata
.. autoclass:: flync.model.flync_4_metadata.metadata.SomeIpServiceMetadata
.. autoclass:: flync.model.flync_4_metadata.metadata.CanBusMetadata

    



***********
flync_4_vsm
***********

VSM Configuration
#################

.. autoclass:: flync.model.flync_4_vsm.vsm.VSMConfig

.. autoclass:: flync.model.flync_4_vsm.vsm.VSMMaster

.. autoclass:: flync.model.flync_4_vsm.vsm.PowerDistributor

.. autoclass:: flync.model.flync_4_vsm.vsm.States



**************
flync_4_signal
**************

Signal and Signal Group Configuration
#####################################

.. autoclass:: flync.model.flync_4_signal.signal.Signal

.. autoclass:: flync.model.flync_4_signal.signal.SignalInstance

.. autoclass:: flync.model.flync_4_signal.signal.SignalGroup

.. autoclass:: flync.model.flync_4_signal.signal.SignalGroupInstance


PDU Configuration
#################

PDU Types
=========

.. autoclass:: flync.model.flync_4_signal.pdu_types.StandardPdu

.. autoclass:: flync.model.flync_4_signal.pdu_types.E2EPdu

.. autoclass:: flync.model.flync_4_signal.pdu_types.SecuredPdu

.. autoclass:: flync.model.flync_4_signal.pdu_types.SwitchedPduInstance

.. autoclass:: flync.model.flync_4_signal.pdu_types.SegmentPosition

.. autoclass:: flync.model.flync_4_signal.pdu_types.MultiplexedPart

.. autoclass:: flync.model.flync_4_signal.pdu_types.MultiplexedPdu

.. autoclass:: flync.model.flync_4_signal.pdu_types.ContainerPduEntry

.. autoclass:: flync.model.flync_4_signal.pdu_types.ContainerPdu


Base PDU Configuration
======================

.. autoclass:: flync.model.flync_4_signal.pdu.EventTiming

.. autoclass:: flync.model.flync_4_signal.pdu.CyclicTiming

.. autoclass:: flync.model.flync_4_signal.pdu.PduTiming

.. autoclass:: flync.model.flync_4_signal.pdu.Pdu

PDU Instance Configuration
==========================

.. autoclass:: flync.model.flync_4_signal.pdu_instance.PduInstance
    

CAN Bus Configuration
#####################

CAN Frame
=========

.. autoclass:: flync.model.flync_4_signal.can.CANFrame


CAN(-FD) Bus
============

.. autoclass:: flync.model.flync_4_signal.can.CANBus


Ethernet N-PDU Configuration
############################

N-PDU Container Deployment
==========================

.. autoclass:: flync.model.flync_4_signal.ethernet_npdu.NPduContainerTransmitterDeployment

.. autoclass:: flync.model.flync_4_signal.ethernet_npdu.NPduContainerReceiverDeployment
    

Message Catalogue Configuration
###############################

.. autoclass:: flync.model.flync_4_signal.channels.Channel


***********
flync_4_fdn
***********
FDN (Flexible Digital Network) is the name for a bundled set of communication technologies that run over automotive Ethernet.

It is designed to be flexible, scalable and future-proof, allowing the vehicle's electronic domains to exchange data through a common Ethernet backbone.
The approach reuses the standard AUTOSAR nPDU concept: legacy bus messages (CAN, CAN-FD, FlexRay, etc.) from a given zone are packaged into an Ethernet container and forwarded to the other zones and the high-performance compute (HPC).

.. note::
    FDN is targeted at command-&-control interzonal traffic (e.g., vehicle-wide control signals), not at high-bandwidth streams such as video or audio.

Communication Gateway
#####################

.. autoclass:: flync.model.flync_4_fdn.comm_gateway.CAN2EthGatewayEntry

.. autoclass:: flync.model.flync_4_fdn.comm_gateway.Eth2CANGatewayEntry

General FLYNC Config
####################

.. autoclass:: flync.model.flync_4_general_configuration.flync_general.FlyncGeneralConfig
