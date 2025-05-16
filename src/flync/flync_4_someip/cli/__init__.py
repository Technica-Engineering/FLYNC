"""this module defines the cli of flync"""

import importlib
import json
import logging
import pkgutil
import subprocess
import traceback
import typing
from importlib.metadata import metadata
from importlib.metadata import version as pkg_version

import click
import pydantic
import pydantic_yaml
from prettytable import PrettyTable

import flync
import flync.flync_4_someip
from flync.flync_4_someip.generators.base_generator import BaseGenerator

@click.group
@click.option(
    "--log-level",
    type=click.Choice(["debug", "info", "warning", "error"]),
    default="warning",
)
def cli(log_level: str = "warning"):
    """the main cli-grop"""
    loglevel_to_set = getattr(logging, log_level.upper())
    logging.basicConfig(level=loglevel_to_set, handlers=[logging.StreamHandler()])
    logging.getLogger("flync").setLevel(loglevel_to_set)

@cli.command
def info():
    """returns basic package info about this module"""
    click.echo(metadata("flync_4_someip"))


@cli.command
def version():
    """returns the version of the module"""
    click.echo(f"flync {pkg_version('flync_4_someip')}")


@cli.command
@click.option("--extra-index-url", type=click.STRING)
def plugins(extra_index_url=None):
    """
    show an overview of all the installed plugins
    """
    pip_cmd = ["pip", "list", "--outdated", "--format=json"]
    if extra_index_url:
        pip_cmd.append(f"--extra-index-url={extra_index_url}")
    outdated_plugins = json.loads(subprocess.check_output(pip_cmd))
    outdated_plugins = {p["name"]: p for p in outdated_plugins}
    modules = list(pkgutil.iter_modules(flync.__path__, flync.__name__ + "."))
    discovered_plugins = {
        name: importlib.import_module(name) for _finder, name, _ispkg in modules
    }
    if not discovered_plugins:
        click.echo("No plugin installed")
        return
    table = PrettyTable()
    table.align = "l"
    table.field_names = ["Flync Plugin", "Installed", "Update", "Summary"]
    for plugin_name in map(lambda p: p.split(".")[-1], discovered_plugins.keys()):
        outdated = outdated_plugins.get(plugin_name, "latest")
        plugin_version = pkg_version(plugin_name)
        plugin_metadata = metadata(plugin_name)
        plugin_summary = plugin_metadata.get_all("Summary")[0]
        table.add_row([plugin_name, plugin_version, outdated, plugin_summary])
    click.echo(table)


# TODO: recursive lookup of subclasses is better
def recursive_subclasses(
    cls: typing.Type[typing.Any],
) -> typing.List[typing.Type[typing.Any]]:
    return list(
        set(cls.__subclasses__()).union(
            [s for c in cls.__subclasses__() for s in recursive_subclasses(c)]
        )
    )


TARGET_TYPES_BY_KEY = {s.__name__: s for s in recursive_subclasses(pydantic.BaseModel)}


@cli.command("validate")
@click.pass_context
@click.option(
    "-f", "flync_file", type=click.Path(exists=True, dir_okay=False, resolve_path=True)
)
@click.option(
    "-t",
    "target_type",
    type=click.Choice([t.__name__ for t in TARGET_TYPES_BY_KEY.values()]),
    help="a explicit flync-type to validate the provided file against",
)
def validate(ctx, flync_file: str, target_type: str = None):
    """
    validates a provided flync-file
    """
    target_type = (
        TARGET_TYPES_BY_KEY.get(target_type)
        or typing.Union[tuple(TARGET_TYPES_BY_KEY.values())]
    )
    click.echo(f"target type {target_type}")
    try:
        document = pydantic_yaml.parse_yaml_file_as(target_type, flync_file)
        click.echo(f'document of type "{type(document).__name__}" parsed successfully')
    except Exception as e:
        click.echo(
            f"an exception occured when trying to parse provided flync-document {flync_file}",
            err=True,
        )
        click.echo(traceback.format_exc())
        raise click.Abort()


@cli.group()
@click.pass_context
@click.option(
    "-f", "flync_file", type=click.Path(exists=True, dir_okay=False, resolve_path=True)
)
@click.option(
    "-t",
    "target_type",
    type=click.Choice([t.__name__ for t in TARGET_TYPES_BY_KEY.values()]),
    help="a explicit flync-type to validate the provided file against",
)
def generate(ctx, **kwargs):
    """
    validates a provided flync-file
    """
    pass


for _subclass in recursive_subclasses(BaseGenerator):
    try:
        _subclass.register_cli_command(generate)
    except Exception:
        print(f"an error occured when trying to call register_subclass of {_subclass}")
        traceback.print_exc()
