=====================
Quickstart to FLYNC
=====================

First Steps 🚀
--------------
Welcome to **flync**, a Python package for modeling automotive network configurations using layered, strongly-typed data models built with pydantic.

This quickstart guide helps you install the package, explore the basic structure, and run your first command.

.. note:: If you haven't set up your environment yet, head over to the :doc:`installation` guide first.


Verify Installation 🔧
----------------------
After installing the package, you should be able to access the `flync` CLI from your terminal.

.. code-block:: bash

   flync --help

You should see:

.. code-block:: none

    Usage: flync [OPTIONS] COMMAND [ARGS]...
        the main cli-grop

    Options:
        --log-level [debug|info|warning|error]
        --help   Show this message and exit.

    Commands:
    generate  convert a provided flync-file to a desired output
    info      returns basic package info about this module
    plugins   show an overview of all the installed plugins
    validate  validates a provided flync-file
    version   returns the version of the module

.. tip::

   Use the following command to verify the installed version:

   .. code-block:: bash

      flync --version
    
Understand the Project Layout 📁 
--------------------------------
Flync is structured into modular, layered models under `src/flync/`, using `pydantic` for data validation and structure:


Run a Sample Model 🧪 
---------------------

Let's load and inspect a simple ECU definition.

.. code-block:: python

   from flync.topology.ecu import ECU
   from pydantic_yaml import parse_yaml_raw_as

   with open("examples/ecu.yaml") as f:
       ecu = parse_yaml_raw_as(ECU, f.read())

   print(ecu.name)

.. warning::

   Make sure the YAML file matches the expected structure of the `ECU` model. Otherwise, validation will fail.

Next Steps 🎯 
-------------

Now that you've seen Flync in action, here's where to go next:

- 📖 :doc:`language_reference` - Dive into each layer of the system model
- 📄 :doc:`examples` - Learn how to define your own ECUs, services, and topology configs.
- 🔍 :doc:`api_reference` - API reference, auto-generated from Pydantic classes