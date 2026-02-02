.. _flync_language:

FLYNC Language
==============


📁 ``channels/``
"""""""""""""""""""""""""
This directory contains a collection of sub-folders used to configure the
CAN, LIN, and PDU channels in the system.  Each sub-folder holds the
YAML files that describe the topology, timing, and signal mapping for a
particular channel type.

.. note::
   The channel definitions are reusable – any ECU can import the
   configuration files from this folder.



📁 ``can/``
+++++++++++++++++++++
This folder contains one file for each unique CAN bus in the system.  
A bus may be a classic **CAN** bus or a **CAN‑FD** bus, and each file lists
the CAN frames that belong to that bus.

.. note::
   The folder **must** be named ``can`` – the model parser expects this exact
   directory name.

📝 ``can_bus.flync.yaml``
~~~~~~~~~~~~~~~~~~~

📁 ``lin/``
++++++++++++++++

.. note:: Not yet a feature.


📁 ``pdu/``
++++++++++++++++

Represents a complete PDU, including its metadata, structure, timing
configuration, mapped signals, and the underlying AUTOSAR communication
properties.

📝 ``pdu1.flync.yaml``
~~~~~~~~~~~~~~~~~~~


📝 ``vsm_states.yml``
"""""""""""""""""""""""""
This file contains a list of global and functional VSM states.  
VSM consumers may listen to one or more of these states.














