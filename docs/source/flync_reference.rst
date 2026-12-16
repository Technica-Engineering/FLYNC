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
- :doc:`flync_reference/model`  -   The heart of FLYNC is a pydantic model. Find a comprehensive reference of the model in this section.
- :doc:`flync_reference/sdk`  -  Pythonic API for developers to interact with the project modules and integrating FLYNC capabilities into applications.
- :doc:`model_change_history`  -  How the model and public API changed between releases, and what to update when updating a project.


.. _writing_flync_config:

***********************
Writing a FLYNC config
***********************

Authoring configurations with FLYNC is fully YAML-based using the extension ``.flync.yaml``.

The built-in loaders and validators expect a specific repository structure that we'll explore in this next section.


Repository Structure for FLYNC configs
############################################

The root of a FLYNC config repository contains several parts that are described in the subchapters of this section.

.. rubric:: Guidelines

- For better usability of any FLYNC configuration, the **📂directories**, and **📄files** are expected to follow a certain structure.
- In this section any directory or file with ❗is **mandatory**.
- Certain files should adhere to naming conventions, so make sure to follow the checklists below. ✔


System Metadata
****************

The system metadata file defines the system context for the configuration, such as platform, system variant, and config release.

.. code-block::

   📄❗ system_metadata.flync.yaml

.. important::

   ✔ The file name **system_metadata** must be respected.

   ✔ The file is placed in the root of the config repo.


.. seealso::

   :ref:`SystemMetadata <system_meta>`

Topology
********

This directory describes the interconnections between nodes of the system.

.. code-block::

   📂 topology
   │
   ├── 📄 ethernet_topology.flync.yaml
   ├── 📄 can_topology.flync.yaml
   ├── 📄 lin_topology.flync.yaml
   ├── 📄 flexray_topology.flync.yaml
   └── 📄 power_planes.flync.yaml

.. important::

   ✔ The file names **ethernet_topology**, **can_topology**, **lin_topology**, **flexray_topology**, and **power_planes** must be respected.

   ✔ The files are placed in a directory named **topology** .

   ✔  An ethernet_topology must be defined, if there is more than one ECU in the system.

   ✔  can_topology, lin_topology, and flexray_topology are optional and put the CAN, LIN, and FlexRay ports on their
      buses and clusters.

   ✔  power_planes is optional and defines the supply planes of the vehicle (see :ref:`flync_4_power`).

.. seealso::

   :ref:`Topology <topology>`


ECUs
****

The ecus directory contains several sub-directories describing all the ECUs in the system and their configuration.
This includes controllers of the ECU, port configuration, switches, and internal topology.
When an ECU has internal connections, they are described in its internal topology.

.. code-block::

   📂❗ ecus
   │
   ├── 📂 ecu_1_name
   │   |
   │   ├── 📂 ports
   │   │   ├── 📄 ethernet_ports.flync.yaml
   │   │   ├── 📄 can_ports.flync.yaml
   │   │   ├── 📄 lin_ports.flync.yaml
   │   │   └── 📄 flexray_ports.flync.yaml
   │   ├── 📄 topology.flync.yaml
   │   ├── 📄❗ ecu_metadata.flync.yaml
   │   ├── 📄   state_memberships.flync.yaml
   │   ├── 📄   mac_multicast_endpoints.flync.yaml
   │   ├── 📄   power.flync.yaml
   │   |
   │   ├── 📂❗ controllers
   │   │   └── ... (see next section)
   │   |
   │   └── 📂 switches
   │       ├── 📄 switch1.flync.yaml
   │       └── 📄 switch2.flync.yaml
   │
   └── 📂 ecu_n_name
      └── ...

.. important::

   ✔ The directory names must be respected: ``ecus/``, ``ports/``, ``controllers/``, and ``switches/``

   ✔ The reserved file names ``ecu_metadata``, ``ethernet_ports``, ``can_ports``, ``lin_ports``, ``flexray_ports``, ``topology``, ``state_memberships``, and
      ``mac_multicast_endpoints`` must be respected when the file is present. All others are suggested.

   ✔ Only ``ecu_metadata.flync.yaml`` and ``controllers/`` are required for every ECU. ``ports/ethernet_ports.flync.yaml``
      is required when the ECU has Ethernet ports or a switch, and ``topology.flync.yaml`` when the ECU has
      internal connections. A CAN/LIN/FlexRay/J1939-only ECU has neither; see
      ``examples/flync_example/ecus/can_node_1``.


.. seealso::

   Explore the whole ECU config further:

   - :ref:`ECU Config <ecu>`
   - :ref:`ECU Ports Config <ecu_ports>`
   - :ref:`Switch Config <switch>`
   - :ref:`MAC Multicast Endpoints <mac_multicast_endpoints>`
   - :ref:`internal_topology`
   - :ref:`ECU Metadata <ecu_meta>`
   - :ref:`Power and wake-up <flync_4_power>`

.. _controller_config_reference:

ECUs - Controllers
==================

Each controller of an ECU is represented as a **directory**.

Ethernet interfaces are grouped in the sub-directory ``ethernet_interfaces/``, where each interface is its own named directory.
The ``ethernet_interfaces/`` directory is only required when the controller uses Ethernet communication.
A controller must declare **at least one interface of any type**: Ethernet, CAN (``can_interfaces/``), LIN (``lin_interfaces/``), or FlexRay (``flexray_interfaces/``).
One interface directory consists of:
- an interface configuration
- optionally a ``sockets/`` directory for socket deployments.

.. code-block::

   📂❗ ecus
   │
   └── 📂 ecu_1_name
       |
       ├── 📂❗ controllers
       │   |
       │   ├── 📂❗ ecu_1_controller_1
       |   │   |
       │   │   ├── 📄❗ controller_metadata.flync.yaml
       |   │   |
       │   │   └── 📂 ethernet_interfaces
       |   │       |
       │   │       ├── 📂 interface_1_name
       │   │       │   ├── 📄❗ interface_config.flync.yaml
       |   │       |   |
       │   │       │   └── 📂   sockets
       │   │       │       ├── 📄 socket_someip.flync.yaml
       │   │       │       └── 📄 ...
       |   │       |
       │   │       └── 📂 interface_n_name
       │   │           └── ...
       |   │
       │   └── 📂 ecu_1_controller_n
       │       └── ...
       |
       └── ... (see section above for other ECU config)


.. important::

   ✔ The directory names must be respected: ``controllers/``, ``ethernet_interfaces/``, ``sockets/``.

   ✔ The file names must be respected: ``controller_metadata`` and ``interface_config``.
      All others are suggested.

   ✔ Each controller is a **directory**, not a file. The directory name is used as the controller name.

   ✔ Each ethernet interface is a **directory** inside ``ethernet_interfaces/``. The directory name is used as the interface name.

   ✔ Sockets are defined **per ethernet interface** inside the ``sockets/`` sub-directory of that interface.


.. seealso::

   Explore the whole Controller config further:

   - :ref:`Controller Config <controller>`
   - :ref:`Sockets <socket>`


.. _communication_ref:

Communication
*************

This directory contains several sub-directories and files that describe assets and configurations for communication protocols, such as CAN, LIN, FlexRay, PDU, and SOME/IP.
This is a **non-mandatory** directory for the FLYNC configuration.
Omit the corresponding sub-folder entirely when the system does not use that channel type.

.. code-block::

   📂 communication
   │
   ├── 📄 tcp_profiles.flync.yaml
   │
   ├── 📂 channels
   |  |
   |  ├── 📂 can
   |  │   ├── 📄 example_can.flync.yaml
   |  │   └── 📄 ...
   |  |
   |  ├── 📂 lin
   |  │   ├── 📄 example_lin.flync.yaml
   |  │   └── 📄 ...
   |  |
   |  ├── 📂 flexray
   |  │   ├── 📄 example_flexray.flync.yaml
   |  │   └── 📄 ...
   |  |
   |  ├── 📂 ethernet_pdu_containers
   |  │   ├── 📄 example_container.flync.yaml
   |  │   └── 📄 ...
   |  |
   |  ├── 📂 pdus
   |  │   ├── 📄 example_pdu.flync.yaml
   |  │   └── 📄 ...
   │
   ├── 📂 someip
   |  |
   |  ├── 📂 services
   |  │   ├── 📄 someip_service.flync.yaml
   |  │   └── 📄 ...
   |  |
   |  └── 📄 sd_config.flync.yaml
   │
   └── 📂 diagnostics
      |
      ├── 📂 doip
      │   └── 📄 timings.flync.yaml
      |
      └── 📂 uds
          |
          ├── 📄 timings.flync.yaml
          |
          ├── 📂 servers
          │   ├── 📄 example_server.flync.yaml
          │   └── 📄 ...
          |
          ├── 📂 dids
          │   ├── 📄 example_did.flync.yaml
          │   └── 📄 ...
          |
          ├── 📂 routines
          │   ├── 📄 example_routine.flync.yaml
          │   └── 📄 ...
          |
          └── 📂 dtcs
              ├── 📄 example_dtc.flync.yaml
              └── 📄 ...

.. important::

   ✔ If this directory is added, namings of sub-directories must be respected.

   ✔ Each CAN or CAN-FD bus is defined in its own file inside ``channels/can``.

   ✔ Each LIN Bus is defined in its own file inside ``channels/lin``.

   ✔ Each FlexRay cluster is defined in its own file inside ``channels/flexray``.

   ✔ Each Eth PDU Container is defined in its own file inside ``channels/ethernet_pdu_containers``.

   ✔ Each PDU is defined in its own file inside ``channels/pdus``.

   ✔ Each diagnostic protocol has its own sub-directory inside ``diagnostics`` (``doip``, ``uds``).

   ✔ Each UDS server is defined in its own file inside ``diagnostics/uds/servers``.

   ✔ Each DID is defined in its own file inside ``diagnostics/uds/dids``.

   ✔ Each routine is defined in its own file inside ``diagnostics/uds/routines``.

   ✔ Each DTC is defined in its own file inside ``diagnostics/uds/dtcs``.

.. seealso::

   Explore the whole communication config further:

   - :ref:`Communication Config <communication>`
   - :ref:`TCPOptions <tcp_option>`
   - :ref:`SOME/IP Config <someip>`
   - :ref:`Diagnostics Config <diagnostics>`
   - :ref:`Channel Config <channel_config>`
   - :ref:`CAN, LIN & FlexRay Bus <bus>`
   - :ref:`Signals & PDU <signal>`


Variability
************

This directory turns the configuration into a 150 % model of a product line: a feature model plus one
file per product variant. This is a **non-mandatory** directory for the FLYNC configuration; without
it the configuration describes a single architecture.

.. code-block::

   📂 variability
   │
   ├── 📄❗ feature_model.flync.yaml
   └── 📂 variants
       ├── 📄 park_assist.flync.yaml
       └── 📄 ...

.. important::

   ✔ The directory name must be respected: ``variability/``

   ✔ The feature model file name **feature_model** must be respected.

   ✔ The name of a variant is derived by the filename.

When this directory is present, a product variant is a selection of ECUs and of the links between them.
A ``variant_condition`` at the root of an ECU's ``ecu_metadata`` decides which variants the ECU is part
of, and one on an entry of the system topology which variants the connection is part of; an ECU is
otherwise the same in every variant. ``flync validate`` validates every declared variant. Two kinds of
variability are supported: optional components and architecture alternatives.

.. seealso::

   Explore the whole variability model further: :ref:`Variant Management <variability>`.


Apps
*****

This directory describes applications in the system.
This is a **non-mandatory** directory for the FLYNC configuration.

.. code-block::

   📂 apps
   │
   ├── 📄 example_application_1.flync.yaml
   └── 📄 ...

.. important::

   ✔ The directory name must be respected: ``apps/``

   ✔ The name of an app is derived by the filename.

.. seealso::

   Explore the whole app config further:

   - :ref:`App Config <app>`

****************************
Validate your configuration
****************************

After writing your FLYNC config you can use the CLI to **validate** it.

.. code-block::

   flync validate --help
