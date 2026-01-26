.. _flync_language:

FLYNC Language
==============

Structure
---------

The repository base structure is organized into three general directories, plus a metadata file for the model:

- **ecus**: configuration for all the network nodes.
- **topology**: description of the interconnections between nodes.
- **general**: Configuration that can be reused across various ecus.
- **flync-metadata.flync.yaml**: the global metadata for the entire **FLYNC** model.

.. warning:: This directory structure must be fully respected for the model to work.


📁 ``ecus/``
^^^^^^^^^^^^
The `ecus` folder contains several subfolders describing all the ECUs in the system. Each ECU subfolder is, at the same time, further divided into several subfolders and a metadata yaml file for details regarding each element:

- 📁 ``controllers/``
- 📁 ``ports/``
- 📁 ``switches/``
- 📁 ``internal_topology/``
- 📁 ``sockets/``
- 📝 ``ecu_metadata.flync.yaml``


📁 ``controllers/``
"""""""""""""""""""
This directory contains the configuration files (`.flync.yaml`) that describe each one of the **Host Controllers** of the device (each controller shall have its own YAML file).

.. attention:: This is a **mandatory** dir for the ECU configuration, since all ECUs need to define (at least) one controller.

📝 ``controller_config.flync.yaml``
+++++++++++++++++++++++++++++

For controller interfaces that have an external PHY, the ``mii_config`` (see :ref:`mii_config`) for that interface must be provided.

For controller interfaces with integrated PHY, no ``mii_config`` is needed.

.. warning:: In any case, the MDI configuration is **never** configured on the controller interface, but on the ECU Ports. See :ref:`ecu_ports` for more details.

.. _ecu_ports:

📁 ``ports/``
"""""""""""""
The Ports directory contains a single file for the configuration of the external physical ports (and PHYs) of the ECUs of the system.

.. attention:: This is a **mandatory** dir for the ECU configuration, since all ECUs need to define (at least) one port.

📝 ``ports_config.flync.yaml``
++++++++++++++++++++++++

In case of a port with an external PHY, we need to include ``mdi_config`` (see :ref:`mdi_config`), and ``mii_config`` (see :ref:`mii_config`). 

📁 ``switches/``
""""""""""""""""
The Switches directory contains the individual configuration files for every switch device that is present in that ECU. These configuration files list key details regarding the following parameters:

- Switch (logical) ports
- VLAN configuration
- Multicast configuration
- TimeSync configuration
- QoS configuration

.. note:: This is a **non-mandatory** dir for the ECU configuration, since not all ECUs have switches.

📝 ``switch_config.flync.yaml``
+++++++++++++++++++++++++

Similar to controller config, each port of switch with an external PHY has an ``mii_config`` (see :ref:`mii_config`), describing the various properties of the MII connected to that port.

For switch ports using an integrated PHY, no ``mii_config`` is needed.

📁 ``internal_topology/``
"""""""""""""""""""""""""
The Topology directory contains all the different internal connections between entities of an ECU (ports, switch ports, controller interfaces, ...) to resolve the internal topology of the component and run validation checks on the model.

.. attention:: This is a **mandatory** dir for the ECU configuration, since all ECUs present (at least) one **ECU port** and one **Controller Interface**.

📝 ``ecu_topology.flync.yaml``
+++++++++++++++++++++++++

In this file all the connections will be listed. Each connection will contain a ``type``, and the two interconnected entities' names.

.. note:: The fields of the connection will be different, depending on the kind of connection (see :ref:`internal_topology` ).


Different ``type`` of internal connections:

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
   |``switch_port_to_switch_port``                   |``switch_port_1``              |``switch_port_2``             |
   +-------------------------------------------------+-------------------------------+-----------------------------+
   |``controller_interface_to_controller_interface`` |``controller_interface_1``     |``controller_interface_2``    |
   +-------------------------------------------------+-------------------------------+-----------------------------+

📁 ``sockets/``
"""""""""""""""""""""""""
This directory contains files that define a group of sockets per VLAN.

.. note::
   It is advisable to keep sockets that provide similar functionality together
   (e.g. all SOME/IP sockets in the same file).

📝 ``socket_someip.yml``
++++++++++++++++++++++++++++++++++++

This file defines the sockets (VLAN ID, address endpoint and port number) and
lists the deployments that use each socket.  Deployments can include:

- **Consumer Service Instance** configuration.
- **Provider Service Instance** configuration.
- **VSM Master/Slave** power‑generator configuration.
- **nPDU** deployments.


📁 ``topology/``
^^^^^^^^^^^^^^^^

This directory contains two files system_topology and multicast_paths that describe the external connections between ECUs of the system (if more than one ECU is specified) and the multicast paths, including the source and sink controllers, respectively.

📝 ``system_topology.yml``
"""""""""""""""""""""""""
This file is used to resolve the system topology and run compatibility validation checks on such links.

All the connections listed in this file shall be of the ``type`` ``ecu_port_to_ecu_port``.

📝 ``multicast_paths.yml``
"""""""""""""""""""""""
This file is used to resolve the multicast paths and validate if all the end point controllers that are a part of a multicast group has a path to receive those messages.

.. note:: It is important that these files are named system_topology.yml and multicast_paths.yml respectively.
.. note:: system_topology.yml is a mandatory file for a system containing more than one ecu.


📁 ``general/``
^^^^^^^^^^^^

This directory contains several sub‑folders and files that describe reusable
configuration for TCP profiles, message catalogues, SOME/IP services and VSM
states.  All of these assets can be imported and used throughout the system.

.. note::
   This is a **non‑mandatory** directory for the ECU configuration.

📁 ``channels/``
"""""""""""""""""""""""""
This directory contains a collection of sub‑folders used to configure the
CAN, LIN, and PDU channels in the system.  Each sub‑folder holds the
YAML files that describe the topology, timing, and signal mapping for a
particular channel type.

.. note::
   The channel definitions are reusable – any ECU can import the
   configuration files from this folder.



📁 ``can/``
+++++++++++++++++++++
This folder contains one file for each unique CAN bus in the system.  
A bus may be a classic **CAN** bus or a **CAN‑FD** bus, and each file lists
the CAN frames that belong to that bus.

.. note::
   The folder **must** be named ``can`` – the model parser expects this exact
   directory name.

📝 ``can_bus.flync.yaml``
~~~~~~~~~~~~~~~~~~~

📁 ``lin/``
++++++++++++++++

.. note:: Not yet a feature.


📁 ``pdu/``
++++++++++++++++

Represents a complete PDU, including its metadata, structure, timing
configuration, mapped signals, and the underlying AUTOSAR communication
properties.

📝 ``pdu1.flync.yaml``
~~~~~~~~~~~~~~~~~~~

📁 ``someip/``
"""""""""""""""""""""""""
This directory contains individual manifest files for all the SOME/IP services that are used in the system, and the list of SOME/IP timings profiles that can be used for a service deployment.
The directory contains a subfolder services describing all the services in the system in individual files.



📁 ``services/``
+++++++++++++++++++
This directory lists the bunch of service interfaces.

📝 ``someip_service.yml``
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~
This file contains following configuration parameters required to create a manifest of a SOME/IP service used in the system:

- Name of the SOME/IP Service
- Unique Service Identifier of the SOME/IP Service
- Optional configuration for the Fields used in the SOME/IP Service
- Optional configuration for the Events used in the SOME/IP Service
- Optional configuration for the Eventgroups used in the SOME/IP Service
- Optional configuration for the Methods used in the SOME/IP Service

.. note:: There will be multiple such manifest files to configure/define all the SOME/IP services used in the system.

📝 ``someip_timings.yml``
++++++++++++++++++++++++++++
This file contains the list of SOME/IP timing profiles that can be imported
and used when deploying a service on an ECU socket.

📝 ``tcp_profiles.yml``
"""""""""""""""""""""""""
This file contains a list of TCP profiles that describes a bunch of TCP options that can be set in a socket. These profiles can be imported in a TCP socket.

📝 ``vsm_states.yml``
"""""""""""""""""""""""""
This file contains a list of global and functional VSM states.  
VSM consumers may listen to one or more of these states.


Schematics
---------------

.. tip:: **Click on images for better visualization**

ECU-related Schematics
^^^^^^^^^^^^^^^^^^^^^^


ECU Schematic
""""""""""""""
.. image:: _static/images/schematics/ecu_schematics.png
   :width: 1500px
   :align: left


Controller Schematic
""""""""""""""""""""
.. image:: _static/images/schematics/controller_schematic.png
   :width: 1700px
   :align: left


ECU Ports Schematic
"""""""""""""""""""
.. image:: _static/images/schematics/ports_schematic.png
   :width: 1700px
   :align: left
   

Switch Schematic
""""""""""""""""
.. image:: _static/images/schematics/switch_schematic.png
   :width: 1700px
   :align: left


Internal Topology Schematic
"""""""""""""""""""""""""""
.. image:: _static/images/schematics/internal_topology_schematic.png
   :width: 1700px
   :align: left


System Topology Schematic
^^^^^^^^^^^^^^^^^^^^^^^^^
.. image:: _static/images/schematics/system_topology_schematic.png
   :width: 1700px
   :align: left


TSN-related Schematics
^^^^^^^^^^^^^^^^^^^^^^

Time Synchronization Schematic
""""""""""""""""""""""""""""""
.. image:: _static/images/schematics/timesync_schematic.png
   :width: 1700px
   :align: left

Quality of Service (QoS) Schematic
""""""""""""""""""""""""""""""""""
.. image:: _static/images/schematics/qos_schematic.png
   :width: 1700px
   :align: left


Security-related Schematics
^^^^^^^^^^^^^^^^^^^^^^^^^^^
.. image:: _static/images/schematics/macsec_schematic.png
   :width: 1700px
   :align: left

SOME/IP and SOME/IP Deployment Schematics
^^^^^^^^^^^^^^^^^^^^^^^^^^^
.. image:: _static/images/schematics/someip_and_someip_deployment.png
   :width: 1700px
   :align: left















