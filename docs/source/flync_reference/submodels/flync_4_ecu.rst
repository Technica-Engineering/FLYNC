.. _ecu:

###########
flync_4_ecu
###########

ECU Config
##########


.. admonition:: Expand for Schematic
   :collapsible: closed

   .. mermaid:: ../../_static/mermaid/ecu.mmd

.. autoclass:: flync.model.flync_4_ecu.ecu.ECU()


.. _ecu_ports:

ECU Ports Config
#################


.. admonition:: Expand for Schematic
   :collapsible: closed

   .. mermaid:: ../../_static/mermaid/ecu_port.mmd

.. autoclass:: flync.model.flync_4_ecu.port.ECUPort()
.. autoclass:: flync.model.flync_4_ecu.port.Transceiver()


.. _ethernet_ports:

Ethernet Ports
==============

.. admonition:: Expand for a YAML example - 📄 ``ports/ethernet_ports.flync.yaml``
   :collapsible: closed

   .. note::
      The external Ethernet ports (and PHYs) of the ECUs of the system are configured in one dedicated file.
      The file is required for an ECU that declares Ethernet ports or a switch. A CAN/LIN/FlexRay/J1939-only ECU
      needs no Ethernet ports and has no ``ports/ethernet_ports.flync.yaml``.

   .. literalinclude:: ../../_static/flync_example/ecus/high_performance_compute/ports/ethernet_ports.flync.yaml
      :language: yaml


.. hint::

   In case of a port with an external PHY, we need to include ``mdi_config`` (see :ref:`mdi_config`), and ``mii_config`` (see :ref:`mii_config`).

.. autoclass:: flync.model.flync_4_ecu.ethernet_port.EthernetPort()


.. _can_ports:

CAN Ports
=========

.. note::
   Optional file ``ports/can_ports.flync.yaml``. Each CAN interface runs on a CAN port, connected to it in the ECU's ``topology.flync.yaml``;
   the :ref:`bus_wiring` puts the port on its bus.

.. autoclass:: flync.model.flync_4_ecu.can_port.CANPort()
.. autoclass:: flync.model.flync_4_ecu.can_port.CANTransceiver()
.. autoclass:: flync.model.flync_4_ecu.can_port.CANFDTransceiver()


.. _lin_ports:

LIN Ports
=========

.. note::
   Optional file ``ports/lin_ports.flync.yaml``. Each LIN interface runs on a LIN port, connected to it in the ECU's ``topology.flync.yaml``;
   the :ref:`bus_wiring` puts the port on its bus.

.. autoclass:: flync.model.flync_4_ecu.lin_port.LINPort()
.. autoclass:: flync.model.flync_4_ecu.lin_port.LINTransceiver()


.. _flexray_ports:

FlexRay Ports
=============

.. note::
   Optional file ``ports/flexray_ports.flync.yaml``. A FlexRay port is one channel (``A`` or ``B``) of a FlexRay controller with its bus
   driver. A FlexRay interface runs on one port per channel it uses, each connected to it in the ECU's ``topology.flync.yaml``; the
   :ref:`bus_wiring` puts the ports on their cluster.

.. admonition:: Expand for a YAML example - 📄 ``ecus/engine_ecu/ports/flexray_ports.flync.yaml``
   :collapsible: closed

   .. literalinclude:: ../../../../examples/flync_example/ecus/engine_ecu/ports/flexray_ports.flync.yaml
      :language: yaml

.. autoclass:: flync.model.flync_4_ecu.flexray_port.FlexRayPort()
.. autoclass:: flync.model.flync_4_ecu.flexray_port.FlexRayTransceiver()


.. _controller:

Controller Config
##################

.. admonition:: Expand for Schematic
   :collapsible: closed

   .. mermaid:: ../../_static/mermaid/controller.mmd

.. note::
   All controllers of an ECU are configured in the respective directory inside 📁 ``controllers/``.
   This is a **mandatory** dir for the ECU configuration, since all ECUs need to define (at least) one controller.

.. autoclass:: flync.model.flync_4_ecu.Controller()



Ethernet Interfaces
=====================

.. admonition:: Expand for a YAML example - 📄 ``interface_config.flync.yaml``
   :collapsible: closed

   .. note::
      The configuration of a controller interface is defined in one file per Controller.

   .. literalinclude:: ../../_static/flync_example/ecus/high_performance_compute/controllers/hpc_controller1/ethernet_interfaces/hpc_c1_iface1/interface_config.flync.yaml
      :language: yaml


.. hint::
   For controller interfaces that have an external PHY, the ``mii_config`` (see :ref:`mii_config`) for that interface must be provided.
   For controller interfaces with integrated PHY, no ``mii_config`` is needed.

.. warning::
   In any case, the MDI configuration is **never** configured on the controller interface, but on the ECU Ports. See :ref:`ecu_ports` for more details.


.. autoclass:: flync.model.flync_4_ecu.controller.EthernetInterface()
.. autoclass:: flync.model.flync_4_ecu.controller.ControllerInterface()
.. autoclass:: flync.model.flync_4_ecu.controller.VirtualControllerInterface()

CAN Interfaces
==============

.. note::
   CAN interfaces are optional per controller (a controller must declare at least one interface of any kind).
   An ECU with only CAN/LIN/FlexRay/J1939 interfaces needs no Ethernet ports. An interface's bus is the one its port is wired to
   (see :ref:`bus_wiring`).

.. autoclass:: flync.model.flync_4_ecu.can_interface.CANInterface()
.. autoclass:: flync.model.flync_4_ecu.can_interface.CANFrameRef()

J1939 over CAN
==============

.. note::
   J1939 rides on a regular :class:`~flync.model.flync_4_ecu.can_interface.CANInterface`: a CAN interface
   participates in J1939 on its bus when it declares a 64-bit ``j1939_name`` (used for address claiming) and/or a
   source ``address`` (0-253; 254 NULL and 255 GLOBAL are reserved). A controller may be modeled with only J1939
   CAN interfaces and still satisfy the "at least one interface" requirement. J1939 frames live on a
   :ref:`CAN bus <can_bus>` and are of type :class:`~flync.model.flync_4_signal.J1939Frame`; a bus reached by a
   J1939-capable CAN interface may only carry ``J1939Frame`` frames.

LIN Interfaces
==============

.. note::
   A controller acts as either a LIN master or a LIN slave on a given bus. Exactly one master is required per LIN
   bus (see :ref:`bus_topology`).

.. autoclass:: flync.model.flync_4_ecu.lin_interface.LINMasterInterface()
.. autoclass:: flync.model.flync_4_ecu.lin_interface.LINSlaveInterface()
.. autoclass:: flync.model.flync_4_ecu.lin_interface.LINFrameRef()

FlexRay Interfaces
==================

.. note::
   A FlexRay interface runs on one :ref:`FlexRay port <flexray_ports>` per channel; its cluster follows from the
   :ref:`bus_wiring` (see :ref:`flexray_model`). Its ``sender_frames`` and ``receiver_frames`` reference schedule
   placements (slot, cycles, and channel), not frame names.

.. admonition:: Expand for a YAML example - 📄 ``ecus/engine_ecu/controllers/engine_ecu_controller1/flexray_interfaces/powertrain_flexray_interface.flync.yaml``
   :collapsible: closed

   .. literalinclude:: ../../../../examples/flync_example/ecus/engine_ecu/controllers/engine_ecu_controller1/flexray_interfaces/powertrain_flexray_interface.flync.yaml
      :language: yaml

.. autoclass:: flync.model.flync_4_ecu.flexray_interface.FlexRayInterface()
.. autoclass:: flync.model.flync_4_ecu.flexray_interface.FlexRayFrameRef()

Compute Nodes
=============

.. admonition:: Expand for a YAML example - 📁 ``compute_nodes/``
   :collapsible: closed

   .. note::
      A compute node is defined in one subfolder per node under 📁 ``compute_nodes/``. It may declare its
      own virtual Ethernet interfaces, nest further compute nodes, and define virtual switches of its own.

   .. literalinclude:: ../../_static/flync_example/ecus/eth_ecu/controllers/eth_ecu_controller1/compute_nodes/eth_ecu_node1/ethernet_interfaces/eth_ecu_node1_eth0/interface_config.flync.yaml
      :language: yaml

.. autoclass:: flync.model.flync_4_ecu.compute_node.ComputeNode()

.. note::
   A compute node's ``virtual_switches`` reuse the same :class:`~flync.model.flync_4_ecu.switch.Switch` /
   :class:`~flync.model.flync_4_ecu.switch.SwitchPort` model documented in :ref:`switch`.


.. _socket:

Socket Config
=============

.. admonition:: Expand for Schematic
   :collapsible: closed

   .. mermaid:: ../../_static/mermaid/socket.mmd


.. admonition:: Expand for a YAML example - 📁 ``sockets/``
   :collapsible: closed

   .. note::
      This directory contains files that define a group of sockets per VLAN for a specific ethernet interface.
      Each file defines the sockets (VLAN ID, address endpoint and port number) and
      lists the deployments that use each socket.

      It is advisable to keep sockets that provide similar functionality together
      (e.g. all SOME/IP sockets in the same file).

   .. literalinclude:: ../../_static/flync_example/ecus/high_performance_compute/controllers/hpc_controller1/ethernet_interfaces/hpc_c1_iface1/sockets/socket_someip.flync.yaml

.. autoclass:: flync.model.flync_4_ecu.socket_container.SocketContainer()
.. autoclass:: flync.model.flync_4_ecu.sockets.Socket()
.. autoclass:: flync.model.flync_4_ecu.sockets.SocketUDP()
.. autoclass:: flync.model.flync_4_ecu.sockets.SocketTCP()


Endpoints
---------

.. autoclass:: flync.model.flync_4_ecu.sockets.IPv4AddressEndpoint()
.. autoclass:: flync.model.flync_4_ecu.sockets.IPv6AddressEndpoint()


Deployments
-------------

.. autoclass:: flync.model.flync_4_ecu.sockets.DeploymentUnion()



.. _switch:

Switch Config
##############

.. admonition:: Expand for Schematic
   :collapsible: closed

   .. mermaid:: ../../_static/mermaid/switch.mmd


.. admonition:: Expand for a YAML example - 📁 ``switches/``
   :collapsible: closed

   .. note::
      The switches directory contains the individual configuration files for every ethernet switch that is present in that ECU.
      This is a **non-mandatory** directory for the ECU configuration, since not all ECUs have switches.

   .. literalinclude:: ../../_static/flync_example/ecus/high_performance_compute/switches/hpc_switch1/switch.flync.yaml
      :language: yaml

.. hint::

   A switch configuration contains key details regarding the following parameters:

   - switch (logical) ports
   - VLAN configuration
   - multicast configuration
   - TimeSync configuration
   - QoS configuration

.. hint::

   Similar to controller config, each port of switch with an external PHY has an ``mii_config`` (see :ref:`mii_config`),
   describing the various properties of the MII connected to that port.
   For switch ports using an integrated PHY, no ``mii_config`` is needed.

.. note::

   Each switch folder holds a 📄 ``switch.flync.yaml`` file (the :class:`SwitchConfig` — ports, VLANs, TCAM
   rules, dynamic address aging) and, optionally, a 📁 ``switch_host_controller/`` sub-folder. That sub-folder
   is a regular :ref:`controller` (name, ethernet interfaces, virtual interfaces, ...) and models the switch's
   own host controller — the CPU that manages the switch via its CPU port. Because it is a full
   :class:`~flync.model.flync_4_ecu.controller.Controller`, its interfaces are linked to the switch's CPU port
   through a :class:`~flync.model.flync_4_ecu.internal_topology.SwitchPortToHostControllerInterface` connection
   in the ECU's internal topology.

.. autoclass:: flync.model.flync_4_ecu.switch.Switch()
.. autoclass:: flync.model.flync_4_ecu.switch.SwitchConfig()
.. autoclass:: flync.model.flync_4_ecu.switch.SwitchPort()
.. autoclass:: flync.model.flync_4_ecu.switch.VLANEntry()

.. _port_extender:

Port Extender
=============

.. admonition:: Expand for Schematic
   :collapsible: closed

   .. mermaid:: ../../_static/mermaid/port_extender.mmd

.. note::

   A port extender is a chip that adds ports to its controlling switch and makes no forwarding decisions. Its ports are ordinary
   entries of ``ports`` in 📄 ``switch.flync.yaml``; the extender, declared under ``port_extenders`` in the same file, lists them by name.

.. admonition:: Expand for a YAML example - 📄 ``switch.flync.yaml``
   :collapsible: closed

   .. code-block:: yaml

      port_extenders:
        - name: z2_pe1
          uplink:
            type: tagged
            switch_port: z2_s1_p3
            tag: {format: proprietary}
            mii_config: {type: xfi, mode: phy}
          ports: [z2_pe1_p1, z2_pe1_p2]

.. hint::

   The uplink is an ordinary xMII link: ``mode: mac`` on the switch's uplink port, ``mode: phy`` on the extender. A ``tagged`` uplink
   uses a single-port xMII, a ``channelized`` one a multi-port :class:`~flync.model.flync_4_ecu.mii.USXGMII` or
   :class:`~flync.model.flync_4_ecu.mii.USGMII` lane.

.. autoclass:: flync.model.flync_4_ecu.port_extender.PortExtender()
.. autoclass:: flync.model.flync_4_ecu.port_extender.TaggedUplink()
.. autoclass:: flync.model.flync_4_ecu.port_extender.ChannelizedUplink()
.. autoclass:: flync.model.flync_4_ecu.port_extender.PortExtenderTag()

TCAM
=====

.. autoclass:: flync.model.flync_4_ecu.switch.TCAMRule()
.. autoclass:: flync.model.flync_4_ecu.switch.FrameMask()

Actions
-------

.. autoclass:: flync.model.flync_4_ecu.switch.Drop()
.. autoclass:: flync.model.flync_4_ecu.switch.Mirror()
.. autoclass:: flync.model.flync_4_ecu.switch.ForceEgress()
.. autoclass:: flync.model.flync_4_ecu.switch.VLANOverwrite()
.. autoclass:: flync.model.flync_4_ecu.switch.RemoveVLAN()



.. _router:

Router Config
#############

.. autoclass:: flync.model.flync_4_ecu.router.RouteEntry()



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

.. note::
   The MII types live in :mod:`flync.model.flync_4_ecu.mii`. An MII is also used without a PHY (switch-to-switch,
   switch-to-SoC, switch-to-port-extender).

.. autoclass:: flync.model.flync_4_ecu.mii.MII()
.. autoclass:: flync.model.flync_4_ecu.mii.RMII()
.. autoclass:: flync.model.flync_4_ecu.mii.SGMII()
.. autoclass:: flync.model.flync_4_ecu.mii.RGMII()
.. autoclass:: flync.model.flync_4_ecu.mii.XFI()

Multi-port MII (USXGMII / USGMII / QSGMII)
===========================================

.. hint::
   One serial MII link can carry several logical ports, for example the uplink of a port extender. The port that holds the
   ``mii_config`` occupies one channel itself (``mii_subport_id``, default 0). The other ports set ``mii_subport_of`` (the port carrying
   the link) and ``mii_subport_id`` instead of their own ``mii_config``. Each listed channel is occupied by exactly one port. The
   single-port variants are the one-channel case of the same model.

.. autoclass:: flync.model.flync_4_ecu.mii.USXGMII()
.. autoclass:: flync.model.flync_4_ecu.mii.USXGMIIChannel()
.. autoclass:: flync.model.flync_4_ecu.mii.USGMII()
.. autoclass:: flync.model.flync_4_ecu.mii.USGMIIChannel()
.. autoclass:: flync.model.flync_4_ecu.mii.QSGMII()
.. autoclass:: flync.model.flync_4_ecu.mii.QSGMIIChannel()

.. _internal_topology:

ECU Internal Topology
######################

.. admonition:: Expand for Schematic
   :collapsible: closed

   .. mermaid:: ../../_static/mermaid/ecu_topology.mmd

.. admonition:: Expand for a YAML example - 📄 ``topology.flync.yaml``
   :collapsible: closed

   .. note::
      This file contains all the different internal connections between entities of an ECU (ports, switch ports, controller interfaces, ...) to resolve the internal topology of the component and run validation checks on the model.
      It is required only when the ECU has internal connections. When the file is absent, the internal topology
      defaults to one without connections. A CAN/LIN/FlexRay/J1939-only ECU needs no ``topology.flync.yaml``.

   .. literalinclude:: ../../_static/flync_example/ecus/high_performance_compute/topology.flync.yaml


Internal Connection
===================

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
   |``switch_port_to_host_controller_interface``     |``switch_port``                |``host_controller_interface``|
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
.. autoclass:: flync.model.flync_4_ecu.internal_topology.SwitchPortToHostControllerInterface()
.. autoclass:: flync.model.flync_4_ecu.internal_topology.SwitchPortToSwitchPort()
.. autoclass:: flync.model.flync_4_ecu.internal_topology.ControllerInterfaceToControllerInterface()



.. _mac_multicast_endpoints:

MAC Multicast Endpoints
#######################

.. admonition:: Expand for Schematic
   :collapsible: closed

   .. mermaid:: ../../_static/mermaid/mac_multicast_endpoint.mmd


.. admonition:: Expand for a YAML example - 📄 ``mac_multicast_endpoints.flync.yaml``
   :collapsible: closed

   .. note::
      This file contains defines Endpoints of the ECU for transmitted MAC multicast addresses.

   .. literalinclude:: ../../_static/flync_example/ecus/zonal_platform1/mac_multicast_endpoints.flync.yaml


.. autoclass:: flync.model.flync_4_ecu.mac_multicast_endpoint.MACMulticastEndpoints()
.. autoclass:: flync.model.flync_4_ecu.mac_multicast_endpoint.MACEndpointUnion()
.. autoclass:: flync.model.flync_4_ecu.mac_multicast_endpoint.MACMulticastEndpoint()
.. autoclass:: flync.model.flync_4_ecu.mac_multicast_endpoint.AVTPMulticastEndpoint()



.. _ecu_multicast:

Multicast Group Memberships
############################

.. hint::
   Multicast group memberships of an ECU are computed from several locations of a FLYNC Config.
   They are stored as a list in the field `multicast_groups` of an ECU.
   Mind that these multicast groups are not part of any YAML config, but are accessible fields in a FLYNC workspace.

.. grid::

   .. grid-item-card:: Receiving Nodes

      **Receiving nodes** are listed in the multicast group membership with the mode "rx".

      These entries are computed from:

      - MAC, IPv4 or IPv6 addresses in the field `multicast` of a :class:`~flync.model.flync_4_ecu.controller.VirtualControllerInterface`,
      - IPv6 addresses of a :class:`~flync.model.flync_4_ecu.controller.VirtualControllerInterface`
        as solicited-node multicast addresses.

   .. grid-item-card:: Sending Nodes

      **Sender nodes** are listed in the multicast group membership with the mode "tx".

      These entries are computed from:

      - IPv4 or IPv6 addresses in the field `multicast_tx` of a :class:`~flync.model.flync_4_ecu.sockets.Socket`,
      - MAC addresses in the field `multicast_tx` of a :class:`~flync.model.flync_4_ecu.mac_multicast_endpoint.MACMulticastEndpoint`,
      - IPv6 solicited-node multicast addresses per VLAN.


.. autoclass:: flync.model.flync_4_ecu.multicast_groups.MulticastGroupMembership()
