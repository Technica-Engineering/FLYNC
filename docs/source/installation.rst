Installation Guide
==================

Welcome to the installation guide for the ``flync`` package! This document will walk you through the steps to get started, whether you're a user or developer.

.. note::

   This package requires **Python 3.10 or higher**.

---------------------
Basic Installation 🔧
---------------------

To install the latest release of ``flync``, simply run:

.. code-block:: bash

   pip install .

.. hint::

   Make sure you're in the root directory of the project (where ``pyproject.toml`` is located) before running this command.

This will install:

- The `flync` package itself
- All runtime dependencies (e.g., ``click``, ``pydantic``, ``jinja2``, etc.)

.. attention::

   The package depends on `pydantic v2`, which is **not compatible** with code written for `pydantic v1`. Make sure all your Pydantic-based code is version 2-compliant.

---------------------------
Development Installation 🧪 
---------------------------

If you want to contribute to ``flync`` or run the test suite, use the **editable install** mode with extras:

.. code-block:: bash

   pip install -e ".[test,docs]"

.. tip::

   The ``-e`` flag ("editable") allows changes to your local source code to reflect immediately in your environment without reinstallation.

This command will install:

- The main package
- All test dependencies (pytest, coverage, etc.)
- All documentation tools (Sphinx, themes, plugins, etc.)

.. warning::

   If you're using **zsh** or **fish**, remember to quote the extras like this: ``"flync[test,docs]"``. Otherwise, the shell may misinterpret the brackets!

-------------------------
Building Documentation 📚
-------------------------

To build the Sphinx documentation locally:

.. code-block:: bash

   cd docs/
   make html

The generated site will be in ``_build/html`` — open ``index.html`` in your browser to view it.

.. note::

   If you installed the ``sphinx-autobuild`` extra, you can serve the docs locally with live reload using:

   .. code-block:: bash

      make livehtml

------------------
Running the CLI 🚀
------------------

The package includes a CLI script: ``flync``

Once installed, you can run:

.. code-block:: bash

   flync --help

This will invoke the CLI defined at:

``flync/flync_4_someip/cli/__main__.py``

.. hint::

   Use this entrypoint to chain commands, set up tooling, or build integrations.

-----------------------
Python Compatibility 📌 
-----------------------

.. important::

   ``flync`` requires **Python 3.10+** due to newer typing features and package requirements.

Check your version with:

.. code-block:: bash

   python --version

If you have multiple Python versions, use ``python3.10`` or create a virtual environment with:

**For Linux**

.. code-block:: bash

   python3.10 -m venv .venv
   source .venv/bin/activate
   pip install -e ".[test,docs]"

**For Windows**

.. code-block:: bash

   python -m venv .venv
   .\.venv\Scripts\Activate.ps1
   pip install -e ".[test,docs]"

------------------
Optional Extras 🧩 
------------------

The following extras are available:

- ``docs`` — all tools needed for documentation and diagrams.
- ``test`` — pytest, coverage, and related testing tools.

.. note::

   Extras can be combined as: ``pip install -e ".[test,docs]"``

----------
Summary 🎯 
----------

✅ For users:

.. code-block:: bash

   pip install .

✅ For developers:

.. code-block:: bash

   pip install -e ".[test,docs]"

✅ Build docs:

.. code-block:: bash

   cd docs/
   make html

✅ Run the CLI:

.. code-block:: bash

   flync --help

---

Happy coding! 🧑‍💻🎉 For issues, contributions, or questions, reach out to the authors listed in the project metadata.

