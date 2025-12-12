.. _flync-cli:

=================
CLI Documentation
=================

************
Introduction
************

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


Installation
------------

To use the FLYNC CLI, install the ``flync`` package and ensure all dependencies are also installed. Run the CLI using:

.. code-block:: bash

   flync --help

This command displays the available commands and options.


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
--------------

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


******
Usage
******

.. include:: ./_static/cli_usage.md
   :parser: myst_parser.sphinx_