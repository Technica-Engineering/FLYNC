.. _topology:

****************
flync_4_topology
****************

.. admonition:: Expand for Schematic
   :collapsible: closed
      
   .. image:: ../../_static/images/schematics/system_topology_schematic.png
      :width: 1700px
      :align: left

.. admonition:: Expand for a YAML example 
   :collapsible: closed

   .. literalinclude:: ../../_static/flync_example/topology/system_topology.flync.yaml
      :language: yaml

.. hint::
   
   All the connections listed in a system topology shall be of the ``type`` ``ecu_port_to_ecu_port``.

.. autoclass:: flync.model.flync_4_topology.system_topology.FLYNCTopology()

System Topology
################

.. autoclass:: flync.model.flync_4_topology.system_topology.SystemTopology()
.. autoclass:: flync.model.flync_4_topology.system_topology.ExternalConnection()

Multicast Paths
################

.. autoclass:: flync.model.flync_4_topology.multicast_paths.MulticastConfig()
.. autoclass:: flync.model.flync_4_topology.multicast_paths.MulticastPath()
