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


Generating and Loading a FLYNC configuration properly requires the fields to be properly annotated. The following section explains these annotations in FLYNC:

.. include:: guidelines/field_annotations.rst



Generators
#############

The objects returned by the Flync Config Loader can then be used to build custom toolings.

Built-in Generators are currently in development and will be soon added to this documentation. 🚀