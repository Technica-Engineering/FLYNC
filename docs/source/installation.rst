==================
Installation Guide
==================

This guide will walk you through installing the `flync` package, including setting up the environment, installing dependencies, and optionally configuring documentation and testing tools.

Prerequisites
=============

Before installing `flync`, ensure you have:

- Python >= 3.10
- `pip` and `venv` (Python package manager and virtual environment tools)
- Git (optional, for local development)

To verify Python version:

.. code-block:: bash

   python3 --version

To install Python 3.10+ (if not installed):

.. code-block:: bash

   sudo apt install python3.10 python3.10-venv python3.10-dev  # Ubuntu/Debian
   # OR
   brew install python@3.10  # macOS with Homebrew

Create a Virtual Environment
============================

It's recommended to install `flync` in a virtual environment:

.. code-block:: bash

   python3 -m venv venv
   source venv/bin/activate  # On Windows use: venv\Scripts\activate

Basic Installation
==================

Install `flync` and its dependencies locally using `pip`. Assuming the project structure is:

.. code-block:: text

   your-project/
   ├── pyproject.toml
   └── src/
       └── flync/

To install it in **editable mode** (useful for development):

.. code-block:: bash

   pip install -e .  # run this in the root folder with pyproject.toml

If you'd like to install only the base package without extras:

.. code-block:: bash

   pip install .
   # OR
   pip install path/to/flync-0.0.1-py3-none-any.whl  # if built

Optional: Installing Extras
===========================

Documentation tools
-------------------

To build and serve documentation:

.. code-block:: bash

   pip install .[docs]

This includes Sphinx, `sphinx-book-theme`, and other extensions like:

- `autodoc_pydantic` – for documenting Pydantic models
- `sphinxcontrib-plantuml` – for UML diagrams
- `sphinx-needs` – for requirements and architecture documentation
- `py2puml`, `pydantic-2-mermaid` – for model visualization

To build the docs:

.. code-block:: bash

   cd docs/
   make html  # or sphinx-build -b html . _build/html

To serve the docs with live reload:

.. code-block:: bash

   sphinx-autobuild . _build/html

Testing tools
-------------

For running unit tests:

.. code-block:: bash

   pip install .[test]

Run tests and coverage:

.. code-block:: bash

   pytest --cov=flync tests/

Uninstalling
============

To uninstall the package:

.. code-block:: bash

   pip uninstall flync

Deactivating the virtual environment:

.. code-block:: bash

   deactivate

Notes
=====

- If using an IDE like VS Code or PyCharm, make sure to point it to the correct virtual environment.
- If building this as a distributable package for PyPI, use:

.. code-block:: bash

   python -m build
   twine upload dist/*

---
