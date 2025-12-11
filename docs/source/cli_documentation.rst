.. _flync-cli:

=================
CLI Documentation
=================

Introduction
------------

The **FLYNC CLI** is a command-line interface tool built using the `typer <https://typer.tiangolo.com/>`_ library, designed to facilitate the generation, validation, and visualization of configuration templates for automotive Electronic Control Units (ECUs), system topologies, and SOME/IP service interfaces. It supports configuration management for complex automotive systems, ensuring robust validation and template generation for consistent system design.

This tool is particularly useful for engineers working with automotive network configurations, providing commands to validate ECU configurations, system topologies, and metadata, as well as generate sample templates and UML diagrams for system visualization.

.. note::
   The FLYNC CLI assumes a specific directory structure for configuration files. Refer to :ref:`flync_language`.

Prerequisites
-------------

To use the FLYNC CLI, ensure the following dependencies are installed:

- **Python 3.11** or higher
- **FLYNC 0.2** or higher
- Required Python packages:

  - ``typer``: For CLI command handling
  - ``yaml``: For YAML file parsing
  - ``pydantic``: For data validation
  - ``rich``: For enhanced console output

.. note:: This python packages are included when ``flync`` is installed, so there is no need to include them manually. However, if needed they could be installed with pip as follows.


.. code-block:: bash

   pip install typer yaml pydantic rich



Directory Structure
-------------------

As for every FLYNC application, the FLYNC CLI expects a specific directory structure for configuration files:

.. code-block:: text

   configs/
   ├── ecus/
   │   ├── ecu_name/
   │   │   ├── controllers/
   │   │   ├── ports/
   │   │   ├── switches/
   │   │   ├── internal_topology/
   │   │   ├── someip_deployment/
   │   │   └── info.yaml
   ├── someip/
   │   ├── service1.yaml
   │   └── service2.yaml
   └── topology/
       └── system_topology.yaml

.. hint::
   Ensure that each ECU directory contains the necessary subdirectories and files. Missing directories or malformed files will result in validation errors.


Installation
------------

To use the FLYNC CLI, install the ``flync`` package and ensure all dependencies are also installed. Run the CLI using:

.. code-block:: bash

   flync --help

This command displays the available commands and options.

Commands Overview
----------------

The FLYNC CLI provides the following commands:

- ``validate_ecu``: Validates a given (single) ECU configuration.
- ``validate_topology``: Validates a given system topology configuration.
- ``validate_all``: Validates all ECUs, topology, service interfaces, and metadata of a given FLYNC configuration.
- ``list_ecus``: Lists all ECUs in the configuration directory.
- ``generate_template``: Generates a sample YAML template for a specified entity.
- ``generate_ecu``: Generates a sample ECU configuration directory.
- ``generate_system_uml``: Generates a UML diagram of the system configuration.

Each command is described in detail below, including usage, options, and examples.

Command Details
---------------

validate_ecu
~~~~~~~~~~~~

**Purpose**: Validates a single ECU configuration by loading and checking its configuration files.

**Usage**:

.. code-block:: bash

   flync validate-ecu <ecu_name> [--config-dir <path>] [--verbose] [--quiet]

**Arguments**:

<<<<<<< Updated upstream
- ``ecu_name``: The name of the ECU directory under ``ecus/`` (required).
=======
- ``level``: Define level at which to run the validation.(required, case-insensitive) Define one of the listed Validation Levels, defaults to All:
   - All - Validate whole model. Input Base Path to flync config.   
   - File - Validate one specific file. Input File Path to a specific yaml file of the flync config. 
   - Or alternatively validate a specific part of the Flync Model (Ecus / Topology / Metadata / General). Input Base Path to flync config.
>>>>>>> Stashed changes

**Options**:

- ``--config-dir``: Root directory containing the ``ecus/`` folder (default: ``./configs``).
- ``--verbose/-v``: Display detailed output, including Pydantic model details.
- ``--quiet/-q``: Suppress non-error output.

**Example**:

.. code-block:: bash

   flync validate-ecu engine_ecu --config-dir ./configs --verbose

**Output**:

- On success: A :raw-html:`<span style="color: green;">green</span>` message indicating successful validation, with optional detailed model output if ``--verbose`` is used.
- On failure: A red error message detailing the validation or loading error, followed by program exit with code 1.

.. warning::
   Ensure the ECU directory exists and contains valid configuration files. Missing or malformed files will cause the command to fail.

validate_topology
~~~~~~~~~~~~~~~~~

**Purpose**: Validates the system topology configuration from ``topology.yaml`` in the configuration directory.

**Usage**:

.. code-block:: bash

   flync validate-topology [--config-dir <path>] [--verbose] [--quiet]

**Options**:

- ``--config-dir``: Root directory containing ``topology.yaml`` (default: ``./configs``).
- ``--verbose/-v``: Display detailed output, including Pydantic model details.
- ``--quiet/-q``: Suppress non-error output.

**Example**:

.. code-block:: bash

   flync validate-topology --config-dir ./configs --verbose

**Output**:

- On success: A green message indicating successful validation, with optional detailed model output.
- On failure: A red error message detailing the validation or loading error.

.. note::
   The ``topology.yaml`` file must exist in the specified ``--config-dir``. Ensure it adheres to the expected schema defined by the ``SystemTopology`` model.

validate_all
~~~~~~~~~~~~

**Purpose**: Validates all ECUs, topology, SOME/IP service interfaces, and metadata in the configuration directory, building a comprehensive ``FlyncModel``.

**Usage**:

.. code-block:: bash

   flync validate-all [--config-dir <path>] [--verbose] [--quiet]

**Options**:

- ``--config-dir``: Root directory containing configuration files (default: ``./configs``).
- ``--verbose/-v``: Display detailed output, including Pydantic model details.
- ``--quiet/-q``: Suppress non-error output.

**Example**:

.. code-block:: bash

   flync validate-all --config-dir ./configs --verbose

**Output**:

- On success: A green message indicating successful validation, with details about SOME/IP services and optional model details.
- On failure: A red error message detailing the validation or loading error.

.. attention::
   This command validates the entire system configuration. Ensure all required directories (``ecus/``, ``someip/``, ``topology/``) and files are present and correctly formatted.

list_ecus
~~~~~~~~~

**Purpose**: Lists all ECU directories found in the configuration directory.

**Usage**:

.. code-block:: bash

   flync list-ecus [--config-dir <path>]

**Options**:

- ``--config-dir``: Root directory containing the ``ecus/`` folder (default: ``./configs``).

**Example**:

.. code-block:: bash

   flync list-ecus --config-dir ./configs

**Output**:

- A blue list of ECU names if found.
- A yellow message if no ECUs are found.
- A red error message if the ``ecus/`` directory does not exist.

generate_template
~~~~~~~~~~~~~~~~

**Purpose**: Generates a sample YAML template for a specified entity (e.g., controller, ECU ports, switch).

**Usage**:

.. code-block:: bash

   flync generate-template <entity> [--output <path>]

**Arguments**:

- ``entity``: The entity to generate a template for (required). Options: ``controller``, ``ecu_ports``, ``switch``, ``internal_topology``, ``someip_deployment``, ``system_topology``, ``someip``.

**Options**:

- ``--output/-o``: Output file path for the generated template (default: ``exports/generated_templates/template.yaml``).

**Example**:

.. code-block:: bash

   flync generate-template controller --output exports/templates/controller.yaml

**Output**:

- A green message indicating the template was generated successfully, with the file path.

**Sample Template (controller)**:

.. code-block:: yaml

   # This is a generated YAML template. Add your own configuration parameters
   # Add/Remove as many controller interfaces, virtual interfaces, Multicast and PTP Ports as your controller demands.
   name: example_controller
   interfaces:
   - name: example_interface
     mac_address: mac_address (xx:xx:xx:xx:xx:xx)
     mii_config:
         type: mii | rmii | sgmii | rgmii
         speed: 100 | 1000
         mode: phy | mac
     virtual_interfaces:
      - name: example_viface
         vlanid: vlanid (0-4095)
         addresses:
         - address: example_endpoint_ipv4 (X.X.X.X)
            ipv4netmask: example_ipv4_subnet (X.X.X.X)
         - address: example_endpoint_ipv6 (X.X.X.X)
            ipv6prefix: example_ipv6_subnet (0-128)
         multicast:
         - example_endpoint_multicast (X.X.X.X)
   ptp_config:
     cmlds_linkport_enabled: Ture | False (bool) 
     ptp_ports:
      - domain_id: example_domainID_gptp_transmitter (int)
        src_port_identity: example_src_port_id
        sync_config:
            type: time_transmitter
            log_tx_period: log_sync_interval (-7 - 1)
            two_step: True | False (bool)
            tlv:
            - example_tlv_entry
      - domain_id: example_domainID_gptp_receiver (int)
        src_port_identity: example_src_port_id
        sync_config:
            type: time_receiver
            sync_timeout: example_sync_tiemout (int)
            sync_followup_timeout: example_sync_followup_timeout (int)
   macsec_config:
         vlan_bypass:
         - name_vlan1
         - name_vlan2
         - name_vlan3
         mka_enabled: True | False (bool)
         hello_time: example_hello_time (int)
         bounded_hello_time: example_bounded_hello_time
         life_time: example_life_time (int)
         sak_retire_time: example_sak_retire_time (int)
         macsec_mode: disabled | integrity | integrity_confidentiality
         kay_on: True | False (bool)
         key_role: key_server | key_client
         delay_protect: True | False (bool)
         participant_activation: disabled | onoperup | always
         sci_included: True | False (bool)
         cipher_preference:
         type: integrity_without_confidentiality
         offset_preference: 0


.. note:: The generated template includes comments to guide users in customizing the configuration. Ensure the output directory exists before running the command.

generate_ecu
~~~~~~~~~~~~

**Purpose**: Generates a sample ECU directory structure with template configuration files.

**Usage**:

.. code-block:: bash

   flync generate-ecu <ecu_name> [--output <path>]

**Arguments**:

- ``ecu_name``: Name of the ECU directory to create (required).

**Options**:

- ``--output/-o``: Output directory for the ECU folder (default: ``exports/generated_ecus``).

**Example**:

.. code-block:: bash

   flync generate-ecu engine_ecu --output exports/generated_ecus

**Output**:

- A green message indicating the ECU directory was created, with the path.
- A red error message if the directory already exists or an error occurs.

**Generated Directory Structure**:

.. code-block:: text

   exports/generated_ecus/engine_ecu/
   ├── controllers/
   │   └── controller_example.yaml
   ├── ports/
   │   └── ecu_ports_example.yaml
   ├── switches/
   │   └── switch_example.yaml
   ├── internal_topology/
   │   └── internal_topology_example.yaml
   ├── someip_deployment/
   │   └── someip_deployment_example.yaml
   └── info.yaml

.. hint:: Use this command to bootstrap a new ECU configuration. Customize the generated templates to match your system requirements.

generate_system_uml
~~~~~~~~~~~~~~~~~~

**Purpose**: Generates a UML diagram in PlantUML format representing the system configuration, including ECUs, controllers, switches, and connections.

**Usage**:

.. code-block:: bash

   flync generate-system-uml [--config-dir <path>] [--output <path>] [--vlan-id <id>] [--macsec-status]

**Options**:

- ``--config-dir``: Root directory containing configuration files (default: ``./configs``).
- ``--output/-o``: Output file path for the UML diagram (default: ``exports/uml/system_uml.puml``).
- ``--vlan-id``: Filter the diagram to include only components using the specified VLAN ID.
- ``--macsec-status``: Show MACsec annotations for ports with MACsec configuration.

**Example**:

.. code-block:: bash

   flync generate-system-uml --config-dir ./configs --output exports/uml/diagram.puml --vlan-id 100 --macsec-status

**Output**:

- A green message indicating the UML diagram was generated, with the file path.
- A red error message if the configuration directory is missing or an error occurs.

**Sample UML Output**:

.. code-block:: plantuml

   @startuml
   skinparam linetype ortho
   skinparam ArrowThickness 1.5
   top to bottom direction
   skinparam RankSep 200
   skinparam PackageStyle rectangle

   package "ecu2" #LightGrey {
   ' Controllers
   package "Controller: ecu2_controller1" #LightBlue {
      [ecu2_controller1_iface1] #White
   }
   }

   package "ecu3" #LightGrey {
   ' Controllers
   package "Controller: ecu3_controller1" #LightBlue {
      [ecu3_controller1_iface1] #White
   }
   }

   package "ecu1" #LightGrey {
   ' Controllers
   package "Controller: ecu1_controller1" #LightBlue {
      [ecu1_controller1_iface1] #White
   }
   package "Controller: ecu1_controller3" #LightBlue {
      [ecu1_controller3_iface1] #White
   }
   ' Switches
   package "Switch: switch1" #LightYellow{
      [couplingPort_from_ecu1_to_ecu2] #Orange
      note right of [couplingPort_from_ecu1_to_ecu2] #Orange
         **MACsec**
         key_server
      end note
      [couplingPort_from_switch1_to_internal_controller] #Orange
      note right of [couplingPort_from_switch1_to_internal_controller] #Orange
         **MACsec**
         key_server
      end note
      [couplingPort_from_switch1_to_switch2] #Orange
      note right of [couplingPort_from_switch1_to_switch2] #Orange
         **MACsec**
         key_server
      end note
   }
   package "Switch: switch2" #LightYellow{
      [couplingPort_from_switch2_to_switch1] #Orange
      note right of [couplingPort_from_switch2_to_switch1] #Orange
         **MACsec**
         key_server
      end note
   }
   }

   [ecu2_port1] O--O [ecu2_controller1_iface1] : conn2
   [ecu3_port1] O--O [ecu3_controller1_iface1] : conn24
   [ecu1_port1] O--O [couplingPort_from_ecu1_to_ecu2] : conn1
   [ecu1_port2] O--O [ecu1_controller3_iface1] : conn1
   [couplingPort_from_switch1_to_internal_controller] O--O [ecu1_controller1_iface1] : conn2
   ' Inter-ECU Connections
   [ecu1_port1] O--O [ecu2_port1] : conn12
   [ecu1_port2] O--O [ecu3_port1] : conn13
   @enduml


.. figure:: ./_static/images/uml/plantuml.png
   :width: 2000px
   :align: center
   
   *Click on image to view*



.. warning::
   The ``generate-system-uml`` command requires a valid configuration directory with ECUs and topology files. Ensure all YAML files are correctly formatted to avoid parsing errors.

Global Options
-------------

The FLYNC CLI supports global options handled by the main callback:

- ``--version``: Displays the version from ``pyproject.toml`` and exits.
- ``--toml-path``: Specifies the path to the ``pyproject.toml`` file (default: ``pyproject.toml``).

**Example**:

.. code-block:: bash

   flync --version

**Output**:

- A green message displaying the version (e.g., ``Version: 1.0.0``).

Error Handling
--------------

The FLYNC CLI uses the ``rich`` library to provide colored console output for errors, warnings, and success messages. Common errors include:

- **File Not Found**: Missing configuration files or directories.
- **Validation Errors**: Malformed YAML files or invalid data according to Pydantic models.
- **Parsing Errors**: Invalid YAML or TOML syntax.

Each command exits with code 1 on error, displaying a red error message with details.

.. attention::
   Always check the console output for error details. Use the ``--verbose`` option to debug validation issues.



Contributing
------------

To contribute to the FLYNC CLI, refer to the section :ref:`contributing`.

To extend the FLYNC CLI, you can add new commands by defining additional ``@app.command`` functions in the script. Ensure new commands follow the same error handling and console output conventions.

**Example Extension**:

.. code-block:: python

   @app.command(help="Custom command example")
   def custom_command(
       param: str = typer.Argument(..., help="A required parameter"),
       verbose: bool = typer.Option(False, "--verbose", "-v", help="Show detailed output")
   ):
       console.print(f"[green]Running custom command with param: {param}[/green]")
       if verbose:
           console.print(Panel(f"Details: {param}", title="Custom Command"))

.. hint::
   Ensure all new commands include comprehensive help text and consistent error handling to maintain the CLI's usability.