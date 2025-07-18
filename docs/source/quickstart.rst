=====================
Quickstart to FLYNC
=====================

First Steps
-----------
Welcome to **flync**, a Python package for modeling automotive network configurations using layered, strongly-typed data models built with pydantic.

This quickstart guide helps you install the package, explore the basic structure, and run your first command.

.. warning:: If you haven't set up your environment yet, head over to the :doc:`installation` guide first.


Verify Installation
-------------------
After installing the package, you should be able to access the `flync` CLI from your terminal.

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
    
Understand the Project Layout 
-----------------------------
Flync is structured into modular, layered models under `src/flync/`, using `pydantic` for data validation and structure:


Run a Sample Model 
------------------

Let's load and inspect a simple ECU definition.

tbd

.. warning::

   Make sure the YAML file matches the expected structure of the `ECU` model. Otherwise, validation will fail.

Next Steps
----------

Now that you've seen Flync in action, here's where to go next:

- :doc:`language_reference` - Dive into each layer of the system model
- :doc:`examples` - Learn how to define your own ECUs, services, and topology configs.
- :doc:`api_reference` - API reference, auto-generated from Pydantic classes