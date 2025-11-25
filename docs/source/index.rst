.. flync-library documentation master file, created by
   sphinx-quickstart on Tue May 20 13:50:10 2025.
   You can adapt this file completely to your liking, but it should at least
   contain the root `toctree` directive.
   
Welcome to the FLYNC Documentation!
=========================================

**FLYNC (FLexible Yaml-based Network Configuration)** language is a declarative, modular format for describing the configuration of automotive networks and applications. It captures key elements of the vehicle's E/E architecture—such as ECUs, SOME/IP interfaces, and system topology—in a structured and human-readable way.

By organizing system definitions in a central, version-controlled repository, this language helps engineering teams manage complexity, enable reuse, and maintain consistency across domains.

.. important:: **Why it matters**: This format bridges the gap between architecture and implementation—supporting automation, traceability, and collaborative development throughout the vehicle lifecycle. Whether you're defining communication endpoints, allocating software across ECUs, or modeling the system structure itself, the model language gives you a clear and extensible foundation to work from.

----

Key Features
------------

- Layered Configuration Validation
   Designed for automotive networks, the language models configurations across multiple abstraction layers to catch inconsistencies early.

- Configuration as Code paradigm to enable
      - Git-based version control and diff tracking.
      - CI/CD pipeline integration.
      - Traceability and reproducibility

- Fast and Reliable Engine
   Optimized validation and parsing logic make the library suitable for large-scale configurations with low latency.

- Developer-Friendly Design
   Easy to learn and integrate, with intuitive syntax and clear documentation — ideal for both domain experts and software engineers.

- Open Source & Collaborative
   Licensed openly to encourage community contributions, integrations, and extensions. Your feedback and contributions are welcome!

- Lightweight & Dependency-Free Core
   Minimal external dependencies make it easy to embed, distribute, and automate within any automotive tooling stack.

----

Get Started in 2 Minutes
------------------------

1. Install the library: :doc:`installation`
2. Read the quickstart guide: :doc:`quickstart`
3. Start exploring!

.. hint:: Check out the :doc:`examples` for configuration examples. You may find exactly what you are looking for!

----

Resources
---------

- **Installation Guide** — :doc:`installation`
- **Quickstart** — :doc:`quickstart`
- **Concepts & Language** — :doc:`language_reference`
- **Examples & Tutorials** — :doc:`examples`
- **API Reference** — :doc:`api_reference`
- **Contributing** — :doc:`contributing`
- **License** — :doc:`license`

----

About the Project
-----------------

This project is developed by **Technica Engineering GmbH**. It's open source under the **GPLv2** license, and contributions are welcome!

----

Contents
--------

.. toctree::
   installation
   quickstart
   language_reference
   tooling
   cli_documentation
   examples
   api_reference
   contributing
   license
   

