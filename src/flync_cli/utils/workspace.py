"""Session-persisted workspace path (``flync config``) and workspace loading shared by every command."""

import json
from pathlib import Path
from typing import Optional, cast

import platformdirs
import typer
from rich.markup import escape
from typing_extensions import Annotated

from flync.model.flync_4_ecu import ECU
from flync.sdk.context.diagnostics_result import DiagnosticsResult
from flync.sdk.helpers.validation_helpers import validate_external_node, validate_workspace, workspace_has_variability
from flync.sdk.workspace.flync_workspace import FLYNCWorkspace
from flync_cli.utils.console import print_error

CONFIG_DIR = Path(platformdirs.user_config_dir("FLYNC"))
CONFIG_FILE = CONFIG_DIR / "cli.json"

WorkspacePathArg = Annotated[
    Optional[str],
    typer.Argument(help="Path to the FLYNC config directory. Defaults to the path stored with `flync config set`."),
]

VariantOpt = Annotated[
    Optional[str],
    typer.Option(
        "--variant",
        "-V",
        help="Product variant to resolve a workspace with a variability/ folder for. Defaults to the feature model's default_variant.",
    ),
]


def _read_config() -> dict:
    """Return the persisted CLI configuration, or an empty dict if none exists or it cannot be parsed."""
    if not CONFIG_FILE.exists():
        return {}
    try:
        return json.loads(CONFIG_FILE.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, OSError):
        return {}


def _write_config(data: dict) -> None:
    """Save a workspace config to a txt-file."""
    CONFIG_DIR.mkdir(parents=True, exist_ok=True)
    CONFIG_FILE.write_text(json.dumps(data, indent=2), encoding="utf-8")


def get_stored_workspace_path() -> Optional[str]:
    """Return the workspace path stored by ``flync config set``, or ``None`` if none is stored."""
    return _read_config().get("workspace_path")


def set_stored_workspace_path(path: str) -> None:
    """Persist *path* as the workspace path used when a command omits its ``path`` argument."""
    data = _read_config()
    data["workspace_path"] = path
    _write_config(data)


def clear_stored_workspace_path() -> None:
    """Forget the stored workspace path."""
    data = _read_config()
    data.pop("workspace_path", None)
    _write_config(data)


def resolve_workspace_path(path: Optional[str]) -> Path:
    """
    Resolve the workspace path a command should use.

    An explicit *path* always wins; otherwise fall back to the path stored via ``flync config set``. Exits 1 with a
    clear message when neither is available or the resolved path does not exist.
    """

    raw = path or get_stored_workspace_path()
    if raw is None:
        print_error("No path given and no workspace configured.", "Pass a path, or store one with `flync config set <path>`.")
        raise typer.Exit(code=1)

    resolved = Path(raw).resolve()
    if not resolved.exists():
        print_error(f"Path does not exist: {escape(str(resolved))}")
        raise typer.Exit(code=1)

    return resolved


_NAMES_IN_MESSAGES = 10
"""Variant names an error message lists before it abbreviates the rest."""


def _require_declared_variant(resolved: Path, result: DiagnosticsResult, variant: str) -> None:
    """Exit 1 with a message when *variant* is requested but the workspace has no such variant."""

    if not workspace_has_variability(resolved):
        print_error(
            f"Unknown variant '{escape(variant)}': the workspace defines no variants.",
            "Remove --variant, or add a variability/ folder that declares the product variants.",
        )
        raise typer.Exit(code=1)

    variability = result.workspace.variability if result.workspace is not None else None
    if variability is None:
        # the variability model itself is broken; `flync validate` reports the findings
        return

    names = variability.variant_names()
    if variant in names:
        return
    if not names:
        print_error(f"Unknown variant '{escape(variant)}': the variability model declares no variants.", "Declare the variants in variability/.")
    else:
        listed = ", ".join(names[:_NAMES_IN_MESSAGES])
        if len(names) > _NAMES_IN_MESSAGES:
            listed += f", ... ({len(names):,} in total; see 'flync variants list')"
        print_error(f"Unknown variant '{escape(variant)}'.", f"Available variants: {escape(listed)}.")
    raise typer.Exit(code=1)


def load_workspace(path: Optional[str], variant: Optional[str] = None) -> FLYNCWorkspace:
    """
    Resolve *path* (or the stored one), validate the workspace there, and return it - or exit 1 with a message.

    A workspace with a ``variability/`` folder is resolved for *variant*, or for its default variant when *variant* is ``None``.
    """
    resolved = resolve_workspace_path(path)
    result = validate_workspace(resolved, variant=variant)

    if variant is not None:
        _require_declared_variant(resolved, result, variant)

    if result.workspace is None:
        print_error("The workspace could not be loaded.", "Run `flync validate` to see why.")
        raise typer.Exit(code=1)

    return result.workspace


def load_ecu(path: Optional[str]) -> tuple[FLYNCWorkspace, ECU]:
    """
    Validate the ECU folder at *path* on its own, like ``flync validate <path> --node ECU``, and return its workspace and model.

    Nothing outside that folder is read, so there is no system topology around it. Exits 1 with a message when the ECU does not validate.
    """
    resolved = resolve_workspace_path(path)
    result = validate_external_node(ECU, resolved)
    if result.workspace is None or result.model is None:
        print_error(f"⚠️ [bold red] The ECU at {resolved} does not validate. Check it with `flync validate {resolved} --node ECU`.[/bold red]")
        raise typer.Exit(code=1)

    return result.workspace, cast(ECU, result.model)
