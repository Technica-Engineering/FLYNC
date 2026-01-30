.. _model_reference:
###################
flync.model
###################

************
FLYNC Model
************

.. autoclass:: flync.model.flync_model.FLYNCModel
   :members:


*********
datatypes
*********

.. autoclass:: flync.model.datatypes.base.Datatype
.. autoclass:: flync.model.datatypes.base.PrimitiveDatatype
.. autoclass:: flync.model.datatypes.base.ComplexDatatype
.. autoclass:: flync.model.datatypes.array.ArrayType
.. autoclass:: flync.model.datatypes.array.ArrayDimension
.. autoclass:: flync.model.datatypes.bitfield.BitfieldEntryValue
.. autoclass:: flync.model.datatypes.bitfield.BitfieldEntry
.. autoclass:: flync.model.datatypes.bitfield.Bitfield
.. autoclass:: flync.model.datatypes.bitrange.BitRange
.. autoclass:: flync.model.datatypes.enum.EnumEntry
.. autoclass:: flync.model.datatypes.enum.Enum
.. autoclass:: flync.model.datatypes.ipaddress.IPv4AddressEntry
.. autoclass:: flync.model.datatypes.ipaddress.IPv6AddressEntry
.. autoclass:: flync.model.datatypes.primitive.Boolean
.. autoclass:: flync.model.datatypes.primitive.BaseInt
.. autoclass:: flync.model.datatypes.primitive.BaseFloat
.. autoclass:: flync.model.datatypes.primitive.UInt8
.. autoclass:: flync.model.datatypes.primitive.UInt16
.. autoclass:: flync.model.datatypes.primitive.UInt32
.. autoclass:: flync.model.datatypes.primitive.UInt64
.. autoclass:: flync.model.datatypes.primitive.SInt8
.. autoclass:: flync.model.datatypes.primitive.SInt16
.. autoclass:: flync.model.datatypes.primitive.SInt32
.. autoclass:: flync.model.datatypes.primitive.SInt64
.. autoclass:: flync.model.datatypes.primitive.Float32
.. autoclass:: flync.model.datatypes.primitive.Float64
.. autoclass:: flync.model.datatypes.string.BaseString
.. autoclass:: flync.model.datatypes.string.FixedLengthString
.. autoclass:: flync.model.datatypes.string.DynamicLengthString
.. autoclass:: flync.model.datatypes.struct.Struct
.. autoclass:: flync.model.datatypes.typedef.Typedef
.. autoclass:: flync.model.datatypes.typedef.UnionMember
.. autoclass:: flync.model.datatypes.typedef.Union
.. autoclass:: flync.model.datatypes.value_range.ValueRange
.. autoclass:: flync.model.datatypes.value_table.ValueTable


***********
flync_4_ecu
***********

ECU Config
##########

.. autoclass:: flync.model.flync_4_ecu.ecu.ECU
.. autoclass:: flync.model.flync_4_ecu.port.ECUPort

Controller Config
##################

.. autoclass:: flync.model.flync_4_ecu.controller.Controller
.. autoclass:: flync.model.flync_4_ecu.controller.ControllerInterface
.. autoclass:: flync.model.flync_4_ecu.controller.VirtualControllerInterface


Switch Config
##############

.. autoclass:: flync.model.flync_4_ecu.switch.Switch
.. autoclass:: flync.model.flync_4_ecu.switch.SwitchPort
.. autoclass:: flync.model.flync_4_ecu.switch.VLANEntry
.. autoclass:: flync.model.flync_4_ecu.switch.MulticastGroup

TCAM
=====

.. autoclass:: flync.model.flync_4_ecu.switch.TCAMRule
.. autoclass:: flync.model.flync_4_ecu.switch.Drop
.. autoclass:: flync.model.flync_4_ecu.switch.Mirror
.. autoclass:: flync.model.flync_4_ecu.switch.ForceEgress
.. autoclass:: flync.model.flync_4_ecu.switch.VLANOverwrite
.. autoclass:: flync.model.flync_4_ecu.switch.RemoveVLAN


PHY Config
###########

.. _mdi_config:

Media-Dependent Interfaces
===========================


.. autoclass:: flync.model.flync_4_ecu.phy.BASET
.. autoclass:: flync.model.flync_4_ecu.phy.BASET1
.. autoclass:: flync.model.flync_4_ecu.phy.BASET1S


.. _mii_config:

Media-Independent Interfaces
============================

.. autoclass:: flync.model.flync_4_ecu.phy.MII
.. autoclass:: flync.model.flync_4_ecu.phy.RMII
.. autoclass:: flync.model.flync_4_ecu.phy.SGMII
.. autoclass:: flync.model.flync_4_ecu.phy.RGMII
.. autoclass:: flync.model.flync_4_ecu.phy.XFI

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

.. autoclass:: flync.model.flync_4_ecu.internal_topology.ECUPortToXConnection
.. autoclass:: flync.model.flync_4_ecu.internal_topology.SwitchPortToXConnection
.. autoclass:: flync.model.flync_4_ecu.internal_topology.ECUPortToSwitchPort
.. autoclass:: flync.model.flync_4_ecu.internal_topology.ECUPortToControllerInterface
.. autoclass:: flync.model.flync_4_ecu.internal_topology.SwitchPortToControllerInterface
.. autoclass:: flync.model.flync_4_ecu.internal_topology.SwitchPortToSwitchPort
.. autoclass:: flync.model.flync_4_ecu.internal_topology.ControllerInterfaceToControllerInterface


Socket Config
##############

.. autoclass:: flync.model.flync_4_ecu.sockets.Socket
.. autoclass:: flync.model.flync_4_ecu.sockets.SocketUDP
.. autoclass:: flync.model.flync_4_ecu.sockets.SocketTCP

Options
========

.. autoclass:: flync.model.flync_4_ecu.sockets.TCPOption
.. autoclass:: flync.model.flync_4_ecu.sockets.UDPOption

Endpoints
==========

.. autoclass:: flync.model.flync_4_ecu.sockets.IPv4AddressEndpoint
.. autoclass:: flync.model.flync_4_ecu.sockets.IPv6AddressEndpoint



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


******************************
flync_4_general_configuration
******************************
    
.. autoclass:: flync.model.flync_4_general_configuration.flync_general.FLYNCGeneralConfig


****************
flync_4_metadata
****************

.. autoclass:: flync.model.flync_4_metadata.metadata.BaseVersion
.. autoclass:: flync.model.flync_4_metadata.metadata.SoftwareBaseMetadata
.. autoclass:: flync.model.flync_4_metadata.metadata.HardwareBaseMetadata
.. autoclass:: flync.model.flync_4_metadata.metadata.BaseMetadata
.. autoclass:: flync.model.flync_4_metadata.metadata.SystemMetadata
.. autoclass:: flync.model.flync_4_metadata.metadata.ECUMetadata
.. autoclass:: flync.model.flync_4_metadata.metadata.EmbeddedMetadata
.. autoclass:: flync.model.flync_4_metadata.metadata.PDUMetadata
.. autoclass:: flync.model.flync_4_metadata.metadata.SocketsPerVLANMetadata
.. autoclass:: flync.model.flync_4_metadata.metadata.SOMEIPServiceMetadata
.. autoclass:: flync.model.flync_4_metadata.metadata.CANBusMetadata



****************
flync_4_safety
****************

.. autoclass:: flync.model.flync_4_safety.e2e.E2EInformation



****************
flync_4_security
****************

MACsec Configuration
####################

.. autoclass:: flync.model.flync_4_security.macsec.MACsecConfig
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

.. autoclass:: flync.model.flync_4_signal.pdu_types.StandardPDU
.. autoclass:: flync.model.flync_4_signal.pdu_types.E2EPDU
.. autoclass:: flync.model.flync_4_signal.pdu_types.SecuredPDU
.. autoclass:: flync.model.flync_4_signal.pdu_types.SwitchedPDUInstance
.. autoclass:: flync.model.flync_4_signal.pdu_types.SegmentPosition
.. autoclass:: flync.model.flync_4_signal.pdu_types.MultiplexedPart
.. autoclass:: flync.model.flync_4_signal.pdu_types.MultiplexedPDU
.. autoclass:: flync.model.flync_4_signal.pdu_types.ContainerPDUEntry
.. autoclass:: flync.model.flync_4_signal.pdu_types.ContainerPDU


Base PDU Configuration
======================

.. autoclass:: flync.model.flync_4_signal.pdu.EventTiming
.. autoclass:: flync.model.flync_4_signal.pdu.CyclicTiming
.. autoclass:: flync.model.flync_4_signal.pdu.PDUTiming
.. autoclass:: flync.model.flync_4_signal.pdu.PDU

PDU Instance Configuration
==========================

.. autoclass:: flync.model.flync_4_signal.pdu_instance.PDUInstance
    

CAN Bus Configuration
#####################

.. autoclass:: flync.model.flync_4_signal.can.CANFrame
.. autoclass:: flync.model.flync_4_signal.can.CANBus


Ethernet N-PDU Configuration
############################

N-PDU Container Deployment
==========================

.. autoclass:: flync.model.flync_4_signal.ethernet_npdu.NPDUContainerTransmitterDeployment
.. autoclass:: flync.model.flync_4_signal.ethernet_npdu.NPDUContainerReceiverDeployment
    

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

.. autoclass:: flync.model.flync_4_someip.deployment.SOMEIPServiceDeployment

.. autoclass:: flync.model.flync_4_someip.deployment.MulticastEndpoint

.. autoclass:: flync.model.flync_4_someip.deployment.TCPDeployment

.. autoclass:: flync.model.flync_4_someip.deployment.UDPDeployment

.. autoclass:: flync.model.flync_4_someip.deployment.BaseUDPDeployment

.. autoclass:: flync.model.flync_4_someip.deployment._Layer4Endpoint

Service Provider
================

.. autoclass:: flync.model.flync_4_someip.deployment.SOMEIPServiceProviderDeployment

Service Consumer
================

.. autoclass:: flync.model.flync_4_someip.deployment.SOMEIPServiceConsumerDeployment



****************
flync_4_topology
****************

.. autoclass:: flync.model.flync_4_topology.system_topology.FLYNCTopology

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

.. autoclass:: flync.model.flync_4_tsn.timesync.PTPTimeTransmitterConfig
.. autoclass:: flync.model.flync_4_tsn.timesync.PTPTimeReceiverConfig
.. autoclass:: flync.model.flync_4_tsn.timesync.PTPPdelayConfig
.. autoclass:: flync.model.flync_4_tsn.timesync.PTPPort
.. autoclass:: flync.model.flync_4_tsn.timesync.PTPConfig


Quality of Service (QoS)
#########################

.. autoclass:: flync.model.flync_4_tsn.qos.FrameFilter

Ingress Per-Stream Filtering and Policing
==========================================

.. autoclass:: flync.model.flync_4_tsn.qos.Stream
.. autoclass:: flync.model.flync_4_tsn.qos.ATSInstance
.. autoclass:: flync.model.flync_4_tsn.qos.SingleRateTwoColorMarker
.. autoclass:: flync.model.flync_4_tsn.qos.SingleRateThreeColorMarker
.. autoclass:: flync.model.flync_4_tsn.qos.DoubleRateThreeColorMarker


Egress Traffic Shaping
######################

.. autoclass:: flync.model.flync_4_tsn.qos.TrafficClass

Shapers
========

.. autoclass:: flync.model.flync_4_tsn.qos.CBSShaper
.. autoclass:: flync.model.flync_4_tsn.qos.ATSShaper

.. autoclass:: flync.model.flync_4_tsn.qos.HTBInstance
.. autoclass:: flync.model.flync_4_tsn.qos.HTBFilter
.. autoclass:: flync.model.flync_4_tsn.qos.ChildClass



***********
flync_4_vsm
***********

VSM Configuration
#################

.. autoclass:: flync.model.flync_4_vsm.vsm.VSMConfig
.. autoclass:: flync.model.flync_4_vsm.vsm.VSMMaster
.. autoclass:: flync.model.flync_4_vsm.vsm.PowerDistributor
.. autoclass:: flync.model.flync_4_vsm.vsm.States
