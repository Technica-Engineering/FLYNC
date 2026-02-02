.. _flync_example:

FLYNC Example
=============

This example provides a fully functional reference configuration that can be used as a baseline when developing your own system setup. 
It demonstrates how multiple networking features can be integrated into a cohesive design, helping you understand both structure and implementation details.

The configuration includes the following key components:

- **Ethernet Network Topology** - Illustrates how devices are interconnected, including port roles, link relationships, and overall network structure. This serves as a guide for designing scalable and deterministic Ethernet architectures.

- **Time Synchronization** - Shows how gPTP configuration is defined and maintained across the network.

- **MACsec** - Shows the configuration of MACsec-aware nodes of the system for link protection.

- **Quality of Service (QoS), Layer 2 TSN, and TCAM Usage** - Provides sample configurations for traffic prioritization and deterministic networking using Time-Sensitive Networking (TSN) features. It also illustrates how TCAM rules can be allocated and used for traffic classification and filtering. You can use this configuration as a starting point, adapting interface mappings, policies, and feature parameters to match the specific requirements of your hardware platform and application.

----------

Example Configuration
---------------------

   .. dropdown:: 📁 ``ecus/`` - ``Contains the configuration files of all the ECUs within the example``

      .. dropdown:: 📁 ``eth_ecu/`` - ``Contains all the configuration files of eth_ecu``

         .. dropdown:: 📁 ``controllers/`` - ``Contains all the configuration files for the controllers within eth_ecu``

            .. dropdown:: 📄 ``eth_ecu_controller1.flync.yaml``

               .. literalinclude:: ../../examples/flync_example/ecus/eth_ecu/controllers/eth_ecu_controller1.flync.yaml
                  :language: yaml
         
         .. dropdown:: 📁 ``internal_topology/`` - ``Contains the internal connections within eth_ecu``

            .. dropdown:: 📄 ``eth_ecu_topology.flync.yaml``

               .. literalinclude:: ../../examples/flync_example/ecus/eth_ecu/internal_topology/eth_ecu_topology.flync.yaml
                  :language: yaml  

         .. dropdown:: 📁 ``ports/`` - ``Contains the configuration file for all the ports of eth_ecu``

            .. dropdown:: 📄 ``eth_ecu_ports.flync.yaml``

               .. literalinclude:: ../../examples/flync_example/ecus/eth_ecu/ports/eth_ecu_ports.flync.yaml
                  :language: yaml
            
         .. dropdown:: 📄 ``ecu_metadata.flync.yaml`` - ``Contains the metadata for eth_ecu``

            .. literalinclude:: ../../examples/flync_example/ecus/eth_ecu/ecu_metadata.flync.yaml
               :language: yaml

      .. dropdown:: 📁 ``high_processing_core/`` - ``Contains all the configuration files of the high_processing_core``

         .. dropdown:: 📁 ``controllers/`` - ``Contains all the configuration files for the controllers within the high_processing_core``

            .. dropdown:: 📄 ``hpc_controller1.flync.yaml``

               .. literalinclude:: ../../examples/flync_example/ecus/high_processing_core/controllers/hpc_controller1.flync.yaml
                  :language: yaml

            .. dropdown:: 📄 ``hpc_controller2.flync.yaml``

               .. literalinclude:: ../../examples/flync_example/ecus/high_processing_core/controllers/hpc_controller2.flync.yaml
                  :language: yaml
         
         .. dropdown:: 📁 ``internal_topology/`` - ``Contains the internal connections within the high_processing_core``

            .. dropdown:: 📄 ``hpc_topology.flync.yaml``

               .. literalinclude:: ../../examples/flync_example/ecus/high_processing_core/internal_topology/hpc_topology.flync.yaml
                  :language: yaml  

         .. dropdown:: 📁 ``ports/`` - ``Contains the configuration file for all the ports of the high_processing_core``

            .. dropdown:: 📄 ``hpc_ports.flync.yaml``

               .. literalinclude:: ../../examples/flync_example/ecus/high_processing_core/ports/hpc_ports.flync.yaml
                  :language: yaml
         
         .. dropdown:: 📁 ``switches/`` - ``Contains the configuration file for all the switches of the high_processing_core``

            .. dropdown:: 📄 ``hpc_switch1.flync.yaml``

               .. literalinclude:: ../../examples/flync_example/ecus/high_processing_core/switches/hpc_switch1.flync.yaml
                  :language: yaml

         .. dropdown:: 📄 ``ecu_metadata.flync.yaml`` - ``Contains the metadata for the high_processing_core``

            .. literalinclude:: ../../examples/flync_example/ecus/high_processing_core/ecu_metadata.flync.yaml
               :language: yaml
      
      .. dropdown:: 📁 ``zonal_platform1/`` - ``Contains all the configuration files of the zonal_platform1``

         .. dropdown:: 📁 ``controllers/`` - ``Contains all the configuration files for the controllers within the zonal_platform1``

            .. dropdown:: 📄 ``z1_controller1.flync.yaml``

               .. literalinclude:: ../../examples/flync_example/ecus/zonal_platform1/controllers/z1_controller1.flync.yaml
                  :language: yaml

            .. dropdown:: 📄 ``z1_controller2.flync.yaml``

               .. literalinclude:: ../../examples/flync_example/ecus/zonal_platform1/controllers/z1_controller2.flync.yaml
                  :language: yaml
         
         .. dropdown:: 📁 ``internal_topology/`` - ``Contains the internal connections within the zonal_platform1``

            .. dropdown:: 📄 ``z1_topology.flync.yaml``

               .. literalinclude:: ../../examples/flync_example/ecus/zonal_platform1/internal_topology/z1_topology.flync.yaml
                  :language: yaml  

         .. dropdown:: 📁 ``ports/`` - ``Contains the configuration file for all the ports of the zonal_platform1``

            .. dropdown:: 📄 ``z1_ports.flync.yaml``

               .. literalinclude:: ../../examples/flync_example/ecus/zonal_platform1/ports/z1_ports.flync.yaml
                  :language: yaml
         
         .. dropdown:: 📁 ``switches/`` - ``Contains the configuration file for all the switches of the zonal_platform1``

            .. dropdown:: 📄 ``z1_switch1.flync.yaml``

               .. literalinclude:: ../../examples/flync_example/ecus/zonal_platform1/switches/z1_switch1.flync.yaml
                  :language: yaml

         .. dropdown:: 📄 ``ecu_metadata.flync.yaml`` - ``Contains the metadata for the zonal_platform1``

            .. literalinclude:: ../../examples/flync_example/ecus/zonal_platform1/ecu_metadata.flync.yaml
               :language: yaml
      
      .. dropdown:: 📁 ``zonal_platform2/`` - ``Contains all the configuration files of the zonal_platform2``

         .. dropdown:: 📁 ``controllers/`` - ``Contains all the configuration files for the controllers within the zonal_platform2``

            .. dropdown:: 📄 ``z2_controller1.flync.yaml``

               .. literalinclude:: ../../examples/flync_example/ecus/zonal_platform2/controllers/z2_controller1.flync.yaml
                  :language: yaml

            .. dropdown:: 📄 ``z2_controller2.flync.yaml``

               .. literalinclude:: ../../examples/flync_example/ecus/zonal_platform2/controllers/z2_controller2.flync.yaml
                  :language: yaml
         
         .. dropdown:: 📁 ``internal_topology/`` - ``Contains the internal connections within the zonal_platform2``

            .. dropdown:: 📄 ``z2_topology.flync.yaml``

               .. literalinclude:: ../../examples/flync_example/ecus/zonal_platform2/internal_topology/z2_topology.flync.yaml
                  :language: yaml  

         .. dropdown:: 📁 ``ports/`` - ``Contains the configuration file for all the ports of the zonal_platform2``

            .. dropdown:: 📄 ``z2_ports.flync.yaml``

               .. literalinclude:: ../../examples/flync_example/ecus/zonal_platform2/ports/z2_ports.flync.yaml
                  :language: yaml
         
         .. dropdown:: 📁 ``switches/`` - ``Contains the configuration file for all the switches of the zonal_platform2``

            .. dropdown:: 📄 ``z2_switch1.flync.yaml``

               .. literalinclude:: ../../examples/flync_example/ecus/zonal_platform2/switches/z2_switch1.flync.yaml
                  :language: yaml

         .. dropdown:: 📄 ``ecu_metadata.flync.yaml`` - ``Contains the metadata for the zonal_platform2``

            .. literalinclude:: ../../examples/flync_example/ecus/zonal_platform2/ecu_metadata.flync.yaml
               :language: yaml

   .. dropdown:: 📁 ``topology/`` - ``Contains the configuration files ECU to ECU connections within our example``

      .. dropdown:: 📄 ``system_topology.flync.yaml``
      
         .. literalinclude:: ../../examples/flync_example/topology/system_topology.flync.yaml
            :language: yaml
   
   .. dropdown:: 📄 ``system_metadata.yml`` 

      .. literalinclude:: ../../examples/flync_example/system_metadata.yml
         :language: yaml

------

Ethernet Network Topology
-------------------------

The **Ethernet Network Topology** diagram provides a comprehensive visual representation of all components included in the configuration.

The diagram identifies the VLANs, IP addresses, and multicast groups assigned to each controller and switch, giving a complete view of the logical network segmentation and addressing scheme.

Each of the four ECUs is shown as an individual block. The diagram also illustrates the internal connectivity between components within each ECU, as well as the external connections between ECUs, making both intra-ECU and inter-ECU communication paths easy to understand.

.. figure:: _static/images/new_examples/ethernet_network_topology.png
   :align: left

--------

QoS/L2 TSN and TCAM Configuration
---------------------------------

The **QoS / Layer 2 TSN and TCAM** Configuration diagram provides a comprehensive visual overview of the Time-Sensitive Networking (TSN) mechanisms and TCAM rules implemented in this configuration.

The diagram highlights the HTB (Hierarchical Token Bucket) shaper configured on the Linux-based controllers (eth_ecu), as well as the Credit-Based Shapers (CBS) applied on the egress ports of the switches to manage time-sensitive traffic.

It also shows the ingress stream filters deployed on the ingress ports of the switches, which are used for traffic policing and stream identification in accordance with TSN requirements.

In addition, the diagram includes the TCAM rules configured on the switch (z2_switch1), illustrating how hardware-based classification and filtering are used to enforce traffic handling policies.

.. figure:: _static/images/new_examples/tsn&tcam_configuration.png
   :align: left

-------

Time Synchronization Configuration
-----------------------------------

The **Timesync Configuration** diagram provides a clear visual overview of the time-synchronization roles assigned to all time-aware devices in the system.

It illustrates how time is distributed across the network, identifying which devices act as time-transmitters or time_receivers. 

This helps clarify the synchronization hierarchy and the timing relationships between system components.

.. figure:: _static/images/new_examples/timesync_configuration.png
   :align: left


---------

MACsec Configuration
--------------------

The **MACsec Configuration** diagram provides a clear visual overview of the roles and relationships of all MACsec participants within the system.

It identifies which devices function as MACsec peers, showing where secure channels are established and how link-layer protection is applied across the network. 

This helps clarify the security topology and illustrates how data integrity (and confidentiality) is maintained between connected nodes.

.. figure:: _static/images/new_examples/macsec_configuration.png
   :align: left