Common Use Cases
================

.. note::
   The commands in the guide will use the flync_example directory.
   Try it out or update the path accordingly to your config path!

Setting a default workspace for a session
-------------------------------------------

Every command's path argument is optional: store a workspace once and omit it afterwards:

.. code-block:: bash

   flync config set examples/flync_example
   flync info ecus
   flync validate

An explicit path always overrides the stored one. Use ``flync config show`` to see what is stored,
and ``flync config clear`` to forget it.

Validate a workspace
--------------------

.. code-block:: bash

   flync validate examples/flync_example

CI/CD workspace validation
--------------------------

Run validation as a pipeline gate to catch configuration errors early:

.. code-block:: bash

   flync validate examples/flync_example

Validate a node
---------------

Use `--node` or `-n` to validate just a part of a config such as an ECU directory, a SOME/IP config, a Switch config, etc. :

.. code-block:: bash

   flync validate --node ECU examples/flync_example/ecus/eth_ecu


.. code-block:: bash

   flync validate -n Switch examples/flync_example/ecus/high_performance_compute/switches/hpc_switch1/switch.flync.yaml

Debugging a workspace that fails to validate
----------------------------------------------

Use ``--verbose`` to run the layered checks (folder structure, YAML syntax, schema, field values,
system-wide) and see exactly where a workspace breaks:

.. code-block:: bash

   flync validate examples/flync_example --verbose

Combine it with ``--node`` to run the same layered checks against a partial model - the node type
becomes the root model, so only the files below that directory are checked:

.. code-block:: bash

   flync validate --verbose --node ECU examples/flync_example/ecus/eth_ecu

Inspect ECUs in a workspace
----------------------------

.. code-block:: bash

   flync info ecus examples/flync_example

Auditing IP address assignments
--------------------------------

List every IP address across every ECU, with its VLAN and subnet, to spot conflicts:

.. code-block:: bash

   flync info ip examples/flync_example

Use `-e` or `--ecu-name` to inspect a specific ECU:

.. code-block:: bash

   flync info ip -e eth_ecu examples/flync_example

Reviewing socket endpoints
---------------------------

List socket endpoints grouped by ECU and VLAN, with their interface, MAC, IP, protocol and port:

.. code-block:: bash

   flync info sockets examples/flync_example

Reviewing VLAN membership
--------------------------

Show VLAN membership grouped by VLAN, across the workspace or filtered to one VLAN or ECU:

.. code-block:: bash

   flync info vlans examples/flync_example --vlan-id 10


Debugging SOME/IP service deployments
---------------------------------------

List every SOME/IP service with its ID, version, and providing/consuming ECUs:

.. code-block:: bash

   flync info services examples/flync_example

Identify which ECUs provide or consume one specific service instance and verify IP/port
configuration, by service ID and major version:

.. code-block:: bash

   flync info instances 0x0101 1 examples/flync_example

Generating topology documentation
-----------------------------------

Produce a PlantUML diagram of the full ethernet topology for documentation or review:

.. code-block:: bash

   flync generate-system-uml examples/flync_example --output topology.puml

``--view`` selects ``ethernet`` (default), ``gptp``, ``macsec`` (the same layout, styled by gPTP role or MACsec
configuration, with mismatched links flagged), or ``can`` / ``lin`` (each bus with its attached interfaces):

.. code-block:: bash

   flync generate-system-uml examples/flync_example --view gptp
   flync generate-system-uml examples/ecu_variants/ecu_variant_10 --node ECU --compute-nodes

Useful options (Ethernet views only unless noted):

* ``--host-controllers``: draw each switch's host controller inside the switch.
* ``--compute-nodes``: draw each controller's compute nodes and virtual switches inside the controller.
* ``--node ECU``: ``PATH`` is a single ECU folder, validated on its own; no ECU-to-ECU wiring is drawn.
* ``--no-generation-info``: omit the *Generation info* box, so the same workspace always gives the same file.

Exporting the expected filetree
---------------------------------

Export the expected filetree of a FLYNC configuration (or one of its model sub-trees) to a txt file:

.. code-block:: bash

   flync filetree
   flync filetree --class ecu

Exporting the JSON Schema
-------------------------

Export the FLYNC model as JSON Schema (draft 2020-12), with one file per Pydantic model class
(``ECU``, ``Controller``, ``EthernetInterface``, ...) plus one per enum. ``FLYNCModel.schema.json``
describes a whole workspace and is the entry point; every other file is named after its class and
referenced with ``"$ref": "<ClassName>.schema.json"``:

.. code-block:: bash

   flync schema schemas
   flync schema schemas --mode serialization
   flync schema schemas --base-uri https://example.com/flync/schemas

Registering a new error
------------------------

Get the next free number, then add it (with a ``category``) at the factory call site:

.. code-block:: bash

   flync errors get-next-number

.. code-block:: python

   raise err_major("Port {name} is invalid.", category=Category.VALUE_RANGE, error_number="175")

Keeping the error catalog in sync
-----------------------------------

Check the code against the catalog, then regenerate it:

.. code-block:: bash

   flync errors validate-catalog
   flync errors generate-catalog
