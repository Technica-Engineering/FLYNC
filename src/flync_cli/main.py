"""Assembles the FLYNC Typer application and its sub-commands."""

from importlib import metadata

import typer
from rich import print as rprint

from flync_cli.commands.config import app as config_app
from flync_cli.commands.errors import app as errors_app
from flync_cli.commands.filetree import app as filetree_app
from flync_cli.commands.generate_system_uml import app as generate_uml
from flync_cli.commands.info import app as info_app
from flync_cli.commands.migrate import app as migrate_app
from flync_cli.commands.schema import app as schema_app
from flync_cli.commands.validate import app as validate_app
from flync_cli.commands.variants import app as variants_app

app = typer.Typer(
    help="FLYNC CLI tool for validating the model, visually displaying the relevant information and generating system UML diagrams",
    add_completion=True,
    no_args_is_help=True,
)

app.add_typer(validate_app)
app.add_typer(info_app, name="info")
app.add_typer(filetree_app)
app.add_typer(schema_app)
app.add_typer(generate_uml)
app.add_typer(config_app, name="config")
app.add_typer(migrate_app)
app.add_typer(errors_app, name="errors")
app.add_typer(variants_app, name="variants")


@app.callback(invoke_without_command=True)
def main(
    ctx: typer.Context,
    version: bool = typer.Option(
        False,
        "--version",
        help="Show the installed version of FLYNC.",
    ),
):
    """Handle global options like --version."""
    if version and ctx.invoked_subcommand is None:
        version_str = metadata.version("flync")
        rprint(f"[green]Version: {version_str}[/green]")
        raise typer.Exit(code=0)


if __name__ == "__main__":
    app()
