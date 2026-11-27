# AGENTS.md — flync.core

`src/flync/core/` — foundational base classes, annotations, datatypes, and utilities used by all domain models:

| Subpackage | Contents | Description |
|---|---|---|
| `base_models/` | `FLYNCBaseModel`, `DictInstances`/`ListInstances`/`BaseRegistry` | Pydantic v2 base model and collection management classes |
| `annotations/` | `External`, `Implied`, `Reference` | Field annotations controlling YAML load/resolve behavior |
| `datatypes/` | `BitRange`, `Ethertype`, `ValueRange`, `ValueTable`, IP/MAC address types | Low-level data types used across the library |
| `utils/` | `exceptions`, `exceptions_handling`, `base_utils`, `multicast/` (`multicast_paths`, `group_membership_handlers`), `model_mixins/` (`AccessorMixin`, `BindingMixin`, `MulticastMixin`, `FLYNCModelProtocol`) | Error factories and the validation policy, shared helpers, multicast path computation and group membership, and the mixins `FLYNCModel` inherits (accessors, deployment binding, multicast wiring) |
| `validators/` | `generic` (`validate_list_items_unique`, `none_to_empty_list`, `validate_or_remove`), `address`, `app_references`, `bit_ranges`, `connection_compatibility`, `forwarder`, `interface`, `j1939`, `state_management`, `traffic_classes` | Reusable validators referenced from `Annotated[...]` and `@model_validator` bodies |
| `version_migrators/` | `_base` (`FLYNCMigration`, `MigrationRegistry`, `@migration`), `engine` (`MigrationEngine`, `Migrator`), `history`, `migrations/`, `legacy_controller_check` | Workspace schema migrations: contract, engine, history manifest and the concrete migrations (see `docs/source/development/schema_migrations.rst`) |

`flync.core.utils.exceptions` is where the error factories (`err_minor`/`err_major`/`err_fatal`/`warn`) and `compose_error_id` live. See `docs/source/development/error_catalog_workflow.rst` for how to raise errors.
