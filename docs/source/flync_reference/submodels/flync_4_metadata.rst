.. _metadata:

****************
flync_4_metadata
****************

Metadata
########

.. hint::

    Components in a FLYNC configuration including the configuration itself hold additional metadata.     
    This helps keeping track of changes and compatabilities.

.. autoclass:: flync.model.flync_4_metadata.BaseMetadata()

.. _system_meta:

.. autoclass:: flync.model.flync_4_metadata.SystemMetadata()

.. _ecu_meta:

.. autoclass:: flync.model.flync_4_metadata.ECUMetadata()
    
.. _embedded_meta:

.. autoclass:: flync.model.flync_4_metadata.EmbeddedMetadata()

.. _socketspervlan_meta:

.. autoclass:: flync.model.flync_4_metadata.SocketsPerVLANMetadata()

.. _someipservice_meta:

.. autoclass:: flync.model.flync_4_metadata.SOMEIPServiceMetadata()

----

Versioning
###########

.. hint::

    Versioning inside of the metadata can be either done by following Semantic Versioning (https://semver.org/) or pep440 versioning (https://peps.python.org/pep-0440/).
    Per default semver is used.

.. autoclass:: flync.model.flync_4_metadata.BaseVersion()

.. _hw_meta:

.. autoclass:: flync.model.flync_4_metadata.HardwareBaseMetadata()

.. _componentsw_meta:

.. autoclass:: flync.model.flync_4_metadata.SoftwareBaseMetadata()