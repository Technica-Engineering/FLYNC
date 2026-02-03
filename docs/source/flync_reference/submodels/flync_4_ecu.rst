.. _ecu:

###########
flync_4_ecu
###########

ECU Config
##########


.. admonition:: Expand for Schematic
   :collapsible: closed

   .. image:: ../../_static/images/schematics/ecu_schematics.png
      :width: 1500px
      :align: left

.. autoclass:: flync.model.flync_4_ecu.ecu.ECU()


.. _ecu_ports:

ECU Ports Config
#################


.. admonition:: Expand for Schematic
   :collapsible: closed
   
   .. image:: ../../_static/images/schematics/ports_schematic.png
      :width: 1700px
      :align: left

.. admonition:: Expand for a YAML example 
   :collapsible: closed

   .. literalinclude:: ../../_static/flync_example/ecus/eth_ecu/ports/eth_ecu_ports.flync.yaml
      :language: yaml


.. hint::
   
   In case of a port with an external PHY, we need to include ``mdi_config`` (see :ref:`mdi_config`), and ``mii_config`` (see :ref:`mii_config`). 

.. autoclass:: flync.model.flync_4_ecu.port.ECUPort()


.. _controller:

Controller Config
##################

.. admonition:: Expand for Schematic
   :collapsible: closed

   .. image:: ../../_static/images/schematics/controller_schematic.png
      :width: 1700px
      :align: left

.. admonition:: Expand for a YAML example 
   :collapsible: closed

   .. literalinclude:: ../../_static/flync_example/ecus/eth_ecu/controllers/eth_ecu_controller1.flync.yaml
      :language: yaml


.. hint::
   
   For controller interfaces that have an external PHY, the ``mii_config`` (see :ref:`mii_config`) for that interface must be provided.
   For controller interfaces with integrated PHY, no ``mii_config`` is needed.

.. warning:: 
   
   In any case, the MDI configuration is **never** configured on the controller interface, but on the ECU Ports. See :ref:`ecu_ports` for more details.


.. autoclass:: flync.model.flync_4_ecu.controller.Controller()
.. autoclass:: flync.model.flync_4_ecu.controller.ControllerInterface()
.. autoclass:: flync.model.flync_4_ecu.controller.VirtualControllerInterface()


.. _switch:

Switch Config
##############

.. admonition:: Expand for Schematic
   :collapsible: closed

   .. image:: ../../_static/images/schematics/switch_schematic.png
      :width: 1700px
      :align: left

.. admonition:: Expand for a YAML example 
   :collapsible: closed

   .. literalinclude:: ../../_static/flync_example/ecus/high_processing_core/switches/hpc_switch1.flync.yaml
      :language: yaml


.. hint::
   
   Similar to controller config, each port of switch with an external PHY has an ``mii_config`` (see :ref:`mii_config`), 
   describing the various properties of the MII connected to that port.
   For switch ports using an integrated PHY, no ``mii_config`` is needed.

.. autoclass:: flync.model.flync_4_ecu.switch.Switch()
.. autoclass:: flync.model.flync_4_ecu.switch.SwitchPort()
.. autoclass:: flync.model.flync_4_ecu.switch.VLANEntry()
.. autoclass:: flync.model.flync_4_ecu.switch.MulticastGroup()

TCAM
=====

.. autoclass:: flync.model.flync_4_ecu.switch.TCAMRule()
.. autoclass:: flync.model.flync_4_ecu.switch.Drop()
.. autoclass:: flync.model.flync_4_ecu.switch.Mirror()
.. autoclass:: flync.model.flync_4_ecu.switch.ForceEgress()
.. autoclass:: flync.model.flync_4_ecu.switch.VLANOverwrite()
.. autoclass:: flync.model.flync_4_ecu.switch.RemoveVLAN()


.. _phy:

PHY Config
###########

.. _mdi_config:

Media-Dependent Interfaces
===========================


.. autoclass:: flync.model.flync_4_ecu.phy.BASET()
.. autoclass:: flync.model.flync_4_ecu.phy.BASET1()
.. autoclass:: flync.model.flync_4_ecu.phy.BASET1S()


.. _mii_config:

Media-Independent Interfaces
============================

.. autoclass:: flync.model.flync_4_ecu.phy.MII()
.. autoclass:: flync.model.flync_4_ecu.phy.RMII()
.. autoclass:: flync.model.flync_4_ecu.phy.SGMII()
.. autoclass:: flync.model.flync_4_ecu.phy.RGMII()
.. autoclass:: flync.model.flync_4_ecu.phy.XFI()

.. _internal_topology:

ECU Internal Topology
######################

.. admonition:: Expand for Schematic
   :collapsible: closed

   .. image:: ../../_static/images/schematics/internal_topology_schematic.png
      :width: 1700px
      :align: left

.. admonition:: Expand for a YAML example 
   :collapsible: closed

   .. literalinclude:: ../../_static/flync_example/ecus/eth_ecu/internal_topology/eth_ecu_topology.flync.yaml


Internal Connection
===================

.. hint::
   
   Each connection will contain a ``type``, and the two interconnected entities' names.

.. note:: The fields of a connection will be different, depending on the kind of connection.

Types of Internal Connections
=============================


.. table:: **Types of Internal Connections**
   :align: left

   +-------------------------------------------------+-------------------------------+-----------------------------+
   |``type``                                         |1st Attribute                  |2nd Attribute                |
   +=================================================+===============================+=============================+
   |``ecu_port_to_switch_port``                      |``ecu_port``                   |``switch_port``              |
   +-------------------------------------------------+-------------------------------+-----------------------------+
   |``ecu_port_to_controller_interface``             |``ecu_port``                   |``controller_interface``     |
   +-------------------------------------------------+-------------------------------+-----------------------------+
   |``switch_port_to_controller_interface``          |``switch_port``                |``controller_interface``     |
   +-------------------------------------------------+-------------------------------+-----------------------------+
   |``switch_port_to_switch_port``                   |``switch_port_1``              |``switch_port_2``            |
   +-------------------------------------------------+-------------------------------+-----------------------------+
   |``controller_interface_to_controller_interface`` |``controller_interface_1``     |``controller_interface_2``   |
   +-------------------------------------------------+-------------------------------+-----------------------------+

.. autoclass:: flync.model.flync_4_ecu.internal_topology.InternalTopology()
.. autoclass:: flync.model.flync_4_ecu.internal_topology.InternalConnectionUnion()
.. autoclass:: flync.model.flync_4_ecu.internal_topology.InternalConnection()

.. autoclass:: flync.model.flync_4_ecu.internal_topology.ECUPortToXConnection()
.. autoclass:: flync.model.flync_4_ecu.internal_topology.SwitchPortToXConnection()
.. autoclass:: flync.model.flync_4_ecu.internal_topology.ECUPortToSwitchPort()
.. autoclass:: flync.model.flync_4_ecu.internal_topology.ECUPortToControllerInterface()
.. autoclass:: flync.model.flync_4_ecu.internal_topology.SwitchPortToControllerInterface()
.. autoclass:: flync.model.flync_4_ecu.internal_topology.SwitchPortToSwitchPort()
.. autoclass:: flync.model.flync_4_ecu.internal_topology.ControllerInterfaceToControllerInterface()


.. _socket:

Socket Config
##############


.. hint::

   Deployments can include:

   - **Consumer SOME/IP Service Instance** configuration.
   - **Provider SOME/IP Service Instance** configuration.



.. autoclass:: flync.model.flync_4_ecu.sockets.Socket()
.. autoclass:: flync.model.flync_4_ecu.sockets.SocketUDP()
.. autoclass:: flync.model.flync_4_ecu.sockets.SocketTCP()

Options
========

.. _tcp_option:

.. autoclass:: flync.model.flync_4_ecu.sockets.TCPOption()
   
.. autoclass:: flync.model.flync_4_ecu.sockets.UDPOption()

Endpoints
==========

.. autoclass:: flync.model.flync_4_ecu.sockets.IPv4AddressEndpoint()
.. autoclass:: flync.model.flync_4_ecu.sockets.IPv6AddressEndpoint()


Deployments
===========

.. autoclass:: flync.model.flync_4_ecu.sockets.DeploymentUnion()
.. autoclass:: flync.model.flync_4_someip.SOMEIPServiceConsumerDeployment()
.. autoclass:: flync.model.flync_4_someip.SOMEIPServiceProviderDeployment()
.. autoclass:: flync.model.flync_4_someip.SOMEIPSDDeployment()