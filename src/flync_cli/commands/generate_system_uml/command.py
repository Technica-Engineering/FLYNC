"""The ``flync generate-system-uml`` command."""

from datetime import datetime, timezone
from pathlib import Path
from typing import Optional, cast

import typer

from flync.model.flync_model import FLYNCModel
from flync_cli.convert_puml import convert_puml as render_puml
from flync_cli.utils.console import console
from flync_cli.utils.workspace import VariantOpt, WorkspacePathArg, load_ecu, load_workspace

from .bus_view import parse_and_generate_bus_uml
from .common import ANNOTATION_FLAGS, ETHERNET_VIEWS, Annotation, DiagramView, RenderFormat, RootNode
from .ethernet import parse_and_generate_uml
from .footer import build_generation_info, closing_lines

app = typer.Typer()


NO_ETHERNET_REASON = "this workspace has no Ethernet interfaces and no switches - draw its CAN or LIN buses with --view can or --view lin instead"


def warn_nothing_to_diagram(vlan_id, view=DiagramView.ethernet.value):
    """Explain why the diagram would be empty, and write no file."""
    if view not in ETHERNET_VIEWS:
        reason = f"no {view.upper()} bus has an interface attached, so the diagram would be empty"
    elif vlan_id is not None:
        reason = f"no Ethernet interface or switch port carries VLAN {vlan_id}, so the diagram would be empty"
    else:
        reason = NO_ETHERNET_REASON
    console.print(f"[yellow]Warning: {reason}. No file written.[/yellow]")


def _reject_ethernet_options_on_bus_view(view, vlan_id, options):
    """The CAN and LIN views draw no Ethernet, so a VLAN filter or an Ethernet annotation there would silently do nothing."""
    ethernet_only = ["--vlan-id"] if vlan_id is not None else []
    ethernet_only.extend(ANNOTATION_FLAGS[option] for option in options)
    if ethernet_only:
        console.print(f"[red]{', '.join(ethernet_only)} only apply to the Ethernet views (ethernet, gptp, macsec), not to --view {view}.[/red]")
        raise typer.Exit(code=2)


class SingleEcuModel:
    """The workspace model for ``--node ECU``: that one ECU, with no system-level wiring."""

    def __init__(self, ecu):
        self.ecus = [ecu]
        self.multidrop_connections: list = []
        self.metadata = None

    def get_ecu_by_name(self, name):
        """Return the loaded ECU if *name* is its name, else ``None``."""
        return self.ecus[0] if self.ecus[0].name == name else None


def _reject_unsupported_node_options(single_ecu, view, target_ecu):
    """``--node ECU`` draws one ECU in an Ethernet view, so it does not combine with ``--target-ecu`` or a CAN/LIN view."""
    if single_ecu and (view.value not in ETHERNET_VIEWS or target_ecu):
        console.print(
            "[red]--node ECU draws the one ECU at PATH in an Ethernet view; it does not combine with --target-ecu or --view can/lin.[/red]"
        )
        raise typer.Exit(code=2)


def _load_model(path, single_ecu, variant):
    """Load the workspace at *path*, or with ``--node ECU`` just the one ECU there; return the workspace and the model to draw."""
    if single_ecu:
        loaded_ws, ecu = load_ecu(path)
        return loaded_ws, cast(FLYNCModel, SingleEcuModel(ecu))
    loaded_ws = load_workspace(path, variant)
    return loaded_ws, cast(FLYNCModel, loaded_ws.flync_model)


def _select_ecus(flync_model, single_ecu, target_ecu):
    """The ECUs to draw and the ECU-to-ECU connections between them; a single ECU or a target ECU has no wiring to others."""
    if single_ecu:
        return flync_model.ecus, []
    if target_ecu:
        target = flync_model.get_ecu_by_name(target_ecu)
        if target is None:
            known = ", ".join(sorted(ecu.name for ecu in flync_model.ecus))
            console.print(f"[yellow]Warning: no ECU named '{target_ecu}' in this workspace (available: {known}). No file written.[/yellow]")
            raise typer.Exit(code=0)
        return [target], []
    # Optional: a CAN/LIN-only workspace has no Ethernet topology.
    ethernet_topology = flync_model.topology.ethernet_topology
    return flync_model.ecus, (ethernet_topology.connections if ethernet_topology is not None else [])


def _default_output(view):
    """Where the diagram goes without ``--output``: one file per view, the Ethernet view under the plain name."""
    return "exports/uml/system_uml.puml" if view is DiagramView.ethernet else f"exports/uml/system_uml_{view.value}.puml"


def _write_output(uml_lines, output):
    """Write the diagram to *output*, creating its folder; exits 1 if it cannot be written. Returns the path."""
    output_path = Path(output)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    try:
        with output_path.open("w", encoding="utf-8") as f:
            f.write("\n".join(uml_lines))
    except OSError as e:
        console.print(f"[red]Error writing UML file {output_path}: {str(e)}[/red]")
        raise typer.Exit(code=1)
    console.print(f"[green]UML diagram generated at {output_path}[/green]")
    return output_path


def _render_output(output_path, output_format):
    """Render the .puml file to *output_format* next to it; exits 1 if PlantUML fails."""
    if not render_puml(str(output_path), output_format.value):
        console.print(f"[red]Error rendering {output_path} as {output_format.value}[/red]")
        raise typer.Exit(code=1)


OUTPUT, SCOPE, ANNOTATIONS = "Output", "Scope", "Annotations (Ethernet views)"


@app.command(
    help="Draw a workspace as a PlantUML diagram: the Ethernet topology by default, or its gPTP, MACsec, CAN or LIN view. "
    "Add --format png (or svg, pdf, html) to render a picture next to the .puml file; rendering needs Java (JRE 11+) on your PATH."
)
def generate_system_uml(
    path: WorkspacePathArg = None,  # noqa: S107 - Typer needs one parameter per command line option
    view: DiagramView = typer.Option(
        DiagramView.ethernet,
        "--view",
        help="What to draw: the Ethernet topology (ethernet), its gPTP time sync (gptp) or MACsec (macsec) on the same layout, "
        "or the CAN (can) or LIN (lin) buses",
    ),
    output_format: Optional[RenderFormat] = typer.Option(
        None,
        "--format",
        "-f",
        help="Also render the diagram to this format next to the .puml file (plantuml.jar is downloaded on first use)",
        rich_help_panel=OUTPUT,
    ),
    output: Optional[str] = typer.Option(
        None,
        "--output",
        "-o",
        help="Where to write the .puml file (default: exports/uml/system_uml.puml, or system_uml_<view>.puml for other views)",
        rich_help_panel=OUTPUT,
    ),
    no_generation_info: bool = typer.Option(
        False,
        "--no-generation-info",
        help="Omit the generation info box (time, FLYNC version, workspace hash), so the same workspace always yields the same file",
        rich_help_panel=OUTPUT,
    ),
    variant: VariantOpt = None,
    target_ecu: Optional[str] = typer.Option(
        None,
        "--target-ecu",
        help="Draw only this ECU (default: all ECUs)",
        rich_help_panel=SCOPE,
    ),
    vlan_id: Optional[int] = typer.Option(
        None,
        "--vlan-id",
        help="Draw only the interfaces and switch ports that carry this VLAN. Ethernet views only",
        rich_help_panel=SCOPE,
    ),
    node: Optional[RootNode] = typer.Option(
        None,
        "--node",
        "-n",
        help="Treat PATH as a single node instead of a workspace, like `flync validate --node`: with ECU, PATH is one ECU folder, "
        "only it is validated and drawn, with no ECU-to-ECU wiring. Ethernet views only",
        rich_help_panel=SCOPE,
    ),
    show_iface_info: bool = typer.Option(
        False, "--iface-info", help="Note each interface's VLANs, multicast groups and IP addresses", rich_help_panel=ANNOTATIONS
    ),
    show_qos: bool = typer.Option(False, "--qos-info", help="Note each interface's QoS (HTB) configuration", rich_help_panel=ANNOTATIONS),
    show_host_controllers: bool = typer.Option(
        False,
        "--host-controllers",
        help="Draw each switch's host controller inside the switch, linked to the switch's CPU port",
        rich_help_panel=ANNOTATIONS,
    ),
    show_compute_nodes: bool = typer.Option(
        False,
        "--compute-nodes",
        help="Draw each controller's compute nodes (nested to any depth) and virtual switches inside the controller, with their links",
        rich_help_panel=ANNOTATIONS,
    ),
):
    """Generate PlantUML diagram representing the system architecture with optional feature annotations."""
    single_ecu = node is RootNode.ecu
    _reject_unsupported_node_options(single_ecu, view, target_ecu)
    loaded_ws, flync_model = _load_model(path, single_ecu, variant)

    enabled = {
        Annotation.iface: show_iface_info,
        Annotation.qos: show_qos,
        Annotation.host_controllers: show_host_controllers,
        Annotation.compute_nodes: show_compute_nodes,
    }
    options = [annotation for annotation, on in enabled.items() if on]
    if view.value not in ETHERNET_VIEWS:
        _reject_ethernet_options_on_bus_view(view.value, vlan_id, options)

    ecus, connections = _select_ecus(flync_model, single_ecu, target_ecu)
    if view.value in ETHERNET_VIEWS:
        uml_lines, included_ecus = parse_and_generate_uml(flync_model, vlan_id, options, ecus, connections, view.value)
    else:
        uml_lines, included_ecus = parse_and_generate_bus_uml(flync_model, view.value, ecus)
    if not included_ecus:
        warn_nothing_to_diagram(vlan_id, view.value)
        raise typer.Exit(code=0)

    generated_at = datetime.now(timezone.utc).isoformat(timespec="seconds")
    info = None if no_generation_info else build_generation_info(loaded_ws, flync_model, vlan_id, target_ecu, options, generated_at, view.value)
    # Provenance and legend go just above @enduml.
    uml_lines[-1:-1] = closing_lines(view.value, info)

    output_path = _write_output(uml_lines, output or _default_output(view))
    if output_format is not None:
        _render_output(output_path, output_format)
