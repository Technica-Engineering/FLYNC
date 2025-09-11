.. _quickstart:

=====================
Quickstart to FLYNC
=====================

First Steps
-----------
Welcome to ``flync``, a Python package for modeling automotive network configurations using layered, strongly-typed data models built with pydantic.

This quickstart guide helps you get you started in the library, explore the basic structure, and run your first commands.

.. warning:: If you haven't set up your environment yet, head over to the :doc:`installation` guide first.


Verify Installation
-------------------
After installing the package, you should be able to access the ``flync`` CLI from your terminal.

.. code-block:: bash

   flync --help

You should see:

.. code-block:: none

    Usage: flync [OPTIONS] COMMAND [ARGS]...                                                                                                                                       
                                                                                                                                                                                
    FLYNC CLI tool for generation of configuration templates and configuration validation.

    ╭─ Options ──────────────────────────────────────────────────────────────────────────────────────────────────────────╮
    │ --install-completion          Install completion for the current shell.                                            │
    │ --show-completion             Show completion for the current shell, to copy it or customize the installation.     │
    │ --help                        Show this message and exit.                                                          │
    ╰────────────────────────────────────────────────────────────────────────────────────────────────────────────────────╯

    ╭─ Commands ─────────────────────────────────────────────────────────────────────────────────────────────────────────╮
    │ validate-ecu        Validate a single ECU configuration from its directory.                                        │
    │ validate-topology   Validate the system topology configuration.                                                    │
    │ validate-all        Validate all ECUs, topology, service interfaces, and metadata in the configuration directory.  │
    │ list-ecus           List all ECUs in the configuration directory.                                                  │
    │ generate-template   Generate a sample YAML template for an entity.                                                 │
    │ generate-ecu        Generate a sample ECU configuration directory                                                  │
    ╰────────────────────────────────────────────────────────────────────────────────────────────────────────────────────╯

.. tip::

   Use the following command to verify the installed version:

   .. code-block:: bash

      flync --version

You are now ready to start playing aroung with the tool!

    
Understand the Project Layout 
-----------------------------
Flync is structured into modular, layered models under ``src/flync/``, using **`pydantic`** for data validation and structure. Inside the source code ``src/flync``, you will find several modules for the different parts of the model:

- **flync_4_ecu**: contains the different classes to model an ECU object, such as controllers, switches, ports, PHYs, etc.
- **flyc_4_metadata**: metadata information for the different entities of the model.
- **flync_4_security**: contains the Security protocols for the model (e.g., MACsec).
- **flync_4_someip**: contains the SOME/IP interface and deployment model, as well as the configuration for Service Discovery.
- **flync_4_topology**: contains the classes to resolve the topology of a system consisting on several ECUs.
- **flync_4_tsn**: contains the classes for the TSN features.


Create your First FLYNC Configuration
-------------------------------------

Let's create some configurations with the FLYNC CLI to get in touch with the format.

You can check the different templates we can create with the following command:

.. code-block:: bash

   flync generate-template --help

Output:

.. code-block:: none

   Usage: flync generate-template [OPTIONS] ENTITY                                                                                                                          
                                                                                                                                                                          
   Generate a sample YAML template for an entity.

   ╭─ Arguments ────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────╮
   │ *    entity      TEXT  Entity to generate template for (controller, ecu_ports, switch, internal_topology, someip_deployment, system_topology, someip) [default: None]  │
   │                        [required]                                                                                                                                      │
   ╰────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────╯
   ╭─ Options ──────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────╮
   │ --output  -o      TEXT  Output file path [default: exports/generated_templates/template.yaml]                                                                          │
   │ --help                  Show this message and exit.                                                                                                                    │
   ╰────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────╯

Add the entity that you want to create after the command:

.. code-block:: bash

   flync generate-template controller -o <output_directory>


A template for a controller will be created. You just need to fill in the generated file with the configuration that you need.

To create an ECU object directory with the minimal amount of configuration files needed, run:

.. code-block:: bash

   flync generate-ecu <ecu_name> -o <output_directory>


.. warning::

   Make sure the YAML file matches the expected structure of the `ECU` model. Otherwise, validation will fail.


To validate an existing FLYNC configuration file/system, try out the following commands:

.. code-block:: bash

   flync validate-ecu <ecu_name> --config-dir <configuration_dir>
   flync validate-topology --config-dir <configuration_dir>
   flync validate-all --config-dir <configuration_dir>

Next Steps
----------

Now that you've seen Flync in action, here's where to go next:

- :doc:`language_reference` - Dive into each layer of the system model
- :doc:`examples` - Learn how to define your own ECUs, services, and topology configs.
- :doc:`api_reference` - API reference, auto-generated from Pydantic classes