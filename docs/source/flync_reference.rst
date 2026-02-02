.. _flync_reference:

================
FLYNC Reference
================

The source is structured in 3 main parts:

.. toctree:: 
   :hidden:
   :caption: this toctree is needed for the sidepanel structure.

   flync_reference/core
   flync_reference/model
   flync_reference/sdk

- :doc:`flync_reference/core`  -   Additional functionalities for the model, such as utils, field annotations and validators.
- :doc:`flync_reference/model`  -   The heart of FLYNC is a pydantic model. Find a comprehensive reference of the model this section.
- :doc:`flync_reference/sdk`  -  Pythonic API for developers to interact with the project modules and integrating FLYNC capabilities into applications.


.. _writing_flync_config:

***********************
Writing a FLYNC config
***********************

Authoring configurations with FLYNC is fully YAML-based using the extension ``.flync.yaml``.

The built-in loaders and validators expect a specific repository structure that we'll explore in this next section. 

.. tip:: Use our templater (#TODO add section) to setup the repo or certain directories & files.


Repository Structure for FLYNC configs
############################################

The root of a FLYNC config repository holds four main parts: System Metadata, Topology, ECUs and a General part.

.. rubric:: Guidelines

- For better usability of any FLYNC configuration, the **📂directories** and **📄files** are expected to follow a certain structure.
- In this section any directory or file with ❗is **mandatory**.
- Certain files should adhere to naming conventions, so make sure to follow the checklists below. ✔ 


System Metadata
****************

The system metadata file defines the system context for the configuration, such as platform, system variant and config release.

.. admonition:: 📄❗ system_metadata.flync.yaml
   :collapsible:

   .. important::

      ✔ The file name **system_metadata** must be respected.

      ✔ The file is placed in the root of the config repo.


.. seealso:: 

   :ref:`SystemMetadata <system_meta>`

Topology
********

This directory describes the interconnections between nodes of the system. 

.. admonition:: 📂 topology
   :collapsible: 

   .. code-block::

      │
      ├── 📄 multicast_paths.flync.yaml
      └── 📄(❗) system_topology.flync.yaml

   .. important::

      ✔ The file names **system_topology** and **multicast_paths** must be respected.

      ✔ The files are placed in a directory named **topology** .

      ✔  A system_topology must be defined, if there is more than one ECU in the system.

.. seealso:: 

   :ref:`System Topology <topology>`

📄 ``system_topology.flync.yaml``
==================================

In system_topology the external connections between ECUs of the system are described (if more than one ECU is specified).


📄 ``multicast_paths.flync.yaml``
==================================

In multicast_paths as the name suggests, any mulitcast addresses of the system are specified, including the source and sink controllers, respectively.


ECUs
****

The ecus directory contains several sub-directories describing all the ECUs in the system and their configuration.
This includes controllers of the ECU, Port configuration, switches and sockets. 
All components inside the ECU are then described in an internal_topology where the structure inside an ECU is described.

.. admonition:: 📂❗ ecus
   :collapsible: 

   .. code-block::   

      │ 
      ├── 📂 ecu_1_name
      │   |
      │   ├── 📄❗ ports.flync.yaml
      │   ├── 📄❗ topology.flync.yaml
      │   ├── 📄❗ ecu_metadata.flync.yaml
      │   |
      │   ├── 📂❗ controllers
      │   │   ├── 📄❗ ecu_1_controller_1.flync.yaml
      │   │   ├── 📄❗ ecu_1_controller_n.flync.yaml
      │   │   └── 📄 ...
      │   |
      │   ├── 📂 sockets
      │   │   ├── 📄 socket_someip.flync.yaml
      │   │   └── 📄 ...
      │   |
      │   └── 📂 switches
      │       ├── 📄 switch1.flync.yaml
      │       └── 📄 switch2.flync.yaml
      │ 
      └── 📂 ecu_n_name
         └── ...

   .. important::

      ✔ The directory names ``ecus/``, ``controllers/``, ``sockets/`` and ``switches/`` must be respected.

      ✔ The file names ``ports``, ``topology`` and ``ecu_metadata`` must be respected. 
      All others are suggested.


.. seealso:: 

   Explore the :ref:`ECU Config <ecu>` further.



📄 ``ports.flync.yaml``
=======================

The external physical ports (and PHYs) of the ECUs of the system are configured in one dedicated file.
For an ECU config, this file is **mandatory** since all ECUs need to define (at least) one port.

.. seealso:: 

   :ref:`ECU Ports Config <ecu_ports>`


📄 ``topology.flync.yaml``
==========================
This file contains all the different internal connections between entities of an ECU (ports, switch ports, controller interfaces, ...) to resolve the internal topology of the component and run validation checks on the model.
This is a **mandatory** file for the ECU configuration, since all ECUs present (at least) one ECU port and one Controller Interface.

.. seealso:: 

   :ref:`internal_topology`

📄 ``ecu_metadata.flync.yaml``
===========================

The system-level identification of an ECU with optional hardware and software descriptions is defined in the metadata file.
This is a **mandatory** file for the ECU configuration.

.. seealso:: 

   :ref:`ECUMetadata <ecu_meta>`

📁 ``controllers/``
=======================
This directory contains the configuration files that describe each one of the host controllers of the device. 
Each controller shall have its own YAML file.
This is a **mandatory** dir for the ECU configuration, since all ECUs need to define (at least) one controller.

.. seealso:: 

   :ref:`Controller Config <controller>` 


📁 ``sockets/``
=======================

This directory contains files that define a group of sockets per VLAN.
Each file defines the sockets (VLAN ID, address endpoint and port number) and
lists the deployments that use each socket. 

It is advisable to keep sockets that provide similar functionality together
(e.g. all SOME/IP sockets in the same file).

.. seealso:: 

   :ref:`Socket Config <socket>`


📁 ``switches/``
=======================
The switches directory contains the individual configuration files for every ethernet switch that is present in that ECU. 
This is a **non-mandatory** directory for the ECU configuration, since not all ECUs have switches.

A switch configuration contains key details regarding the following parameters:

- switch (logical) ports
- VLAN configuration
- multicast configuration
- TimeSync configuration
- QoS configuration

.. seealso:: 

   :ref:`Switch Config <switch>`

General
*******

This directory contains several sub-directories and files that describe assets and configurations for the whole system, such as TCP profiles or SOME/IP services.
This is a **non-mandatory** directory for the FLYNC configuration.

.. admonition:: 📂 general
   :collapsible: 

   .. code-block::
      
      │
      ├── 📄 tcp_profiles.flync.yaml
      │ 
      └── 📂 someip
         |
         ├── 📂 services
         │   ├── 📄 ets.flync.yaml
         │   └── 📄 ...
         |
         └── 📄 someip_timings.flync.yaml

   .. important::

      ✔ If this directory is added, namings of sub-directories must be respected.

.. seealso:: 

   :ref:`General Config <general>`

📄 ``tcp_profiles.flync.yaml``
================================

This file contains a list of TCP profiles that describes a bunch of TCP options that can be set in a socket. These profiles can be imported in a TCP socket.

.. seealso:: 

   :ref:`TCPOptions <tcp_option>`


📁 ``someip/``
=======================

This directory contains any SOME/IP configuration such as service description or timings profiles.

This is a **non-mandatory** directory for the FLYNC configuration.

.. seealso:: 

   :ref:`SOME/IP Config <someip>`


📄 ``sd_timings.flync.yaml``
-----------------------------

This file contains the list of SOME/IP-SD timing profiles that can be imported
and used when deploying a service on an ECU socket.

📁 ``services/``
-----------------

All the SOME/IP services used in the system are configured in this directory. 
Each file contains following configuration parameters required to create a manifest of a SOME/IP service used in the system:

- Name of the SOME/IP Service
- Unique Service Identifier of the SOME/IP Service
- Optional configuration for the Fields used in the SOME/IP Service
- Optional configuration for the Events used in the SOME/IP Service
- Optional configuration for the Eventgroups used in the SOME/IP Service
- Optional configuration for the Methods used in the SOME/IP Service

.. seealso:: 

   :ref:`ServiceInterface <someip_serviceinterface>`


****************************
Validate your configuration
****************************

After writing your FLYNC config you can use the built-in loader of the SDK for validating and using the config. 

... #TODO instructions on loading

.. seealso::

   For further ressources on the FLYNC loader, go to :ref:`flync_loader`.

