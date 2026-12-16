.. _topology:

****************
flync_4_topology
****************

.. autoclass:: flync.model.flync_4_topology.FLYNCTopology()

Ethernet Topology
#################

.. admonition:: Expand for Schematic
   :collapsible: closed

   .. mermaid:: ../../_static/mermaid/ethernet_topology.mmd


.. admonition:: Expand for a YAML example - 📄 ``ethernet_topology.flync.yaml``
   :collapsible: closed

   .. note::
      In ethernet_topology the external connections between ECUs of the system are described (if more than one ECU is specified).

   .. literalinclude:: ../../_static/flync_example/topology/ethernet_topology.flync.yaml
      :language: yaml


.. hint::

   All the connections listed in an ethernet topology shall be of the ``type`` : ``ecu_port_to_ecu_port``.

.. autoclass:: flync.model.flync_4_topology.EthernetTopology()
.. autoclass:: flync.model.flync_4_topology.ExternalConnection()


.. _bus_topology:

CAN, LIN, and FlexRay Bus Topology
##################################

Which ports, and so which interfaces, sit on which bus is set in the :ref:`bus_wiring`.
:meth:`~flync.model.flync_model.FLYNCModel.get_can_bus_topology`, :meth:`~flync.model.flync_model.FLYNCModel.get_lin_bus_topology`, and
:meth:`~flync.model.flync_model.FLYNCModel.get_flexray_cluster_topology` return the connection of a bus or cluster.

.. hint::

   A LIN bus has exactly one master and a schedule table covering its frames, and no bus may run faster than its ports. An unused bus and
   a bus with a single node are reported.

.. _bus_wiring:

Bus Wiring
==========

Like an :ref:`Ethernet multidrop <ethernet_multidrop>` segment, a bus is one connection listing the ECU ports on it:
``topology/can_topology.flync.yaml`` holds ``can_bus`` connections, ``topology/lin_topology.flync.yaml`` ``lin_bus`` connections and
``topology/flexray_topology.flync.yaml`` ``flexray_cluster`` connections. The ``id`` is the bus (or cluster) name and each node names a
port (``ecu_port``) of the bus's kind. An interface is on the bus its port is wired to. A FlexRay port sits on the channel it declares,
so a FlexRay node on both channels lists two ports.

.. admonition:: Expand for a YAML example - 📄 ``topology/can_topology.flync.yaml``
   :collapsible: closed

   .. literalinclude:: ../../../../examples/flync_example/topology/can_topology.flync.yaml
      :language: yaml

.. admonition:: Expand for a YAML example - 📄 ``topology/lin_topology.flync.yaml``
   :collapsible: closed

   .. literalinclude:: ../../../../examples/flync_example/topology/lin_topology.flync.yaml
      :language: yaml

.. admonition:: Expand for a YAML example - 📄 ``topology/flexray_topology.flync.yaml``
   :collapsible: closed

   .. literalinclude:: ../../../../examples/flync_example/topology/flexray_topology.flync.yaml
      :language: yaml

.. hint::

   Each node names an existing port of the bus's kind, a port sits on at most one bus, and each ``id`` names a bus declared under
   ``communication/channels/``. A port on no bus is reported. Port names are unique across the system.

.. autoclass:: flync.model.flync_4_topology.CANTopology()
.. autoclass:: flync.model.flync_4_topology.CANBusConnection()
.. autoclass:: flync.model.flync_4_topology.CANBusNode()
.. autoclass:: flync.model.flync_4_topology.LINTopology()
.. autoclass:: flync.model.flync_4_topology.LINBusConnection()
.. autoclass:: flync.model.flync_4_topology.LINBusNode()
.. autoclass:: flync.model.flync_4_topology.FlexRayTopology()
.. autoclass:: flync.model.flync_4_topology.FlexRayClusterConnection()
.. autoclass:: flync.model.flync_4_topology.FlexRayClusterNode()

.. _ethernet_multidrop:

Ethernet Multidrop
==================

A point-to-point connection wires two ports.  An ``ethernet_multidrop`` connection wires N onto one shared
medium, so it also carries the PLCA cycle those ports have to agree on: ``plca.transmit_opportunity_count``
(how many slots one cycle has), ``plca.to_timer`` (how long a slot whose owner has nothing to send stays open,
in bit times of 100 ns, default 32), and each node's ``node_id`` (which slot that port owns).

A node without a ``node_id`` takes no part in PLCA and competes for the medium instead.  Node id
0 makes a node the **coordinator**, which opens each cycle; there is exactly one.  Leaving the ``plca`` block off
altogether makes the segment a plain CSMA/CD medium.

What stays on each port is what nodes may legitimately differ in: the PHY itself, and ``burst_count`` and
``burst_timer`` per node.  The connection stores no PHY type, so a segment mixing PHY variants needs no model
change.

.. admonition:: Expand for Schematic
   :collapsible: closed

   .. mermaid:: ../../_static/mermaid/ethernet_multidrop.mmd

.. admonition:: Expand for a YAML example - 📄 ``topology/ethernet_topology.flync.yaml``
   :collapsible: closed

   .. literalinclude:: ../../../../examples/flync_example/topology/ethernet_topology.flync.yaml
      :language: yaml

Each rule reports a ``FLYNC-TOP-...`` identifier that the
:doc:`error catalog </error_catalog>` explains in full, with its severity and message.

.. autoclass:: flync.model.flync_4_topology.EthernetMultidropConnection()
.. autoclass:: flync.model.flync_4_topology.EthernetMultidropNode()
.. autoclass:: flync.model.flync_4_topology.PLCACycle()


TSN on a shared medium is narrowed. gPTP works under two constraints
(rejects ``cmlds_linkport_enabled`` and ``two_step: false``; errors 263,
264), several time transmitters must sit in different domains (warning
265), and an egress shaper loses its latency bound to the cycle (warning
259). Each rule's severity and message live in the
:doc:`error catalog </error_catalog>`.
