import re
import sys
from pathlib import Path

from pydantic import ValidationError
from rich.console import Console
from rich.table import Table

from flync.sdk.workspace.flync_workspace import FLYNCWorkspace

PROJECT_BASE = Path(__file__).resolve().parent.parent
EXAMPLES_DIR = PROJECT_BASE / "examples"
EXAMPLES_VALIDATION_ERRORS = {}
ANSI_ESCAPE_RE = re.compile(r"\x1b\[[0-9;]*m")
console = Console(force_terminal=True)


def sanitize_error_message(error_msg: str) -> str:
    return ANSI_ESCAPE_RE.sub("", error_msg)


def add_errors_to_report(
    examples_errors_report,
    example_name: str,
    exc: Exception,
):
    example_errs = []

    if isinstance(exc, ValidationError):
        for err in exc.errors():
            location = ".".join(str(p) for p in err.get("loc", []))
            err_type = err.get("type", "")
            msg = err.get("msg", "")
            ctx = ", ".join(f"{k}={v}" for k, v in err.get("ctx", {}).items())
            example_errs.append([err_type, msg, location, ctx])
    else:
        # Generic exception handling
        location = ""
        err_type = type(exc).__name__
        msg = sanitize_error_message(str(exc))
        ctx = None
        example_errs.append([err_type, msg, location, ctx])

    examples_errors_report[example_name] = example_errs
    return examples_errors_report


def render_validation_errors() -> None:
    """
    Display FLYNC project validation errors as a table.
    """

    for example_name, example_errs in EXAMPLES_VALIDATION_ERRORS.items():
        table = Table(
            title=f"[bold]{example_name}[/bold] example errors",
            show_lines=True,
        )
        table.add_column("Num.", justify="right")
        table.add_column("Error Type", style="red")
        table.add_column("Message", style="yellow")
        table.add_column("Location", style="cyan")
        table.add_column("Context", style="green")

        for idx, error_row in enumerate(example_errs, 1):
            table.add_row(str(idx), *error_row)

        console.print(table)


for example_dir in list(EXAMPLES_DIR.iterdir()):
    if not example_dir.is_dir:
        continue

    console.print(
        f"[italic green]Validating example {example_dir.name}[/italic green]"
    )

    try:
        loaded_ws = FLYNCWorkspace.load_workspace(
            "flync_example", example_dir.resolve()
        )
    except Exception as e:
        console.print(
            f"[bold red]Validation of example {example_dir.name} failed![/bold red]"
        )
        EXAMPLES_VALIDATION_ERRORS = add_errors_to_report(
            EXAMPLES_VALIDATION_ERRORS, example_dir.name, e
        )

render_validation_errors()

if len(EXAMPLES_VALIDATION_ERRORS) == 0:
    sys.exit(0)
else:
    sys.exit(1)
