FLYNC Language
==============

The repository base structure is organized in different general directories:

- **ecus**: configuration for all the network nodes.
- **topology**: description of the interconnections between nodes.
- **someip**: SOME/IP services definition manifest.

.. warning:: This directory structure must be fully respected for the model work.

.. code-block:: none

    flync_model/
    ├── ecus/
    │   ├── ecu1/
    │   │   ├── controllers/
    │   │   │   └── ecu1_controllerA.yaml
    │   │   │   └── ecu1_controllerB.yaml   
    │   │   ├── ports/
    │   │   │   └── ecu1_ports.yaml
    │   │   ├── switches/
    │   │   │   └── ecu1_switch.yaml
    │   │   │   └── ecu1_switch2.yaml
    │   │   ├── internal_topology/
    │   │   │   └── ecu1_topo.yaml
    │   │   ├── someip/
    │   │   │   └── service1deployment.yaml
    │   ├── ecu2/
    │   │   ├── controllers/
    │   │   │   └── ecu2_controllerA.yaml
    │   │   │   └── ecu2_controllerB.yaml            
    │   │   ├── ports/
    │   │   │   └── ecu2_ports.yaml
    │   │   ├── internal_topology/
    │   │   │   └── ecu2_topo.yaml
    ├── topology/
    │   ├── system_topology.yaml
    ├── someip/
    │   ├── service1.yaml
    │   ├── service2.yaml
    │   ├── service3.yaml

----

📁 ``ecus/``
------------
The `ecus` folder contains several subfolders describing all the ECUs in the system. Each ECU subfolder is, at the same time, further divided into several subfolders and a metadata yaml file for details regarding each issue:

- **controllers**
- **ports**
- **switches**
- **internal_topology**
- **someip**

📁 ``controllers/``
^^^^^^^^^^^^^^^^^^^
This directory contains the configuration files (`.yaml`) that describe each one of the **Host Controllers** of the device. 

.. note:: For controllers with external PHY, we need to have a MII config.
For controllers with integrated PHY, no MII configuration is required.
MDI config is also not defined in the controllers, and the properties can be extracted from the port configuration.

📁 ``ports/``
^^^^^^^^^^^^^

The Ports directory contains a single file for the configuration of the external physical ports (and PHYs) of the ECUs of the system.
The ECU port can be connected to a switch or an end point controller using an external PHY or directly to an integrated phy in a switch/controller.
In case of an external phy, we need to include mdi_config (media dependent interface), and mii config(media_independent interface). 

📁 ``switches/``
^^^^^^^^^^^^^^^^
The Switches directory contains the individual configuration files for every switch device that is present in that ECU. These configuration files list key details regarding the following parameters:

External Ports
Internal Ports
VLAN configuration
Multicast configuration

Similar to controller config, each port of switch with an external PHY has an mii config, describing the various properties of the mii connected to that port.

📁 ``internal_topology/``
^^^^^^^^^^^^^^^^^^^^^^^^^
The Topology directory contains details about the connections within an ECU (internal).

📁 ``someip_deployment/``
^^^^^^^^^^^^^^^^^^^^^^^^^
tbd

📁 ``topology/``
----------------

📁 ``someip/``
--------------

Class Schematic
---------------
.. raw:: html

    <div style="width: 100%; max-width: 100%; height: 50%; overflow-x: auto; white-space: nowrap; border: 1px solid #ccc; padding: 10px;">
        <img src="./_static/images/flync_model.svg" style="width: 12000px; height: auto; display: inline-block;" alt="Dependency Diagram">
    </div>