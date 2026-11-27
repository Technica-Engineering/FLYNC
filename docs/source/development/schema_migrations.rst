.. _schema_migrations_workflow:

=================
Schema Migrations
=================

Every breaking change to the workspace format ships with a migration, so workspaces recorded by
an older FLYNC can be brought forward with ``flync migrate``. Migrations transform the raw parsed
YAML (plain dicts keyed by workspace-relative URI) before Pydantic validation runs.

This page is the contributor workflow. How migrations run at load time, their safety guarantees,
``migration_mode``, and the API are described in :doc:`/flync_reference/sdk_core/migrations`.

What counts as breaking
=======================

A change is breaking when a workspace that loaded cleanly on the previous release fails to load,
loses data, or loads with a different meaning. Typical cases:

* renaming, moving, or removing a field;
* changing a field's type or shape (scalar to list, dict to list, unit change);
* adding a required field without a default;
* moving data to another file or changing the file/folder layout;
* changing a discriminator value or enum literal.

A new optional field with a default is not breaking.

Adding a migration
==================

#. Create ``src/flync/core/version_migrators/migrations/v<from>_to_<to>_<slug>.py`` (e.g.
   ``v0_14_to_0_15_pdu_ref.py``) with a ``FLYNCMigration`` subclass decorated with
   ``@migration``, and import it in ``migrations/__init__.py``. The import is what registers it.
   The commented template at the bottom of that ``__init__.py`` is the starting point.
#. Set the class attributes:

   * ``unique_id``: a stable snake_case id. It is written to every migrated workspace's
     ``.flync/migrations/history.yaml``, so it never changes once released.
   * ``target_version``: the PEP 440 release that ships the change (the upcoming release, e.g.
     ``"0.15.0"``). Only one migration per ``target_version`` is allowed; if the release
     already has one, extend that class.
   * ``description``: one line, shown by ``flync migrate --dry-run``.
   * ``error_ids``: the ``FLYNC-...`` ids the old shape raises on the new release.

#. Implement ``apply(documents)``, mutating ``documents`` in place:

   * **Idempotent:** running it on already-migrated documents changes nothing. An interrupted
     run re-applies the whole chain.
   * **Defensive about input:** skip documents that are not dicts and keys that are absent,
     since any workspace older than ``target_version`` can reach it.
   * **Data only:** never import model classes and never touch the filesystem. The engine
     writes changed documents, the history, and the version stamp.

#. Optionally implement ``should_apply(documents)`` as a cheap check that the old shape is
   present. It must not raise; an exception aborts the migration run.
#. Test it in ``tests/unit_test/core/`` with an isolated registry (``MigrationRegistry.new()``),
   never the global one: feed old-shape documents to ``MigrationEngine.apply``, assert the new
   shape, then apply again and assert nothing changed. Where practical, also load the migrated
   documents into the model and assert no errors.
#. Document it: add the change to :doc:`/model_change_history`, naming the migration's
   ``unique_id``, and to :doc:`/release_notes`.

An example migration class is shown in :doc:`/flync_reference/sdk_core/migrations`.

Rules that never change
=======================

* ``LOWEST_SUPPORTED_VERSION`` in ``version_migrators/_base.py`` only ever increases, and only
  when a release drops the migration path from older workspaces.
* Never edit ``.flync/migrations/history.yaml`` in a workspace by hand.

Key files
=========

.. list-table::
   :header-rows: 1

   * - File
     - Role
   * - ``src/flync/core/version_migrators/_base.py``
     - ``FLYNCMigration`` contract, ``MigrationRegistry``, ``@migration`` decorator, and
       ``LOWEST_SUPPORTED_VERSION``
   * - ``src/flync/core/version_migrators/engine.py``
     - ``MigrationEngine`` (version classification, chain, and transform), ``Migrator`` (check,
       run, and stamp), and the load-time ``apply_migration_policy``
   * - ``src/flync/core/version_migrators/history.py``
     - The ``.flync/migrations/history.yaml`` manifest
   * - ``src/flync/core/version_migrators/migrations/``
     - Concrete migrations, registered on import
   * - ``src/flync_cli/commands/migrate.py``
     - ``flync migrate <path>`` (``--dry-run`` and ``--init``)
