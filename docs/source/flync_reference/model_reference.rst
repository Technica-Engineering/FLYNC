.. _model_reference:
###################
flync.model
###################

************
FLYNC Model
************

.. autoclass:: flync.model.flync_model.FlyncModel
   :members:


*********
datatypes
*********

.. autoclass:: flync.model.datatypes.ipaddress.Ipv6AddressEntry
.. autoclass:: flync.model.datatypes.ipaddress.Ipv4AddressEntry
.. autoclass:: flync.model.datatypes.value_range.ValueRange



***********
flync_4_ecu
***********

ECU Config
##########

.. autoclass:: flync.model.flync_4_ecu.ecu.Ecu
.. autoclass:: flync.model.flync_4_ecu.port.EcuPort

Controller Config
##################

.. autoclass:: flync.model.flync_4_ecu.controller.Controller
.. autoclass:: flync.model.flync_4_ecu.controller.ControllerInterface
.. autoclass:: flync.model.flync_4_ecu.controller.VirtualControllerInterface


Switch Config
##############

.. autoclass:: flync.model.flync_4_ecu.switch.Switch
.. autoclass:: flync.model.flync_4_ecu.switch.SwitchPort
.. autoclass:: flync.model.flync_4_ecu.switch.VlanEntry
.. autoclass:: flync.model.flync_4_ecu.switch.MulticastGroup

TCAM
=====

.. autoclass:: flync.model.flync_4_ecu.switch.TcamRule
.. autoclass:: flync.model.flync_4_ecu.switch.Drop
.. autoclass:: flync.model.flync_4_ecu.switch.Mirror
.. autoclass:: flync.model.flync_4_ecu.switch.ForceEgress
.. autoclass:: flync.model.flync_4_ecu.switch.VlanOverwrite
.. autoclass:: flync.model.flync_4_ecu.switch.RemoveVlan


PHY Config
###########

.. _mdi_config:

Media-Dependent Interfaces
===========================


.. autoclass:: flync.model.flync_4_ecu.phy.BaseT
.. autoclass:: flync.model.flync_4_ecu.phy.BaseT1
.. autoclass:: flync.model.flync_4_ecu.phy.BaseT1S


.. _mii_config:

Media-Independent Interfaces
============================

.. autoclass:: flync.model.flync_4_ecu.phy.Mii
.. autoclass:: flync.model.flync_4_ecu.phy.Rmii
.. autoclass:: flync.model.flync_4_ecu.phy.Sgmii
.. autoclass:: flync.model.flync_4_ecu.phy.Rgmii
.. autoclass:: flync.model.flync_4_ecu.phy.Xfi

.. _internal_topology:

ECU Internal Topology
######################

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


Socket Config
##############

.. autoclass:: flync.model.flync_4_ecu.sockets.Socket
.. autoclass:: flync.model.flync_4_ecu.sockets.SocketUdp
.. autoclass:: flync.model.flync_4_ecu.sockets.SocketTcp

Options
========

.. autoclass:: flync.model.flync_4_ecu.sockets.TcpOption
.. autoclass:: flync.model.flync_4_ecu.sockets.UdpOption

Endpoints
==========

.. autoclass:: flync.model.flync_4_ecu.sockets.Ipv4AddressEndpoint
.. autoclass:: flync.model.flync_4_ecu.sockets.Ipv6AddressEndpoint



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

.. autoclass:: flync.model.flync_4_fdn.comm_gateway.Can2EthGatewayEntry
.. autoclass:: flync.model.flync_4_fdn.comm_gateway.Eth2CanGatewayEntry


******************************
flync_4_general_configuration
******************************
    
.. autoclass:: flync.model.flync_4_general_configuration.flync_general.FlyncGeneralConfig


****************
flync_4_metadata
****************

.. autoclass:: flync.model.flync_4_metadata.metadata.BaseMetadata
.. autoclass:: flync.model.flync_4_metadata.metadata.SystemMetadata
.. autoclass:: flync.model.flync_4_metadata.metadata.HardwareMetadata
.. autoclass:: flync.model.flync_4_metadata.metadata.ComponentSoftwareMetadata
.. autoclass:: flync.model.flync_4_metadata.metadata.EcuMetadata
.. autoclass:: flync.model.flync_4_metadata.metadata.ControllerMetadata
.. autoclass:: flync.model.flync_4_metadata.metadata.SwitchMetadata
.. autoclass:: flync.model.flync_4_metadata.metadata.PduMetadata
.. autoclass:: flync.model.flync_4_metadata.metadata.SocketsPerVlanMetadata
.. autoclass:: flync.model.flync_4_metadata.metadata.SomeIpServiceMetadata
.. autoclass:: flync.model.flync_4_metadata.metadata.CanBusMetadata



****************
flync_4_safety
****************

.. autoclass:: flync.model.flync_4_safety.e2e.E2EInformation



****************
flync_4_security
****************

MACsec Configuration
####################

.. autoclass:: flync.model.flync_4_security.macsec.MacsecConfig
.. autoclass:: flync.model.flync_4_security.macsec.IntegrityWithoutConfidentiality
.. autoclass:: flync.model.flync_4_security.macsec.IntegrityWithConfidentiality


SecOC Configuration
###################

.. autoclass:: flync.model.flync_4_security.secoc.SecOCConfiguration

Firewall Configuration
######################

.. autoclass:: flync.model.flync_4_security.firewall.Firewall
.. autoclass:: flync.model.flync_4_security.firewall.FirewallRule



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

.. autoclass:: flync.model.flync_4_signal.can.CanFrame
.. autoclass:: flync.model.flync_4_signal.can.CanBus


Ethernet N-PDU Configuration
############################

N-PDU Container Deployment
==========================

.. autoclass:: flync.model.flync_4_signal.ethernet_npdu.NPduContainerTransmitterDeployment
.. autoclass:: flync.model.flync_4_signal.ethernet_npdu.NPduContainerReceiverDeployment
    

Message Catalogue Configuration
###############################

.. autoclass:: flync.model.flync_4_signal.channels.Channel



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
flync_4_topology
****************

.. autoclass:: flync.model.flync_4_topology.system_topology.FlyncTopology

System Topology
################

.. autoclass:: flync.model.flync_4_topology.system_topology.SystemTopology
.. autoclass:: flync.model.flync_4_topology.system_topology.ExternalConnection

Multicast Paths
################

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


Quality of Service (QoS)
#########################

.. autoclass:: flync.model.flync_4_tsn.qos.FrameFilter

Ingress Per-Stream Filtering and Policing
==========================================

.. autoclass:: flync.model.flync_4_tsn.qos.Stream
.. autoclass:: flync.model.flync_4_tsn.qos.AtsInstance
.. autoclass:: flync.model.flync_4_tsn.qos.SingleRateTwoColorMarker
.. autoclass:: flync.model.flync_4_tsn.qos.SingleRateThreeColorMarker
.. autoclass:: flync.model.flync_4_tsn.qos.DoubleRateThreeColorMarker


Egress Traffic Shaping
######################

.. autoclass:: flync.model.flync_4_tsn.qos.TrafficClass

Shapers
========

.. autoclass:: flync.model.flync_4_tsn.qos.CbsShaper
.. autoclass:: flync.model.flync_4_tsn.qos.AtsShaper

.. autoclass:: flync.model.flync_4_tsn.qos.HtbInstance
.. autoclass:: flync.model.flync_4_tsn.qos.HtbFilter
.. autoclass:: flync.model.flync_4_tsn.qos.ChildClass



***********
flync_4_vsm
***********

VSM Configuration
#################

.. autoclass:: flync.model.flync_4_vsm.vsm.VsmConfig
.. autoclass:: flync.model.flync_4_vsm.vsm.VsmMaster
.. autoclass:: flync.model.flync_4_vsm.vsm.PowerDistributor
.. autoclass:: flync.model.flync_4_vsm.vsm.States
