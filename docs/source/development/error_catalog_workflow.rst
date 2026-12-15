.. _error_catalog_workflow:

===============================
Error IDs and the Error Catalog
===============================

Every validation error and warning FLYNC raises carries a structured, globally unique id. The
code is the source of truth: :doc:`/error_catalog` is generated from the factory calls in
``src/`` and must never be edited by hand.

Which validator to put a rule in, and which severity to choose, is covered in
:doc:`validators_and_errors`. This page covers the ids themselves and the tooling that keeps
them unique and documented.

Error ID format
===============

.. code-block:: text

    FLYNC-<MODULE>-<SEVERITY>-<CATEGORY>-<NUMBER>      e.g.  FLYNC-ECU-MAJ-VAL-001

.. list-table::
   :header-rows: 1
   :widths: 15 85

   * - Segment
     - Values
   * - **MODULE**
     - Auto-resolved from the ``KEY`` variable in the calling domain package's ``__init__.py``.
       Declared today: ``ECU``, ``SIG``, ``SOM``, ``DIA``, ``TOP``, ``TSN``, ``SEC``, ``MET``,
       ``BUS``, ``INS``, ``PWR``, and ``VAR``. Packages without a ``KEY`` fall through to ``CMN``;
       ``flync.model.flync_model`` and ``version_migrators`` resolve to ``GEN``. Never pass it
       manually.
   * - **SEVERITY**
     - ``WARN``, ``MIN``, ``MAJ``, or ``FAT``, determined by the factory you call.
   * - **CATEGORY**
     - The code for the ``Category`` member you pass (see below).
   * - **NUMBER**
     - Three digits, zero-padded, unique across the whole codebase, monotonically increasing,
       and never reused.

The two category spellings differ: you write the *member*, and the id carries the *code*
(:mod:`flync.core.utils.exceptions`).

.. list-table::
   :header-rows: 1

   * - You pass
     - Id shows
   * - ``Category.VALUE_RANGE``
     - ``VAL``
   * - ``Category.REQUIRED``
     - ``REQ``
   * - ``Category.CONSISTENCY``
     - ``CONS``
   * - ``Category.UNIQUENESS``
     - ``UNIQ``
   * - ``Category.REFERENCE``
     - ``REF``
   * - ``Category.FORMAT``
     - ``FMT``
   * - ``Category.COMPATIBILITY``
     - ``COMP``
   * - ``Category.STRUCTURAL``
     - ``STRUCT``
   * - ``Category.LIFECYCLE``
     - ``LIFE``

Raising findings
================

Findings come from the factories in :mod:`flync.core.utils.exceptions`, never from a bare
``ValueError`` or ``assert``:

* ``err_minor``, ``err_major``, and ``err_fatal`` return a ``PydanticCustomError``. **Raise**
  the result.
* ``warn`` appends to the active warning list. **Do not raise** it; call it as a side effect.
* ``category`` and ``error_number`` are keyword-only and mandatory.
* Pass the message's values as context keyword arguments instead of building an f-string, so
  they reach the catalog entry. Name the offending value, not just the rule.
* The module code is resolved automatically and is never passed.

.. code-block:: python

    from flync.core.utils.exceptions import Category, err_major, warn

    # the offending object is rejected, loading continues: raise the returned PydanticCustomError
    raise err_major(
        "Port name '{port_name}' is not unique within ECU '{ecu_name}'",
        category=Category.UNIQUENESS,
        error_number="042",
        port_name=port_name,
        ecu_name=ecu_name,
    )

    # field stays usable: warn() is a side effect, do NOT raise it
    warn(
        "Deprecated field '{field}' used",
        category=Category.LIFECYCLE,
        error_number="099",
        field=field,
    )

Adding a new error
==================

.. code-block:: bash

    flync errors get-next-number    # 1. claim the next free number
    # 2. use it in your err_*/warn call with category=Category.<NAME>, error_number="<NNN>"
    flync errors sync               # 3. bring the tree back in step

``sync`` is the one command that does everything. It renumbers any error number your branch
collided with (keeping the number for the call site that already exists on the base branch and
rewriting the ``FLYNC-...`` ids your tests pin), regenerates ``error_catalog.rst`` from the
code, and thereby drops entries for errors that no longer exist.

Negative tests pin the exact id with ``assert_single_error`` or ``assert_single_warning``; see
:doc:`validators_and_errors`.

CLI commands
============

.. code-block:: bash

    flync errors get-next-number     # Print the next free globally unique error number
    flync errors validate-catalog    # Check code vs. error_catalog.rst drift (exits 1 on mismatch)
    flync errors generate-catalog    # (Re)generate error_catalog.rst from code
    flync errors fix-numbers         # Renumber duplicate error numbers introduced by this branch
    flync errors sync                # fix-numbers + generate-catalog in one step (the pipeline entry point)
    flync errors sync --check        # Same, but writes nothing and exits 1 if anything would change

``generate-catalog`` and ``validate-catalog`` remain for the narrower jobs of rendering only and
checking only.

``fix-numbers`` and ``sync`` accept ``--base <ref>`` to name the branch a duplicate is judged
against. Without it, they use ``CI_MERGE_REQUEST_TARGET_BRANCH_NAME`` or ``GITHUB_BASE_REF``,
then ``origin/main``. CI needs an unshallow checkout (``fetch-depth: 0``) for that lookup to
work. When no base can be resolved, the keeper is picked by file order instead, which may
renumber the older error.

Key files
=========

.. list-table::
   :header-rows: 1

   * - File
     - Role
   * - ``src/flync/core/utils/exceptions.py``
     - ``Severity`` and ``Category`` enums, the ``err_minor``/``err_major``/``err_fatal``/``warn``
       factories, and ``compose_error_id``
   * - ``src/flync_cli/commands/errors.py``
     - CLI commands (``get-next-number``, ``validate-catalog``, ``generate-catalog``,
       ``fix-numbers``, and ``sync``)
   * - ``src/flync_cli/utils/errors.py``
     - AST-based static scanner (``scan_error_calls``), catalog renderer, and drift validator
   * - ``src/flync_cli/utils/error_renumber.py``
     - Duplicate-number fixer: git base-branch lookup, renumber plan, id propagation, and
       ``sync_catalog``
   * - ``docs/source/error_catalog.rst``
     - Generated Sphinx-Needs catalog (do not edit by hand)
