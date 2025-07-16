Examples and Tutorials
======================

Welcome to the configuration examples and tutorials! This section walks you through practical usage of the ``flync`` configuration system with real  examples.

ECU Configuration
-----------------

In this chapter, we will guide you through the process of configuring an ECU entity using FLYNC.

.. attention:: **FLYNC** has been designed to cover all of the different use cases and device variants presented in this chapter. If your use case does not match any of them, feel free to reach out to the authors listed in the project metadata, 

General Configuration
^^^^^^^^^^^^^^^^^^^^^^

.. note:: Any ECU entity shall present some common features independently of the variant to be configured. This confioguration is mandatory for the ECU to be validated by the model.

A new ECU must have its own directory located under the 📁 ``ecus/`` folder. At the same time, some subfolders need to be added (some remain optional) to locate the individual configuration files for each element of the ECU.

Mandatory dirs to add inside the new 📁 ``ecu1/``:

   - 📁 ``ports/``
   - 📁 ``controllers/``
   - 📁 ``internal_topology/``

Inside 📁 ``ports/`` directory, a single file is expected, that contains the physical and logical information about the ECU ports, which are the connection points to other ECUs of the system

.. important:: The name for the ECU ports file may be freely selected and it must always be a YAML file with ``.yaml`` or ``.yml`` extension.


**Configuring an ECU port with external PHY**

|



.. image:: ./_static/images/Port.png
   :width: 300px
   :align: left


**ports.yaml** 📝

.. code-block:: yaml

   ports: 
   - name: ECU1_Port1
     mii_config:
      type: rmii
      speed: 1000
      mode: phy
     mdi_config:
      mode: BASE-T1
      speed: 100
      duplex: full
      role: master
      autonegotiation: false

|


**Configuring an ECU port with integrated PHY**



.. image:: ./_static/images/Port_with_integrated_phy.png
   :width: 500px
   :align: center

ports.yaml

.. code-block:: yaml

   ports: 
   - name: ECU1_Port1
     mdi_config:
      mode: BASE-T1
      speed: 100
      duplex: full
      role: master
      autonegotiation: false



----------------

**Cofiguring a controller with external PHY.**

|

.. image:: ./_static/images/Controller_with_phy.png
   :width: 800px
   :align: center

Controller_A.yaml


.. code-block:: yaml

   name: Controller_A
   interfaces:
   -  name: Iface_1
      mac_address: 10:10:10:22:22:22
      mii_config:
        type: RMII
        speed: 100
        mode: PHY
      virtual_interfaces:
      -  name: vlan10
         vlanid: 10
         addresses:
         - address: "10.0.10.101"
           ipv4netmask: "255.255.255.0"
         multicast:
         -  "224.0.10.11"
      -  name: vlan20
         vlanid: 20
         addresses:
         - address: "10.0.20.101"
           ipv4netmask: "255.255.255.0"
         multicast:
   ptp_config:
   macsec_config:





----------------

**Cofiguring a controller with integrated PHY.**

|

.. image:: ./_static/images/Controller_with_integrated_phy.png
   :width: 800px
   :align: center

Controller_A.yaml


.. code-block:: yaml

   name: Controller_A
   interfaces:
   -  name: Iface_1
      mac_address: 10:10:10:22:22:22
      mii_config:
      virtual_interfaces:
      -  name: vlan10
         vlanid: 10
         addresses:
         - address: "10.0.10.101"
           ipv4netmask: "255.255.255.0"
         multicast:
         -  "224.0.10.11"
      -  name: vlan20
         vlanid: 20
         addresses:
         - address: "10.0.20.101"
           ipv4netmask: "255.255.255.0"
         multicast:
   ptp_config:
   macsec_config:





----------------

**Cofiguring a switch with both intergated and external phy**

.. image:: ./_static/images/switch.png
   :width: 1000px
   :align: center

switch1.yaml

.. code-block:: yaml

   name: switch1
   ports:
   -  name: Switch1_Port1
      silicon_port_no: 0
      default_vlan_id: 1
      mii_config:
         type: RMII
         speed: 100
         mode: MAC
      ptp_config:
      ingress_streams:
      traffic_classes:
   macsec_config: 
   -  name: Switch1_Port2
      silicon_port_no: 1
      default_vlan_id: 1
      mii_config:
         type: RMII
         speed: 100
         mode: MAC
      ptp_config:
      ingress_streams:
      traffic_classes:
      macsec_config: 
   -  name: Switch1_Port3
      silicon_port_no: 2
      default_vlan_id: 1
      mii_config:
      ptp_config:
      ingress_streams:
      traffic_classes:
      macsec_config: 

   vlans:
   -  name: VLAN10
      id: 10
      default_priority: 0
      ports:
         - Switch1_Port1
         - Switch1_Port2
         - Switch1_Port3
      multicast: 
         - address: 224.0.0.11
            ports: 
            - Switch1_Port1
            - Switch1_Port3
         - address: 224.0.0.13
            ports: 
            - Switch1_Port2
            - Switch1_Port3
   - name: VLAN20
   id: 20
   default_priority: 0
   ports:
      - Switch1_Port1
      - Switch1_Port2
   multicast: 
      - address: 224.0.0.2
         ports: 
         - Switch1_Port1
         - Switch1_Port2

------------

**Configuring Internal topology and system topology.**

|

The type of connections possible in internal and system topology are shown below. System topology can only have connections of
type ecu_port_to_ecu_port.

.. image:: ./_static/images/topology_2.png
   :width: 10000px
   :align: center

Example:

Internaltopology.yaml for ECU1

.. code-block:: yaml

   connections:
   -  type: ecu_port_to_controller_interface
      id: conn5
      ecu_port: ECU1_Port1
      controller_interface: iface1
 
Internaltopology.yaml for ECU2

.. code-block:: yaml

   connections:
   -  type: ecu_port_to_switch_port
      id: conn1
      ecu_port: ECU2_Port1
      switch_port: Switch1_Port1
   -  type: switch_port_to_controller_interface
      id: conn2
      switch_port: Switch1_Port3
      controller_interface: iface2
   -  type: switch_to_switch_same_ecu
      id: conn3
      switch_port: Switch1_Port2
      switch2_port: Switch2_Port1
   -  type: controller_interface_to_controller_interface
      id: conn4
      controller_interface1: iface2
      controller_interface2: iface4



Example: System_topology.yaml

.. code-block:: yaml

   connections:
   -  type: ecu_port_to_ecu_port
      id: conn1
      ecu1_port: ECU1_Port1
      ecu2_port: ECU2_Port1

------------


**Configuring Timesync configuration**

For an architecture like below, we need a timetransmitter config in the interface of the host and a timereceiver config in the switch port.

.. image:: ./_static/images/Timesync_example.png
   :width: 600px
   :align: center

Example in controller

controller.yaml

.. code-block:: yaml

   name: HOST
   interfaces:
   -  name: iface1
      mac_address: 10:10:10:22:22:22
      virtual_interfaces:
      -  name: vlan10
         vlanid: 10
         addresses:
         -  address: 10.0.10.1
            ipv4netmask: 255.255.255.0
         multicast:
   ptp_config: 
   -  domain_id: 0
      src_port_identity: 0x00112233344455fff
      sync_config: 
         type: time_transmitter
         log_tx_period: -2
         two_step: true
         tlv: []
         
------------

Example in switch 

switch.yaml

.. code-block:: yaml

   name: switch1
   ports:
   -  name: Switch1_Port1
      silicon_port_no: 0
      default_vlan_id: 1
      mii_config:
      ptp_config:
         domain_id: 0
         src_port_identity: 0x00112233344455fff
         sync_config: 
            type: time_receiver
            sync_timeout: 3
            followup_timeout: 10
   vlans:
   -  name: VLAN10
      id: 10
      default_priority: 0
      ports:
         - Switch1_Port1
      multicast:
         

------------

**Configuring QOS configuration**

Ingress streams and traffic classes can be configured on switch ports.


.. image:: ./_static/images/qos.png
   :width: 1000px
   :align: center

Example config: switch1.yaml

.. code-block:: yaml

   name: switch1
   ports:
   -  name: Switch1_Port1
      silicon_port_no: 0
      default_vlan_id: 1
      mii_config:
      ingress_streams:
      -  name: Stream1
         stream_identification: 
         -  src_ip: 10.0.0.1
         drop_at_ingress: True
         max_sdu_size: 1522
         policer: 
            type: single_rate_two_color
            cir: 1000
            cbs: 1000
            eir: 1000
            ebs: 0
            coupling: False
         ipv: 1
         ats: 
      -  name: Stream2
         stream_identification: 
         -  src_ip: 10.0.0.2
         drop_at_ingress: False
         max_sdu_size: 1522
         policer: 
         ipv: 2
         ats: 
      -  name: Stream3
         stream_identification: 
         -  src_ip: 10.0.0.3
         drop_at_ingress: False
         max_sdu_size: 1522
         policer: 
            type: double_rate_three_color
               cir: 1000
               cbs: 1000
               eir: 1000
               ebs: 1000
               coupling: False
         ipv: 2
         ats: 
   -  name: Switch1_Port1
      silicon_port_no: 0
      default_vlan_id: 1
      mii_config:
      ingress_streams:
      traffic_classes:
      -  name: traffic_class1
         priority: 1
         internal_priority_values:
         - 1
         - 2
         selection_mechanisms:
      -  name: traffic_class2
         priority: 2
         pcp: 
         - 1
         - 2
         selection_mechanisms:
            type: cbs
            idleslope: 20000000
            hilimit: 100000
            lolimit: -100000
   vlans:
   -  name: VLAN10
      id: 10
      default_priority: 0
      ports:
         - Switch1_Port1
         - Switch1_Port2
      multicast:
         