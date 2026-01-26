.. _contributing:

Contributing to FLYNC
=====================

Introduction
------------

Thank you for your interest in contributing to the FLYNC project developed by **Technica Engineering GmbH**. This project is licensed under the GNU General Public License v2 (GPLv2), and we welcome contributions from the community to enhance its functionality, improve documentation, and fix issues.

This document outlines the process for contributing to the project. By following these guidelines, you help ensure a smooth and collaborative development process.

.. note::
   All contributions must comply with the **GPLv2 license**. Ensure you understand the terms of the license before contributing.

Getting Started
---------------

Before contributing, familiarize yourself with the project:

- **Repository**: The source code is hosted at Technica Engineering's repository (insert repository URL here).
- **Documentation**: Read the main documentation to understand the CLI's functionality and structure.
- **Issue Tracker**: Check the issue tracker for open issues, bugs, or feature requests.

To contribute, you will need:

- Python 3.11 or higher
- Git for version control
- A code editor (e.g., VS Code, PyCharm)
- Familiarity with the project dependencies (e.g., ``typer``, ``pyyaml``, ``pydantic``)


Contribution Workflow
----------------------

Follow these steps to contribute to the FLYNC project:

1. **Fork the Repository**:

   - Fork the repository to your own account on the hosting platform (e.g., GitHub, GitLab).
   - Clone your fork to your local machine:

     .. code-block:: bash

        git clone <your-fork-url>

2. **Create a Feature Branch**:
   
   - Create a new branch for your contribution:

     .. code-block:: bash

        git checkout -b feature/<your-feature-name>

   - Use descriptive branch names:
      - For new features: ``feat/<description>``
      - For fixes: ``fix/<description>``
      - For documentation changes: ``docs/<description>``
      - For refactoring: ``refactor/<description>``
      - For other changes: ``chore/<description>``.

1. **Make Changes**:
   
   - Implement your changes, ensuring they align with the project's coding standards (see `Coding Standards`_).
   - Update or add tests to cover your changes.
   - Update documentation by adding examples or extending the API reference.

2. **Commit Changes**:
   
   - Write clear, concise commit messages following the format:

     .. code-block:: text

        <type>(<scope>): <short description>

        <optional detailed description>

     Example:

     .. code-block:: text

        feat(validate): add support for new validation command

        Added a new command to validate SOME/IP configurations with enhanced error reporting.

   - Types include ``feat`` (new feature), ``fix`` (bug fix), ``docs`` (documentation), ``test`` (tests), etc.

3. **Push Changes**:
   
   - Push your branch to your fork:

     .. code-block:: bash

        git push origin feature/<your-feature-name>

4. **Submit a Pull Request**:
   
   - Open a pull request (PR) against the main repository’s ``main`` branch.
   - Provide a clear description of your changes, referencing any related issues (e.g., ``Fixes #123``).
   - Ensure your PR passes all automated checks (e.g., linting, tests).

5. **Code Review**:
   
   - Technica Engineering maintainers will review your PR.
   - Address any feedback by making additional commits to the same branch.
   - Once approved, your changes will be merged.

.. hint::
   Keep your fork in sync with the upstream repository by periodically pulling changes:

   .. code-block:: bash

      git remote add upstream <main-repo-url>
      git fetch upstream
      git rebase upstream/main

Coding Standards
-----------------

The FLYNC project, developed by Technica Engineering GmbH, adheres to strict coding standards to ensure consistency, maintainability, and readability across the codebase. These standards are particularly important when introducing new parts to the model, such as new classes, methods, or configuration validations, to ensure seamless integration with the existing architecture.

This document outlines the coding standards for contributing to the FLYNC project, with a focus on Python conventions, Pydantic model development, and best practices for automotive configuration management. All contributors must follow these guidelines to maintain the project's quality and compatibility with its GPLv2 license.

General Python conventions
^^^^^^^^^^^^^^^^^^^^^^^^^^

The FLYNC project follows `PEP 8 <https://www.python.org/dev/peps/pep-0008/>`_ for Python code style, with specific conventions tailored to the project’s needs. Key guidelines include:

- **Indentation**: Use 4 spaces per indentation level. Do not use tabs.
- **Line Length**: Limit lines to 79 characters (pep8) for readability.
- **Imports**:
    - Group imports in the following order: standard library, third-party, local project modules.
    - Use explicit imports (e.g., ``from typing import List`` instead of ``import typing``).
- **Naming Conventions**:
    - **Classes**: Use **PascalCase** (e.g., ``SwitchPort``, ``MulticastGroup``).
    - **Methods and Functions**: Use **snake_case** (e.g., ``validate_macsec_config``, ``get_mdi_config``).
    - **Variables**: Use **snake_case** for variables and attributes (e.g., ``silicon_port_no``, ``default_vlan_id``).
    - **Constants**: Use **UPPER_SNAKE_CASE** for constants (e.g., ``_INSTANCES``).
    - **Private Attributes**: Prefix with a single underscore for protected attributes (e.g., ``_mdi_config``) and use ``PrivateAttr`` for Pydantic private attributes.
- **Docstrings**: Follow `PEP 257 <https://www.python.org/dev/peps/pep-0257/>`_ for docstrings. Use triple double-quotes (``"""``) and include:
    - A brief description of the class, method, or function.
    - Parameters, return values, and exceptions (if applicable) in a structured format.
    - Example for a class:

    .. code-block:: python

        class VirtualControllerInterface(FlyncBaseModel):
        """
        Represents a virtual interface on a controller.

        Parameters
        ----------
        name : str
            Name of the virtual interface.

        vlanid : int
            VLAN identifier in the range 0-4095.

        addresses : list of \
        :class:`~flync.model.flync_4_ecu.sockets.Ipv4AddressEndpoint` or \
        :class:`~flync.model.flync_4_ecu.sockets.Ipv6AddressEndpoint`
            Assigned IPv4 and IPv6 address endpoints.

        multicast : list of :class:`IPv4Address` or :class:`Ipv6Address` \
        or str, optional
            Allowed multicast addresses.
        """

Pydantic Model Development
^^^^^^^^^^^^^^^^^^^^^^^^^^

FLYNC relies heavily on `Pydantic <https://docs.pydantic.dev/latest/>`_ for data validation and model definition. When introducing new parts to the model (e.g., new classes or fields), adhere to the following standards:

- **Class Definition**:
    - Inherit from ``FlyncBaseModel`` (a project-specific base class) to ensure consistent validation and configuration.
    - Use **PascalCase** for class names (e.g., ``SwitchPort``, ``VlanEntry``).
    - Include ``UniqueName`` as a mixin if the model requires unique naming within its scope:

        .. code-block:: python

            class SwitchPort(FlyncBaseModel, UniqueName):
                name: str
                # ... other fields

- **Model Configuration**:
    - Set ``model_config`` as desired. Some defaults are already set in ``FlyncBaseModel``:

        .. autoattribute:: flync.core.base_models.base_model.FlyncBaseModel.model_config

- **Fields**:
    - Use type hints for all fields, leveraging ``typing`` module types (e.g., ``List``, ``Optional``).
    - For constrained fields, use Pydantic’s ``Field`` with appropriate constraints (e.g., ``ge``, ``le``):

        .. code-block:: python

            default_vlan_id: int = Field(..., ge=0, le=4095)

    - For union types with discriminators (e.g., different PHY types), use pythons pipe operator:

        .. code-block:: python

            mii_config: Optional[Mii | Rmii | Sgmii | Rgmii | Xfi] = pydantic.Field(default=None, discriminator="type")


    - For private attributes, use Pydantic’s ``PrivateAttr``:

        .. code-block:: python

            _mdi_config: BaseT1 | BaseT1S | BaseT = PrivateAttr()


    - The field defines how the workspace will look like for this model (read/write). So make sure you're using the correct types and annotations.
      Check out `field_annotations <guidelines/field_annotations.rst>` for more details on the annotations.        

        .. code-block:: python

            info: Annotated["MetadataECU", External(output_structure=OutputStrategy.SINGLE_FILE)] = pydantic.Field()

- **Validators**:
    - Use Pydantic’s ``@field_validator`` and ``@model_validator`` for field-specific and model-wide validations, respectively.
    - Place validators in the appropriate mode (``before``, ``after``) based on the validation needs.
    - Raise descriptive ``ValueError`` exceptions with context:

    .. code-block:: python

        @field_validator('multicast', mode='after')
        @classmethod
        def validate_multicast_ip(cls, val_list):
            """
            Validates that all provided IP addresses are multicast.

            Raises:
                ValueError: If any address is not a multicast address.
            """
            for val in val_list:
                if val and not val.is_multicast:
                    raise ValueError("Address must be a Multicast Address. Unicast provided")
            return val_list

    - Ensure validators are specific to the model and avoid generic logic that could belong in a parent class.

- **Documentation**:
    - Provide detailed docstrings for all models, including parameters, constraints, and usage notes.
    - Reference related classes using RST-style links (e.g., ``mii_config (:class:`~flync.model.flync_4_ecu.phy.Mii`)``).


Error Handling and Logging
^^^^^^^^^^^^^^^^^^^^^^^^^^

- **Logging**:
    - Use the ``logging`` module for debugging and informational messages.
    - Log relevant events, such as file parsing or validation steps:

        .. code-block:: python

            logger.info(f"Parsed Service Interface: {service_interface}")

File and Directory Structure
^^^^^^^^^^^^^^^^^^^^^^^^^^^^

When introducing new model components, ensure they align with the project’s directory structure:

- Place new model classes in the appropriate module (e.g., ``flync/flync_4_ecu/`` for ECU-related models, ``flync/flync_4_tsn/`` for TSN-related models).
- Use descriptive file names in **snake_case** (e.g., ``feature1_part1.py``).
- Maintain a consistent module hierarchy, mirroring the configuration structure (e.g., ``controllers/``, ``ports/``).

Testing
-------

All new model components must include tests to validate their behavior:

- **Test Framework**: Use ``pytest`` for unit and integration tests.
- **Test Location**: Place tests in a ``tests/`` directory, mirroring the main codebase structure (e.g., ``tests/flync_4_ecu/test_switch_port.py``).
- **Test Coverage**:
    - Test all fields and validators, including edge cases.
    - Test error conditions (e.g., invalid VLAN IDs, missing required fields).
- Run tests using:

  .. code-block:: bash

     pytest tests/

.. warning::
   Ensure all tests pass before submitting a pull request. Untested code will not be accepted.


Documentation
-------------

Update documentation for any changes that affect usage or contribution guidelines.

- **Code Documentation**:
    - Provide comprehensive docstrings for all classes, methods, and functions.
    - Use RST-style references for cross-linking to other classes or modules (e.g., ``:class:`~flync.model.flync_4_ecu.phy.Mii```).
    - Include usage notes for complex configurations (e.g., conditions for optional fields).

- **Project Documentation**:
    - Update any RST file to reflect new model components or changes to existing ones.
    - Update ``CONTRIBUTING.rst`` if new contribution processes are introduced.
    - Use reStructuredText (RST) for all documentation files.

.. note::
   Preview RST files using a tool like Sphinx or an RST viewer to ensure correct rendering.


Extending the Model
-------------------

When introducing new parts to the model (e.g., new Pydantic classes), follow these steps:

1. **Define the Model**:
    - Create a new class inheriting from ``FlyncBaseModel`` or another existing FLYNC class and, if necessary, ``UniqueName``.
    - Define fields with appropriate type hints and constraints.
    - Add validators for complex logic (e.g., cross-field validation).

2. **Integrate with Existing Models**:
    - Update related models to reference the new class (e.g., add the new class to a ``Union`` type in an existing model).
    - Ensure compatibility with existing validation logic.

3. **Update CLI Commands**:
    - If the new model affects configuration files, update commands like ``validate_all`` or ``generate_template`` to handle it.

4. **Add Tests**:
    - Write comprehensive tests for the new model, covering all fields and validators.
    - Include integration tests to ensure the new model works with existing components.

5. **Update Documentation**:
    - Add the new model to the :ref:`model_reference` for the model definition and to the :ref:`examples` with usage examples.
    - Update any relevant diagrams or examples (e.g., UML generation).

.. hint::
   When adding a new model, check for compatibility with existing YAML schemas to avoid breaking existing configurations.


Issue Reporting
---------------

If you encounter bugs or have feature requests:

- Check the issue tracker to avoid duplicates.
- Open a new issue with:

  - A clear title (e.g., ``Bug: YAML parsing fails with invalid syntax``).
  - A detailed description, including steps to reproduce, expected behavior, and actual behavior.
  - Relevant logs or screenshots.
  - Your environment (e.g., Python version, OS).

.. attention::
   Provide as much detail as possible in issue reports to help maintainers diagnose and resolve issues quickly.

Code of Conduct
---------------

Technica Engineering GmbH is committed to fostering an inclusive and respectful community. All contributors must adhere to the following principles:

- Be respectful and professional in all interactions.
- Avoid discriminatory language or behavior.
- Collaborate constructively, providing helpful feedback.

Violations may result in removal from the project.

License
-------

The FLYNC project is licensed under the GNU General Public License v2 (GPLv2). By contributing, you agree that your contributions will be licensed under GPLv2. See :ref:`license` for details.

.. hint::
   Include a copy of the GPLv2 license text in the repository root as ``LICENSE``. Ensure all contributors understand their contributions are licensed under GPLv2.



Contact
-------

.. include:: contact.rst