FLYNC Language
==============

Structure
---------

The repository base structure is organized in different general directories:

- **ecus**: configuration for all the network nodes.
- **topology**: description of the interconnections between nodes.
- **someip**: SOME/IP services definition manifest.

.. warning:: This directory structure must be fully respected for the model to work.


📁 ``ecus/``
^^^^^^^^^^^^
The `ecus` folder contains several subfolders describing all the ECUs in the system. Each ECU subfolder is, at the same time, further divided into several subfolders and a metadata yaml file for details regarding each element:

- 📁 ``controllers/``
- 📁 ``ports/``
- 📁 ``switches/``
- 📁 ``internal_topology/``
- 📁 ``someip_deployment/``
- 📝 ``info.yaml``


📁 ``controllers/``
"""""""""""""""""""
This directory contains the configuration files (`.yaml`) that describe each one of the **Host Controllers** of the device (each controller shall have its own YAML file).

.. attention:: This is a **mandatory** dir for the ECU configuration, since all ECUs need to define (at least) one controller.

📝 ``controller_config.yaml``
+++++++++++++++++++++++++++++

For controller interfaces that have an external PHY, the ``mii_config`` (see :ref:`mii_config`) for that interface must be provided.

For controller interfaces with integrated PHY, no ``mii_config`` is needed.

.. warning:: In any case, the MDI configuration is **never** configured on the controller interface, but on the ECU Ports. See :ref:`ecu_ports` for more details.

.. _ecu_ports:

📁 ``ports/``
"""""""""""""
The Ports directory contains a single file for the configuration of the external physical ports (and PHYs) of the ECUs of the system.

.. attention:: This is a **mandatory** dir for the ECU configuration, since all ECUs need to define (at least) one port.

📝 ``ports_config.yaml``
++++++++++++++++++++++++

In case of a port with an external PHY, we need to include ``mdi_config`` (see :ref:`mdi_config`), and ``mii_config`` (see :ref:`mii_config`). 

📁 ``switches/``
""""""""""""""""
The Switches directory contains the individual configuration files for every switch device that is present in that ECU. These configuration files list key details regarding the following parameters:

- Switch (logical) ports.
- VLAN configuration
- Multicast configuration
- TimeSync configuration.
- QoS Configuration.

.. note:: This is a **non-mandatory** dir for the ECU configuration, since not all ECUs have switches.

📝 ``switch_config.yaml``
+++++++++++++++++++++++++

Similar to controller config, each port of switch with an external PHY has an ``mii_config`` (see :ref:`mii_config`), describing the various properties of the MII connected to that port.

For switch ports using an integrated PHY, no ``mii_config`` is needed.

📁 ``internal_topology/``
"""""""""""""""""""""""""
The Topology directory contains all the different internal connections between entities of an ECU (ports, switch ports, controller interfaces, ...) to resolve the internal topology of the component and run validation checks on the model.

.. attention:: This is a **mandatory** dir for the ECU configuration, since all ECUs present (at least) one **ECU port** and one **Controller Interface**.

📝 ``ecu_topology.yaml``
+++++++++++++++++++++++++

In this file all the connections will be listed. Each connection will contain a ``type``, and the two interconnected entities' names.

.. note:: The fields of the connection will be different, depending on the kind of connection (see ).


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
   |``switch_port_to_switch_port``                   |``switch_port``                |``switch2_port``             |
   +-------------------------------------------------+-------------------------------+-----------------------------+
   |``controller_interface_to_controller_interface`` |``controller_interface1``      |``controller_interface2``    |
   +-------------------------------------------------+-------------------------------+-----------------------------+

📁 ``someip_deployment/``
"""""""""""""""""""""""""
tbd

📁 ``topology/``
^^^^^^^^^^^^^^^^

This directory contains a single file with all the external connections between ECUs of the system (if more than one ECU is specified). This file is used to resolve the system topology and run compatibility validation checks on such links.

All the connections listed in this file shall be of the ``type`` ``ecu_port_to_ecu_port``.

📁 ``someip/``
^^^^^^^^^^^^^^
tbd

----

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

----


















