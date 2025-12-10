.. _examples:

Examples and Tutorials
======================

Welcome to the configuration examples and tutorials! This section walks you through practical usage of the ``flync`` configuration system with real  examples.

ECU Configuration
-----------------

In this chapter, we will guide you through the process of configuring an ECU entity using FLYNC.

.. attention:: **FLYNC** has been designed to cover all of the different use cases and device variants presented in this chapter. If your use case does not match any of them, feel free to reach out to the authors. 

General Configuration
^^^^^^^^^^^^^^^^^^^^^

.. note:: Any ECU entity shall present some common features independently of the variant to be configured. This configuration is mandatory for the ECU to be validated by the model.

A new ECU must have its own directory located under the 📁 ``ecus/`` folder. At the same time, some subfolders need to be added (some remain optional) to locate the individual configuration files for each element of the ECU.

**Mandatory dirs to add inside the new 📁 ecu1/:**

- 📁 ``ports/``
- 📁 ``controllers/``
- 📁 ``internal_topology/``

Inside 📁 ``ports/`` directory, a single file is expected, that contains the physical and logical information about the ECU ports, which are the connection points to other ECUs of the system.

Inside 📁 ``controllers/`` directory, there will be as many files as host controllers available in the configured ECU.

Inside 📁 ``internal_topology/`` directory, a single file is expected, that contains the different internal connections between the sub-components of the configured ECU.

.. note:: The name for any file may be freely selected and it must always be a YAML file with ``.yaml`` or ``.yml`` extension.

.. important:: The name for the directory must be respected (``ports/``, ``controllers/``, ``internal_topology/``).

**Mandatory files to add inside the new 📁 ecu1/:**

- 📝 ``metadata_ecu.yaml``

This file will include the metadata for the newly configured ECU.

**Optional dirs to add inside the new 📁 ecu1/:**

- 📁 ``switches/``
- 📁 ``sockets/``

Inside 📁 ``switches/`` directory, there will be as many files as switches available in the configured ECU.

Inside 📁 ``sockets/`` directory there will be seceral files files that define a group of sockets per VLAN.

.. note::
   It is advisable to keep sockets that provide similar functionality together
   (e.g. all SOME/IP sockets in the same file).

.. note:: The name for any file may be freely selected and it must always be a YAML file with ``.yaml`` or ``.yml`` extension.

.. important:: The name for the directory must be respected (``switches/``, ``sockets/``).

ECU Variants (examples)
^^^^^^^^^^^^^^^^^^^^^^^

Single controller, single (virtual) interface, external PHY
"""""""""""""""""""""""""""""""""""""""""""""""""""""""""""

.. image:: ./_static/images/ecu_variants/single_controller_single_iface_ext_PHY.png
   :width: 700px


*ecu1_ports.yaml*

.. code-block:: yaml

   ports:
      - name: ecu1_port1
        mdi_config:
            mode: base_t1
            speed: 100
            duplex: full
            role: master
            autonegotiation: false
        mii_config:
            type: rmii
            speed: 100
            mode: phy

.. note:: The MDI configuration must be compliant with that of the other ECU to which the port is connected to. In this case, ``mode``, ``speed`` and ``duplex`` must match; while ``role`` must oppose the other ECU config (i.e., if slave in the connected ECU, master shall be configured).

.. note:: The MII configuration must be compliant with that of the ECU controller configuration. In this case, ``type`` and ``speed`` must match; while ``mode`` must oppose the controller interface config (i.e., if mac in the controller interface, phy shall be configured).

*ecu1_controller1.yaml*

.. code-block:: yaml

   name: ecu1_controller1
   interfaces:
      - name: ecu1_controller1_iface1
        mac_address: 00:11:22:33:44:55
        mii_config:
            type: rmii
            speed: 100
            mode: mac
        virtual_interfaces:
            - name: ecu1_controller1_iface1_viface1
              vlanid: 0
              addresses:
                  - address: 10.0.10.1
                    ipv4_netmask: 255.255.255.0
              multicast:
                  - 239.0.0.1
                  - 239.0.0.2
         ptp_config: null
         htb: null
         macsec_config: null
         firewall: null
         vsm_master: false

.. note:: Attributes ``ptp_config``. ``htb``, ``macsec_config``, ``firewall``, ``vsm_master`` may be left unwritten in this file, since they are not applicable for the example.

*ecu1_internal_topology.yaml*

.. code-block:: yaml

   connections:
      - type: ecu_port_to_controller_interface
        id: conn1
        ecu_port: ecu1_port1
        controller_interface: ecu1_controller1_iface1


Single controller, single (virtual) interface, integrated PHY
"""""""""""""""""""""""""""""""""""""""""""""""""""""""""""""

.. image:: ./_static/images/ecu_variants/single_controller_single_iface_int_PHY.png
   :width: 700px

*ecu1_ports.yaml*

.. code-block:: yaml

   ports:
      - name: ecu1_port1
        mdi_config:
            mode: base_t1
            speed: 100
            duplex: full
            role: master
            autonegotiation: false
        mii_config: null

.. note:: Since PHY is integrated into the host controller, no MII configuration is needed on the port side.

*ecu1_controller1.yaml*

.. code-block:: yaml

   name: ecu1_controller1
      interfaces:
         - name: ecu1_controller1_iface1
         mac_address: 00:11:22:33:44:55
         mii_config: null
         virtual_interfaces:
               - name: ecu1_controller1_iface1_viface1
               vlanid: 0
               addresses:
                     - address: 10.0.10.1
                     ipv4_netmask: 255.255.255.0
               multicast:
                  - 239.0.0.1
                  - 239.0.0.2
         ptp_config: null
         htb: null
         macsec_config: null
         firewall: null
         vsm_master: false

.. note:: Since PHY is integrated into the host controller, no MII configuration is needed here either.

*ecu1_internal_topology.yaml*

.. code-block:: yaml

   connections:
      - type: ecu_port_to_controller_interface
        id: conn1
        ecu_port: ecu1_port1
        controller_interface: ecu1_controller1_iface1

Single controller, multiple (virtual) interfaces, external PHY
""""""""""""""""""""""""""""""""""""""""""""""""""""""""""""""

.. image:: ./_static/images/ecu_variants/single_controller_multiple_iface_ext_PHY.png
   :width: 900px

*ecu1_ports.yaml*

.. code-block:: yaml

   ports:
      - name: ecu1_port1
        mdi_config:
            mode: base_t1
            speed: 100
            duplex: full
            role: master
            autonegotiation: false
        mii_config:
            type: rmii
            speed: 100
            mode: phy

*ecu1_controller1.yaml*

.. code-block:: yaml

   name: ecu1_controller1
   interfaces:
      - name: ecu1_controller1_iface1
        mac_address: 00:11:22:33:44:55
        mii_config:
            type: rmii
            speed: 100
            mode: mac
        virtual_interfaces:
            - name: ecu1_controller1_iface1_viface1
              vlanid: 10
              addresses:
                  - address: 10.0.10.1
                    ipv4_netmask: 255.255.255.0
              multicast:
                  - 239.0.0.1
                  - 239.0.0.2
            - name: ecu1_controller1_iface1_viface2
              vlanid: 20
              addresses:
                  - address: 10.0.20.1
                    ipv4_netmask: 255.255.255.0
              multicast:
                  - 239.0.0.3
         ptp_config: null
         htb: null
         macsec_config: null
         firewall: null
         vsm_master: false

*ecu1_internal_topology.yaml*

.. code-block:: yaml

   connections:
      - type: ecu_port_to_controller_interface
        id: conn1
        ecu_port: ecu1_port1
        controller_interface: ecu1_controller1_iface1

Single controller, multiple (virtual) interfaces, integrated PHY
""""""""""""""""""""""""""""""""""""""""""""""""""""""""""""""""

.. image:: ./_static/images/ecu_variants/single_controller_multiple_iface_int_PHY.png
   :width: 900px
  
*ecu1_ports.yaml*

.. code-block:: yaml

   ports:
      - name: ecu1_port1
        mdi_config:
            mode: base_t1
            speed: 100
            duplex: full
            role: master
            autonegotiation: false
        mii_config: null

*ecu1_controller1.yaml*

.. code-block:: yaml

   name: ecu1_controller1
   interfaces:
      - name: ecu1_controller1_iface1
        mac_address: 00:11:22:33:44:55
        mii_config: null
        virtual_interfaces:
            - name: ecu1_controller1_iface1_viface1
              vlanid: 10
              addresses:
                  - address: 10.0.10.1
                    ipv4_netmask: 255.255.255.0
              multicast:
                  - 239.0.0.1
                  - 239.0.0.2
            - name: ecu1_controller1_iface1_viface2
              vlanid: 20
              addresses:
                  - address: 10.0.20.1
                    ipv4_netmask: 255.255.255.0
              multicast:
                  - 239.0.0.3
         ptp_config: null
         htb: null
         macsec_config: null
         firewall: null
         vsm_master: false

*ecu1_internal_topology.yaml*

.. code-block:: yaml

   connections:
      - type: ecu_port_to_controller_interface
        id: conn1
        ecu_port: ecu1_port1
        controller_interface: ecu1_controller1_iface1


Switch ECU, multiple (virtual) interfaces, external PHY
"""""""""""""""""""""""""""""""""""""""""""""""""""""""

.. image:: ./_static/images/ecu_variants/switch_ecu_ext_PHY.png
   :width: 900px

*ecu1_ports.yaml*

.. code-block:: yaml

   ports:
      - name: ecu1_port1
        mdi_config:
            mode: base_t1
            speed: 100
            duplex: full
            role: master
            autonegotiation: false
        mii_config:
            type: rmii
            speed: 100
            mode: phy
      - name: ecu1_port2
        mdi_config:
            mode: base_t1
            speed: 100
            duplex: full
            role: master
            autonegotiation: false
        mii_config:
            type: rmii
            speed: 100
            mode: phy

*ecu1_controller1.yaml*

.. code-block:: yaml

   name: ecu1_controller1
   interfaces:
      - name: ecu1_controller1_iface1
        mac_address: 00:11:22:33:44:55
        mii_config:
            type: rmii
            speed: 100
            mode: phy
        virtual_interfaces:
            - name: ecu1_controller1_iface1_viface1
              vlanid: 10
              addresses:
                  - address: 10.0.10.1
                    ipv4_netmask: 255.255.255.0
              multicast:
                  - 224.0.0.11
                  - 224.0.0.13
            - name: ecu1_controller1_iface1_viface2
              vlanid: 20
              addresses:
                  - address: 10.0.20.1
                    ipv4_netmask: 255.255.255.0
              multicast: null
         ptp_config: null
         htb: null
         macsec_config: null
         firewall: null
         vsm_master: false

*ecu1_switch1.yaml*

.. code-block:: yaml

   name: ecu1_switch1
   ports:
      - name: switch1_port1
        silicon_port_no: 1
        default_vlan_id: 1
        mii_config:
            type: rmii
            speed: 100
            mode: mac
        ptp_config: null
        ingress_streams: null
        traffic_classes: null
        macsec_config: null
      - name: switch1_port2
        silicon_port_no: 2
        default_vlan_id: 1
        mii_config:
            type: rmii
            speed: 100
            mode: mac
        ptp_config: null
        ingress_streams: null
        traffic_classes: null
        macsec_config: null
      - name: switch1_port0
        silicon_port_no: 0
        default_vlan_id: 1
        mii_config:
            type: rmii
            speed: 100
            mode: mac
        ptp_config: null
        ingress_streams: null
        traffic_classes: null
        macsec_config: null
   vlans:
      - name: vlan10
        id: 10
        default_priority: 0
        ports:
            - switch1_port0
            - switch1_port1
            - switch1_port2
        multicast:
            - address: 224.0.0.11
              ports:
                  - switch1_port0
                  - switch1_port1
            - address: 224.0.0.13
              ports:
                  - switch1_port0
                  - switch1_port2
      - name: vlan20
        id: 20
        default_priority: 0
        ports:
            - switch1_port1
            - switch1_port2
        multicast:
            - address: 224.0.0.12
              ports:
                  - switch1_port1
                  - switch1_port2
   host_controller: null

.. note:: The MII ``mode`` of the ``switch1_port0`` must oppose the one of the ``ecu1_controller1_iface1``.

*ecu1_internal_topology.yaml*

.. code-block:: yaml

   connections:
      - type: ecu_port_to_switch_port
        id: conn1
        ecu_port: ecu1_port1
        switch_port: switch1_port1
      - type: ecu_port_to_switch_port
        id: conn2
        ecu_port: ecu1_port2
        switch_port: switch1_port2
      - type: switch_port_to_controller_interface
        id: conn3
        switch_port: switch1_port0
        controller_interface: ecu1_controller1_iface1


Switch ECU, multiple (virtual) interfaces, integrated PHY
"""""""""""""""""""""""""""""""""""""""""""""""""""""""""

.. image:: ./_static/images/ecu_variants/switch_ecu_int_PHY.png
   :width: 900px

*ecu1_ports.yaml*

.. code-block:: yaml

   ports:
      - name: ecu1_port1
        mdi_config:
            mode: base_t1
            speed: 100
            duplex: full
            role: master
            autonegotiation: false
        mii_config: null
      - name: ecu1_port2
        mdi_config:
            mode: base_t1
            speed: 100
            duplex: full
            role: master
            autonegotiation: false
        mii_config: null

*ecu1_controller1.yaml*

.. code-block:: yaml

   name: ecu1_controller1
   interfaces:
      - name: ecu1_controller1_iface1
        mac_address: 00:11:22:33:44:55
        mii_config:
            type: rmii
            speed: 100
            mode: phy
        virtual_interfaces:
            - name: ecu1_controller1_iface1_viface1
              vlanid: 10
              addresses:
                  - address: 10.0.10.1
                    ipv4_netmask: 255.255.255.0
              multicast:
                  - 224.0.0.11
                  - 224.0.0.13
            - name: ecu1_controller1_iface1_viface2
              vlanid: 20
              addresses:
                  - address: 10.0.20.1
                    ipv4_netmask: 255.255.255.0
              multicast: null
         ptp_config: null
         htb: null
         macsec_config: null
         firewall: null
         vsm_master: false

*ecu1_switch1.yaml*

.. code-block:: yaml

   name: ecu1_switch1
   ports:
      - name: switch1_port1
        silicon_port_no: 1
        default_vlan_id: 1
        mii_config: null
        ptp_config: null
        ingress_streams: null
        traffic_classes: null
        macsec_config: null
      - name: switch1_port2
        silicon_port_no: 2
        default_vlan_id: 1
        mii_config: null
        ptp_config: null
        ingress_streams: null
        traffic_classes: null
        macsec_config: null
      - name: switch1_port0
        silicon_port_no: 0
        default_vlan_id: 1
        mii_config:
            type: rmii
            speed: 100
            mode: mac
        ptp_config: null
        ingress_streams: null
        traffic_classes: null
        macsec_config: null
   vlans:
      - name: vlan10
        id: 10
        default_priority: 0
        ports:
            - switch1_port0
            - switch1_port1
            - switch1_port2
        multicast:
            - address: 224.0.0.11
              ports:
                  - switch1_port0
                  - switch1_port1
            - address: 224.0.0.13
              ports:
                  - switch1_port0
                  - switch1_port2
      - name: vlan20
        id: 20
        default_priority: 0
        ports:
            - switch1_port1
            - switch1_port2
        multicast:
            - address: 224.0.0.12
              ports:
                  - switch1_port1
                  - switch1_port2
   host_controller: null

.. note:: The MII ``mode`` of the ``switch1_port0`` must oppose the one of the ``ecu1_controller1_iface1``.


Multiple Sockets on one controller virtual interface IP
"""""""""""""""""""""""""""""""""""""""""""""""""""""""""

.. image:: ./_static/images/sockets/socket.png
   :width: 900px

*sockets.yml*

.. note:: The sockets have to be defined in a separate folder for each ECUs for better readability.
.. note:: We can define multiple sockets in a single file for different address endpoints but they must belong to the same VLAN.

.. code-block:: yaml

  vlan_name: vlan10
  sockets:
    - endpoint_address: 10.0.0.1
      name: my_cool_socket
      port_no: 1234
      protocol: udp
      udp_options:
        udp_cork: False
      deployments:
        - deployment_type: someip
          type: consumer
          service: 257
          instance_id: 1
          find_service_multicast:
            ip_address: 224.223.221.123
            port: 7890
          someip_timings_profile: 1
    - endpoint_address: 10.0.0.1
      name: my_cool_socket_2
      port_no: 2344
      protocol: tcp
      tcp_profile: 1
      deployments:
        - deployment_type: someip
          type: consumer
          service: 257
          instance_id: 1
          someip_timings_profile: 2
        - name: Container_1
          deployment_type: npdu_ethernet               # deployed in sockets
          send_method: multicast
          pdu_rx: false
          pdu_tx: true
          vlan_id: 40
          multicast_address: 239.5.0.1
          multicast_port: 1220
          src_port: 1221
          container_cycle_time: 10


*ecu1_internal_topology.yaml*

.. code-block:: yaml

   connections:
      - type: ecu_port_to_switch_port
        id: conn1
        ecu_port: ecu1_port1
        switch_port: switch1_port1
      - type: ecu_port_to_switch_port
        id: conn2
        ecu_port: ecu1_port2
        switch_port: switch1_port2
      - type: switch_port_to_controller_interface
        id: conn3
        switch_port: switch1_port0
        controller_interface: ecu1_controller1_iface1

Switch ECU with Host controller, multiple (virtual) interfaces, external PHY
""""""""""""""""""""""""""""""""""""""""""""""""""""""""""""""""""""""""""""

.. image:: ./_static/images/ecu_variants/switch_ecu_with_host_ext_PHY.png
   :width: 1000px

*ecu1_ports.yaml*

.. code-block:: yaml

   ports:
      - name: ecu1_port1
        mdi_config:
            mode: base_t1
            speed: 100
            duplex: full
            role: master
            autonegotiation: false
        mii_config:
            type: rmii
            speed: 100
            mode: phy
      - name: ecu1_port2
        mdi_config:
            mode: base_t1
            speed: 100
            duplex: full
            role: master
            autonegotiation: false
        mii_config:
            type: rmii
            speed: 100
            mode: phy

*ecu1_controller1.yaml*

.. code-block:: yaml

   name: ecu1_controller1
   interfaces:
      - name: ecu1_controller1_iface1
        mac_address: 00:11:22:33:44:55
        mii_config:
            type: rmii
            speed: 100
            mode: phy
        virtual_interfaces:
            - name: ecu1_controller1_iface1_viface1
              vlanid: 10
              addresses:
                  - address: 10.0.10.1
                    ipv4_netmask: 255.255.255.0
              multicast:
                  - 224.0.0.11
                  - 224.0.0.13
            - name: ecu1_controller1_iface1_viface2
              vlanid: 20
              addresses:
                  - address: 10.0.20.1
                    ipv4_netmask: 255.255.255.0
              multicast: null
            - name: ecu1_controller1_iface1_viface3
              vlanid: 30
              addresses:
                  - address: 10.0.30.1
                    ipv4_netmask: 255.255.255.0
              multicast: null
         ptp_config: null
         htb: null
         macsec_config: null
         firewall: null
         vsm_master: false

*ecu1_switch1.yaml*

.. code-block:: yaml

   name: ecu1_switch1
   ports:
      - name: switch1_port1
        silicon_port_no: 1
        default_vlan_id: 1
        mii_config:
            type: rmii
            speed: 100
            mode: mac
        ptp_config: null
        ingress_streams: null
        traffic_classes: null
        macsec_config: null
      - name: switch1_port2
        silicon_port_no: 2
        default_vlan_id: 1
        mii_config:
            type: rmii
            speed: 100
            mode: mac
        ptp_config: null
        ingress_streams: null
        traffic_classes: null
        macsec_config: null
      - name: switch1_port0
        silicon_port_no: 0
        default_vlan_id: 1
        mii_config:
            type: rmii
            speed: 100
            mode: mac
        ptp_config: null
        ingress_streams: null
        traffic_classes: null
        macsec_config: null
   vlans:
      - name: vlan10
        id: 10
        default_priority: 0
        ports:
            - switch1_port0
            - switch1_port1
            - switch1_port2
        multicast:
            - address: 224.0.0.11
              ports:
                  - switch1_port0
                  - switch1_port1
            - address: 224.0.0.13
              ports:
                  - switch1_port0
                  - switch1_port2
      - name: vlan20
        id: 20
        default_priority: 0
        ports:
            - switch1_port1
            - switch1_port2
        multicast:
            - address: 224.0.0.12
              ports:
                  - switch1_port1
                  - switch1_port2
      - name: vlan30
        id: 30
        default_priority: 0
        ports:
            - switch1_port0
        multicast: null
   host_controller:
      name: ecu1_switch1_controlleriface1
      mac_address: 00:11:22:33:44:66
      virtual_interfaces:
      - name: vlan30
        vlanid: 30
        addresses: 
            - address: 10.0.30.100
              ipv4_netmask: 255.255.255.0
         multicast: null


.. note:: The MII ``mode`` of the ``switch1_port0`` must oppose the one of the ``ecu1_controller1_iface1``.

.. note:: The Host controller of the switch will have the same configuration as any Controller Interface.

*ecu1_internal_topology.yaml*

.. code-block:: yaml

   connections:
      - type: ecu_port_to_switch_port
        id: conn1
        ecu_port: ecu1_port1
        switch_port: switch1_port1
      - type: ecu_port_to_switch_port
        id: conn2
        ecu_port: ecu1_port2
        switch_port: switch1_port2
      - type: switch_port_to_controller_interface
        id: conn3
        switch_port: switch1_port0
        controller_interface: ecu1_controller1_iface1

Internal Topology (Configuration and Types)
^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^

The internal topology file of each configured ECU must contain the description of all the internal connections within the device. The FLYNC model supports the connection types present in the following picture:

.. important:: Be aware of the kind of connection that is added to the file, since the name of the components shall adjust to it accordingly.

**Example file (dummy example)**

.. image:: ./_static/images/internal_topology/internal_topology.png
   :width: 1100px

.. code-block:: yaml

   connections:
      - type: ecu_port_to_switch_port
        id: conn1
        ecu_port: ecu1_port2
        switch_port: switch1_port1
      - type: ecu_port_to_switch_port
        id: conn2
        ecu_port: ecu1_port3
        switch_port: switch1_port2
      - type: ecu_port_to_switch_port
        id: conn3
        ecu_port: ecu1_port4
        switch_port: switch2_port1
      - type: ecu_port_to_switch_port
        id: conn4
        ecu_port: ecu1_port5
        switch_port: switch2_port2
      - type: ecu_port_to_controller_interface
        id: conn5
        ecu_port: ecu1_port1
        controller_interface: ecu1_controller1_iface1
      - type: switch_port_to_controller_interface
        id: conn6
        switch_port: switch1_port0
        controller_interface: ecu1_controller1_iface2
      - type: switch_port_to_controller_interface
        id: conn7
        switch_port: switch2_port0
        controller_interface: ecu1_controller2_iface1
      - type: controller_interface_to_controller_interface
        id: conn8
        controller_interface1: ecu1_controller1_iface2
        controller_interface2: ecu1_controller2_iface1
      - type: switch_port_to_switch_port
        id: conn9
        switch_port: switch1_port3
        switch2_port: switch2_port3


System Topology Configuration
-----------------------------

.. image:: ./_static/images/system_topology/system_topology.png
   :width: 700px


TSN Features Configuration
--------------------------

Time Synchronization Configuration
^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^

Configuration for gPTP is applied in the following objects of the FLYNC model: ``SwitchPort`` and ``ControllerInterface``.

FLYNC supports the configuration of single-domain gPTP and multi-domain gPTP. 

Single-domain gPTP
""""""""""""""""""

In a single-domain gPTP (Generalized Precision Time Protocol) environment, all participating devices must be configured to operate within the same domain to ensure consistent and accurate time synchronization across the network. 
The example presented here demonstrates a configuration where a controller is designated as the Grandmaster, a switch is configured to forward gPTP messages transparently, and additional controllers function as slaves. 
While each device role requires a distinct configuration, they all share the same domain number to maintain synchronization within the domain. The following sections provide example YAML configuration files for each device type—Grandmaster controller, switch, and slave controllers—illustrating how the parameters differ across roles while collectively forming a unified gPTP domain.

.. image:: ./_static/images/tsn_features/single_ptp.png
   :width: 1200px

**Grandmaster configuration**

*ecu1_controller1.yaml*

.. code-block:: yaml

   name: ecu1_controller1
   interfaces:
      - name: ecu1_controller1_iface1
        mac_address: 00:11:22:33:44:55
        mii_config:
            type: rmii
            speed: 100
            mode: mac
        virtual_interfaces:
            - name: ecu1_controller1_iface1_viface1
              vlanid: 0
              addresses:
                  - address: 10.0.10.1
                    ipv4_netmask: 255.255.255.0
              multicast: null
        ptp_config:
            cmlds_linkport_enabled: true
            ptp_ports:
              - domain_id: 0
                src_port_identity: 0x001122fffe33445501
                sync_config:
                  type: time_transmitter
                  log_tx_period: -3
                  two_step: true
                  tlv: []
         htb: null
         macsec_config: null
         firewall: null
         vsm_master: false

**gPTP Bridge configuration**

*ecu2_switch1.yaml*

.. code-block:: yaml

   name: ecu2_switch1
   ports:
      - name: switch2_port1
        silicon_port_no: 1
        default_vlan_id: 1
        mii_config:
            type: rmii
            speed: 100
            mode: mac
        ptp_config:
            cmlds_linkport_enabled: true
            ptp_ports:
              - domain_id: 0
                src_port_identity: 0x001122fffe33446601
                sync_config:
                  type: time_receiver
                  sync_timeout: 3
                  sync_followup_timeout: 10
                pdelay_config:
                  log_tx_period: 1
        ingress_streams: null
        traffic_classes: null
        macsec_config: null
      - name: switch2_port2
        silicon_port_no: 2
        default_vlan_id: 1
        mii_config:
            type: rmii
            speed: 100
            mode: mac
        ptp_config:
          cmlds_linkport_enabled: true
          ptp_ports:
            - domain_id: 0
                src_port_identity: 0x001122fffe33446602
                sync_config:
                    type: time_transmitter
                    log_tx_period: -3
                    two_step: true
                    tlv: []
        ingress_streams: null
        traffic_classes: null
        macsec_config: null
      - name: switch2_port0
        silicon_port_no: 0
        default_vlan_id: 1
        mii_config:
            type: rmii
            speed: 100
            mode: mac
        ptp_config:
          cmlds_linkport_enabled: true
          ptp_ports:
            - domain_id: 0
                src_port_identity: 0x001122fffe33446603
                sync_config:
                    type: time_transmitter
                    log_tx_period: -3
                    two_step: true
                    tlv: []
        ingress_streams: null
        traffic_classes: null
        macsec_config: null
   vlans: null
   host_controller:
      name: ecu2_switch1_controlleriface1
      mac_address: 00:11:22:33:44:66
      virtual_interfaces:
        - name: ecu2_switch1_controlleriface1_viface
          vlanid: 0
          addresses: 
              - address: 10.0.30.100
                ipv4_netmask: 255.255.255.0
          multicast: null

**Endpoint Time Receiver configuration**

*ecu2_controller1.yaml*

.. code-block:: yaml

   name: ecu2_controller1
   interfaces:
      - name: ecu2_controller1_iface1
        mac_address: 00:11:22:33:44:77
        mii_config:
            type: rmii
            speed: 100
            mode: phy
        virtual_interfaces:
            - name: ecu2_controller1_iface1_viface1
              vlanid: 0
              addresses:
                  - address: 10.0.10.2
                    ipv4_netmask: 255.255.255.0
              multicast: null
        ptp_config:
          cmlds_linkport_enabled: true
          ptp_ports:
            - domain_id: 0
              src_port_identity: 0x001122fffe33447701
              sync_config:
                  type: time_receiver
                  sync_timeout: 3
                  sync_followup_timeout: 10
              pdelay_config:
                  log_tx_period: 1
         htb: null
         macsec_config: null
         firewall: null
         vsm_master: false

*ecu3_controller1.yaml*

.. code-block:: yaml

   name: ecu3_controller1
   interfaces:
      - name: ecu3_controller1_iface1
        mac_address: 00:11:22:33:44:88
        mii_config:
            type: rmii
            speed: 100
            mode: mac
        virtual_interfaces:
            - name: ecu3_controller1_iface1_viface1
              vlanid: 0
              addresses:
                  - address: 10.0.10.3
                    ipv4_netmask: 255.255.255.0
              multicast: null
        ptp_config:
            cmlds_linkport_enabled: true
            ptp_ports:
              - domain_id: 0
                src_port_identity: 0x001122fffe33448801
                sync_config:
                    type: time_receiver
                    sync_timeout: 3
                    sync_followup_timeout: 10
                pdelay_config:
                    log_tx_period: 1
         htb: null
         macsec_config: null
         firewall: null
         vsm_master: false

Multi-domain gPTP
""""""""""""""""""

.. image:: ./_static/images/tsn_features/multi_ptp.png
   :width: 1200px


Quality-of-Service Configuration (Policing, Shaping)
^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^

.. image:: ./_static/images/tsn_features/policing_shaping.png
   :width: 1200px


Security Features Configuration
-------------------------------


Firewall Configuration
^^^^^^^^^^^^^^^^^^^^^^

The Firewall model consists of a default action and three lists defining rules for input, output and forward traffic, respectively.
Each of these rules contains a pattern the packets are matched agaisnt, and an action executed when this check is positive:

.. code-block:: yaml

  name: ecu1_controller1
  interfaces:
    - name: ecu1_controller1_iface1
      mac_address: 00:11:22:33:44:88
      mii_config:
        type: rmii
        speed: 100
        mode: mac
      virtual_interfaces:
        - name: ecu1_controller1_iface1_viface1
          vlanid: 0
          addresses:
            - address: 10.0.10.3
              ipv4_netmask: 255.255.255.0
          multicast: null
      firewall:
        default_action: drop
        input_rules:
          - name: allow_ssh
            action: accept
            pattern:
              src_ipv4: 10.0.0.2
              protocol: tcp
              dst_port: 22
              vlan_tagged: true
        output_rules:
          - name: drop_output_vlan_33
            action: drop
            pattern:
              dst_ipv4:
                address: 10.0.0.1
                ipv4netmask : 255.255.255.0
              vlanid: 33
        forward_rules:
          - name: allow_forwarded_udp
            action: accept
            pattern:
              src_ipv4:
                address: 10.0.0.2
                ipv4netmask : 255.255.255.0
              dst_ipv4:
                address: 10.0.0.3
                ipv4netmask : 255.255.255.0
              protocol: udp
              dst_port:
                  from_value: 30490
                  to_value: 30509
      ptp_config: null
      htb: null
      macsec_config: null
      vsm_master: false

Switch TCAM Configuration
-------------------------

TCAM RUles Configuration
^^^^^^^^^^^^^^^^^^^^^^^^

.. image:: ./_static/images/tcam_rules/tcam_rules.png
   :width: 1200px

.. code-block:: yaml

  name: ecu_switch1
  ports:
  - name: switch_port0
    silicon_port_no: 1
    default_vlan_id: 1
    mii_config:
      type: rmii
      speed: 100
      mode: mac

  - name: switch_port1
    silicon_port_no: 2
    default_vlan_id: 1
    mii_config:
      type: rmii
      speed: 100
      mode: mac
    
  - name: switch_port2
    silicon_port_no: 3
    default_vlan_id: 1
    mii_config:
      type: rmii
      speed: 100
      mode: mac

  tcam_rules:
    - name: Rule_1
      match_filter: 
        src_mac:
            address: "10:10:10:22:22:22"
            macmask: "FF:FF:FF:FF:FF:FF"
        vlanid: 20
        pcp: 2
        protocol: udp
        dst_port: 
          from_value: 32000
          to_value: 33000
      match_ports: [switch_port1]
      action:
        - type: drop
          ports: [switch_port2]

    - name: Rule_2
      match_filter: 
        src_mac:
            address: "10:10:10:20:20:20"
            macmask: "FF:FF:FF:FF:FF:EE"
        vlanid: 20
        pcp: 5
        protocol: udp
        dst_port: 
          from_value: 32000
          to_value: 33000
      match_ports: [switch_port0, switch_port1]
      action:
        - type: vlan_overwrite
          overwrite_vlan_id: 10
          overwrite_vlan_pcp: 1
          ports: [switch_port2]

  vlans:
  - name: VLAN10
    id: 10
    default_priority: 1
    ports:
      - switch_port0
      - switch_port1
      - switch_port2
  
  - name: VLAN20
    id: 20
    default_priority: 1
    ports:
      - switch_port0
      - switch_port1
      - switch_port2