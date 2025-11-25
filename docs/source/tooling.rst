=================
FLYNC Tooling
=================

***********************
Tooling Infrastructure
***********************

The tooling landscape around Flync aims to provide:
    
    1. an easy way of creating and maintaining Flync configurations.
    2. integrated tools to simplify exisiting toolchains and processes.
    3. an extensible infrastructure to build own toolings on top of Flync.


The main interface to interact with the Flync config are **Python Objects**.

.. image:: _static/images/tooling/Flync-tooling_structure.png


FLYNC Loader
#############


To load a Config use the Flync Config Loader: 
**********************************************

.. automodule:: utils.flync_config_loader

.. autofunction:: utils.flync_config_loader.load_flync_config


Register a Class
*******************

To add a class to the FLYNC_CONFIG_SCHEMA it needs to be registered with a class decorator:

.. code-block:: python

    from flync.base_model import register_flync_model

    @register_flync_model(...)
    class FLYNC_example(): ...


utils.flync_config_schema
==========================

.. autofunction:: utils.flync_config_schema.register_flync_model

The registration is then used for a pattern matching using the library fnmatch on the path to the yaml file.



Generators
#############

The objects returned by the Flync Config Loader can then be used to build custom toolings.

Built-in Generators are currently in development and will be soon added to this documentation. 🚀