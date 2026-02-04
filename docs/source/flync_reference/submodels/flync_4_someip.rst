.. _someip:

**************
flync_4_someip
**************

SOME/IP Configuration
######################

.. note::
   Any SOME/IP related configuration such as service descriptions or timings profiles are placed in the directory 📁 ``general/someip/``.
   This is a **non-mandatory** directory for the FLYNC configuration.

.. autoclass:: flync.model.flync_4_someip.SOMEIPConfig()


Service Discovery
=================

.. admonition:: Expand for a YAML example - 📄 ``sd_timings.flync.yaml``
   :collapsible: closed

   .. note::
      This file contains the list of SOME/IP-SD timing profiles that can be imported
      and used when deploying a service on an ECU socket.

   .. literalinclude:: ../../_static/flync_example/general/someip/services/ets.flync.yaml

.. autoclass:: flync.model.flync_4_someip.SDTimings()
.. autoclass:: flync.model.flync_4_someip.SDConfig()

.. _someip_serviceinterface:


Service Interface
#################

.. admonition:: Expand for Schematic
   :collapsible: closed

   .. mermaid:: ../../_static/mermaid/someip_service_iface.mmd

.. admonition:: Expand for a YAML example - 📁 ``services/``
   :collapsible: closed

   .. note::
      All the SOME/IP services used in the system are configured in this directory.
      Each file contains following configuration parameters required to create a manifest of a SOME/IP service used in the system:

      - Name of the SOME/IP Service
      - Unique Service Identifier of the SOME/IP Service
      - Optional configuration for the Fields used in the SOME/IP Service
      - Optional configuration for the Events used in the SOME/IP Service
      - Optional configuration for the Eventgroups used in the SOME/IP Service
      - Optional configuration for the Methods used in the SOME/IP Service

      The example file below shows the Enhanced Testability from TC8.

   .. literalinclude:: ../../_static/flync_example/general/someip/services/ets.flync.yaml


.. autoclass:: flync.model.flync_4_someip.SOMEIPServiceInterface()

Method
======

.. autoclass:: flync.model.flync_4_someip.SOMEIPMethod()
.. autoclass:: flync.model.flync_4_someip.SOMEIPFireAndForgetMethod()
.. autoclass:: flync.model.flync_4_someip.SOMEIPRequestResponseMethod()
.. autoclass:: flync.model.flync_4_someip.SOMEIPTP()

Eventgroup
==========

.. autoclass:: flync.model.flync_4_someip.SOMEIPEventgroup()

Event
=====

.. autoclass:: flync.model.flync_4_someip.SOMEIPEvent()
.. autoclass:: flync.model.flync_4_someip.Parameters()


Field
=====

.. autoclass:: flync.model.flync_4_someip.SOMEIPField()


.. _someip_deployment:

Service Deployment
##################

.. admonition:: Expand for Schematic
   :collapsible: closed

   .. mermaid:: ../../_static/mermaid/someip_deployment.mmd

.. hint::

   Service Deployments are directly configured in a socket. For further details on the configuration go to: :ref:`socket`.

.. autoclass:: flync.model.flync_4_someip.SOMEIPServiceProvider()
.. autoclass:: flync.model.flync_4_someip.SOMEIPServiceConsumer()
.. autoclass:: flync.model.flync_4_someip.SOMEIPSDDeployment()

----

.. autoclass:: flync.model.flync_4_someip.SOMEIPServiceDeployment()
.. autoclass:: flync.model.flync_4_someip.BaseUDPDeployment()
.. autoclass:: flync.model.flync_4_someip.UDPDeployment()
.. autoclass:: flync.model.flync_4_someip.TCPDeployment()
.. autoclass:: flync.model.flync_4_someip.SOMEIPSDDeployment()


.. admonition:: Expand for Schematic
   :collapsible: closed

   .. mermaid:: ../../_static/mermaid/someip_deployment.mmd

.. hint::

   Service Deployments are directly configured in a socket. For further details on the configuration go to: :ref:`socket`.

.. autoclass:: flync.model.flync_4_someip.SOMEIPServiceProvider()
.. autoclass:: flync.model.flync_4_someip.SOMEIPServiceConsumer()
.. autoclass:: flync.model.flync_4_someip.SOMEIPSDDeployment()

----

.. autoclass:: flync.model.flync_4_someip.SOMEIPServiceDeployment()
.. autoclass:: flync.model.flync_4_someip.BaseUDPDeployment()
.. autoclass:: flync.model.flync_4_someip.UDPDeployment()
.. autoclass:: flync.model.flync_4_someip.TCPDeployment()

----

.. autoclass:: flync.model.flync_4_someip.MulticastEndpoint()
.. autoclass:: flync.model.flync_4_someip.MulticastSDEndpoint()
.. autoclass:: flync.model.flync_4_someip.Layer4Endpoint()


