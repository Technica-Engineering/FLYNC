=====================
Introduction to FLYNC
=====================

First Steps
-----------
The new FLYNC format introduces a flexible and extensible repository-based configuration model for your network. In the automotive context, it provides a base definition for the ECUs that compose the network by describing their internal topology, the network features that characterize each one of their components, and the interconnectivity between them.

The structure of the repository allows users to manage and modify device configurations and their topological connections easily. Changes and adaptations of this model are therefore understood as “code changes,” which is a good advantage to combine this solution with continuous integration processes.

This configuration model has been designed to describe different kinds of devices in terms of internal composition. Examples of these include:

- **Switch devices**: Configuration for components that contain a dedicated switch device in the vehicle network.
- **Devices with integrated PHYs/External PHYs**: Configuration for endpoint components that do not switch traffic but have an integrated /external PHY directly connected to an internal host controller.

- **Switches with integrated /External PHYs** Configuration for switces with both external/integrated PHYS
- **Devices with multiple switches and controllers.**
- **Devices with multiple bridged controllers/SoCs.**

Model Structure
---------------
The repository base structure is organized in different general directories:

- **ecus**: configuration for all the network nodes.
- **topology**: description of the interconnections between nodes.
- **someip**: SOME/IP services definition manifest.

FLYNC Model Structure
^^^^^^^^^^^^^^^^^^^^^

.. code-block:: text

    flync_model/
    ├── ecus/
    │   ├── ecu1/
    │   │   ├── controllers/
    │   │   │   └── ecu1_controllerA.yaml
    │   │   ├── ports/
    │   │   │   └── ecu1_ports.yaml
    │   │   ├── qos/
    │   │   │   ├── htb_config.yaml
    │   │   ├── switches/
    │   │   │   └── ecu1_switch.yaml
    │   │   ├── internal_topology/
    │   │   │   └── ecu1_topo.yaml
    │   │   └── info.yaml
    │   ├── ecu2/
    │   │   ├── controllers/
    │   │   │   └── ecu2_controllerA.yaml
    │   │   │   └── ecu2_controllerB.yaml            
    │   │   ├── ports/
    │   │   │   └── ecu2_ports.yaml
    │   │   ├── internal_topology/
    │   │   │   └── ecu2_topo.yaml
    │   │   └── info.yaml
    ├── topology/
    │   ├── system_topology.yaml
    ├── someip/
    │   ├── service1.yaml
    │   ├── service2.yaml
    │   ├── service3.yaml


ECUs
""""

The `ecus` folder contains several subfolders describing all the ECUs in the system. Each ECU subfolder is, at the same time, further divided into several subfolders and a metadata yaml file for details regarding each issue:

- **controllers**
- **ports**
- **switches**
- **internal_topology**
- **someip**

Controllers
~~~~~~~~~~~
This directory contains the configuration files (`.yaml`) that describe each one of the host controllers of the device. For controllers with external PHY, we need to have a MII config.
For controllers with integrated PHY, no miMII configuration is required.
MDI config is also not defined in the controllers, and the properties can be extracted from the port configuration.

Ports
~~~~~

Switches
~~~~~~~~

Internal Topology
~~~~~~~~~~~~~~~~~

SOME/IP
~~~~~~~


Class Schematic
---------------
.. raw:: html

    <div style="width: 100%; max-width: 100%; height: 50%; overflow-x: auto; white-space: nowrap; border: 1px solid #ccc; padding: 10px;">
        <img src="./_static/images/flync_model.svg" style="width: 12000px; height: auto; display: inline-block;" alt="Dependency Diagram">
    </div>


Required
-------------
tbd