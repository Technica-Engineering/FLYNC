.. _flync_reference:

================
FLYNC Reference
================

The source of FLYNC is structured in 3 main parts. 

.. toctree::
   :maxdepth: 1
   :caption: Project Structure

   flync_reference/core
   flync_reference/model
   flync_reference/sdk



******
Core
******

.. automodule:: flync.core


******
Model
******

The heart of FLYNC is a pydantic model. 
Find a comprehensive reference of the FLYNC model: :doc:`flync_reference/model`



******
SDK
******

.. automodule:: flync.sdk

FLYNC Loader
================

As part of the FLYNC SDK we provide a loader to use a FLYNC configuration as a **Python Object**.
Understand how the loader is using field annotations to load the objects: :doc:`guidelines/field_annotations`

Based on that we are working on custom toolings, such as code or config generators. 

.. image:: _static/images/tooling/Flync_loader_public.png
   :scale: 20 %
   :align: center