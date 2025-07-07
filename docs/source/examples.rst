Examples
========

Example of configuration of various componenets.

-------

**Configuring an ECU port with external PHY**

|



.. image:: ./_static/images/port_with_phy.png
   :width: 500px
   :align: center

ports.yaml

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

.. image:: ./_static/images/Controller_2.png
   :width: 500px
   :align: center

Controller_A.yaml

.. image:: ./_static/images/Controller_config_2.png
   :width: 300px
   :align: left

.. raw:: html

   <div style="clear: both;"></div>

----------------

**Cofiguring a controller with integrated PHY.**

|

.. image:: ./_static/images/Controller_1.png
   :width: 500px
   :align: center

Controller_A.yaml

.. image:: ./_static/images/Controller_config.png
   :width: 300px
   :align: left

.. raw:: html

   <div style="clear: both;"></div>


------------

**Cofiguring a switch with both intergated and external phy**

.. image:: ./_static/images/switch.png
   :width: 500px
   :align: center

switch1.yaml

.. image:: ./_static/images/switch_config.png
   :width: 300px
   :align: left

.. raw:: html

   <div style="clear: both;"></div>


------------

**Configuring Internal topology and system topology.**

|

The type of connections possible in internal and system topology are shown below. System topology can only have connections of
type ecu_port_to_ecu_port.

.. image:: ./_static/images/topology.png
   :width: 1500px
   :align: center

Example: Internaltopology.yaml

.. image:: ./_static/images/internal_topology_config.png
   :width: 300px
   :align: left

.. raw:: html

   <div style="clear: both;"></div>


------------

Example: System_topology.yaml

.. image:: ./_static/images/system_topology_config.png
   :width: 300px
   :align: left

.. raw:: html

   <div style="clear: both;"></div>

------------


**Configuring Timesync configuration**

For an architecture like below, we need a timetransmitter config in the interface of the host and a timereceiver config in the switch port.

.. image:: ./_static/images/timesync.png
   :width: 300px
   :align: center

Example in controller

controller.yaml

.. image:: ./_static/images/controller_timesync.png
   :width: 300px
   :align: left

.. raw:: html

   <div style="clear: both;"></div>

------------

Example in switch 

switch.yaml

.. image:: ./_static/images/switch_timesync.png
   :width: 300px
   :align: left

.. raw:: html

   <div style="clear: both;"></div>

