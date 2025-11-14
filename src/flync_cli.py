import logging
import os
import tomllib
from pathlib import Path
from typing import List, Optional

import typer
import yaml
from pydantic import ValidationError
from rich import print as rprint
from rich.console import Console
from rich.panel import Panel

from _templates.generate_template import *
from flync.flync_4_ecu.ecu import Ecu
from flync.flync_4_metadata.info import Information
from flync.flync_4_someip.service_interface import (
    SDConfig,
    ServiceInterface,
    SomeIPConfig,
)
from flync.flync_4_topology.system_topology import SystemTopology
from flync.flync_model import FlyncModel
from utils.model_registry import MODEL_REGISTRY, UNIQUE_REGISTRY
from utils.flync_config_loader import load_flync_config

app = typer.Typer(
    help="FLYNC CLI tool for generation of configuration templates and configuration validation.",
    context_settings={"allow_extra_args": True},
)
console = Console()
logger = logging.getLogger(__name__)


def load_yaml(file_path: Path):
    """Load and parse a YAML file."""
    try:
        with file_path.open("r", encoding="utf-8") as f:
            return yaml.safe_load(f)
    except yaml.YAMLError as e:
        console.print(f"[red]Error parsing YAML file {file_path}: {e}[/red]")
        raise typer.Exit(code=1)


def load_toml(file_path: Path) -> Optional[str]:
    """Load and parse the version from a TOML file."""
    try:
        with file_path.open("rb") as f:
            toml_data = tomllib.load(f)
            version = toml_data.get("project", {}).get("version")
            if not version:
                console.print(f"[red]No [project][version] found in {file_path}[/red]")
                raise typer.Exit(code=1)
            return version
    except tomllib.TOMLDecodeError as e:
        console.print(f"[red]Error parsing TOML file {file_path}: {e}[/red]")
        raise typer.Exit(code=1)
    except FileNotFoundError:
        console.print(f"[red]TOML file {file_path} does not exist.[/red]")
        raise typer.Exit(code=1)
    except Exception as e:
        console.print(f"[red]Error reading TOML file {file_path}: {str(e)}[/red]")
        raise typer.Exit(code=1)


def load_ecus(config_dir: Path) -> List[Ecu]:
    """Load all ECU configurations from their respective directories."""
    ecus_dir = config_dir / "ecus"
    ecus = []
    if not ecus_dir.is_dir():
        console.print(f"[red]ECUs directory {ecus_dir} does not exist.[/red]")
        raise typer.Exit(code=1)

    for ecu_path in ecus_dir.iterdir():
        if ecu_path.is_dir():
            try:
                ecu = Ecu.load_from_folder(ecu_path.name, config_dir)
                ecus.append(ecu)
                console.print(f"[green]Successfully loaded ECU: {ecu.name}[/green]")
            except ValidationError as e:
                console.print(
                    f"[red]Validation error in ECU {ecu_path.name}: {e}[/red]"
                )
                raise typer.Exit(code=1)
            except Exception as e:
                console.print(f"[red]Error loading ECU {ecu_path.name}: {str(e)}[/red]")
                raise typer.Exit(code=1)
    return ecus


def load_service_interfaces(config_dir: Path) -> List[ServiceInterface]:
    """Load SOME/IP service interfaces."""
    someip_path = config_dir / "someip"
    service_interfaces = []
    if someip_path.exists():
        yaml_files = list(someip_path.glob("*.yaml")) + list(someip_path.glob("*.yml"))
        logger.info(f"Found SOME/IP files: {[f.name for f in yaml_files]}")
        for file in yaml_files:
            try:
                data = load_yaml(file)
                service_interface = ServiceInterface.model_validate(data)
                service_interfaces.append(service_interface)
                logger.info(f"Parsed Service Interface: {service_interface}")
            except ValidationError as e:
                console.print(
                    f"[red]Validation error in SOME/IP file {file}: {e}[/red]"
                )
                raise typer.Exit(code=1)
    return service_interfaces


def load_metadata(config_dir: Path) -> Information:
    """Load metadata from the configuration directory."""
    try:
        info = Information.load_from_folder(config_dir)
        console.print(f"[green]Successfully loaded Metadata[/green]")
        return info
    except ValidationError as e:
        console.print(f"[red]Validation error in Metadata: {e}[/red]")
        raise typer.Exit(code=1)
    except Exception as e:
        console.print(f"[red]Error loading Metadata: {str(e)}[/red]")
        raise typer.Exit(code=1)


@app.callback(invoke_without_command=True)
def main(
    ctx: typer.Context,
    version: bool = typer.Option(
        False, "--version", help="Show the version from pyproject.toml"
    ),
    toml_path: str = typer.Option(
        "pyproject.toml", "--toml-path", help="Path to pyproject.toml file"
    ),
):
    """Handle global options like --version."""
    if version and ctx.invoked_subcommand is None:
        version_str = load_toml(Path(toml_path))
        console.print(f"[green]Version: {version_str}[/green]")
        raise typer.Exit(code=0)


@app.command(help="Validate a single ECU configuration from its directory.")
def validate_ecu(
    ecu_name: str = typer.Argument(
        ..., help="Name of the ECU to validate (directory name under ecus/)"
    ),
    config_dir: str = typer.Option(
        "./configs",
        "--config-dir",
        help="Root directory containing ecus/ and topology.yaml",
    ),
    verbose: bool = typer.Option(
        False,
        "--verbose",
        "-v",
        help="Show detailed output including Pydantic model details",
    ),
    quiet: bool = typer.Option(
        False, "--quiet", "-q", help="Suppress non-error output"
    ),
):
    """Validate a single ECU configuration."""
    config_dir = Path(config_dir)
    try:
        ecu = Ecu.load_from_folder(ecu_name, config_dir)
        if not quiet:
            console.print(f"[green]ECU {ecu_name} validated successfully![/green]")
        if verbose and not quiet:
            console.print(Panel(str(ecu), title=f"ECU {ecu_name} Details"))
        return ecu
    except ValidationError as e:
        console.print(f"[red]ECU validation failed for {ecu_name}:[/red]")
        console.print(str(e))
        raise typer.Exit(code=1)
    except Exception as e:
        console.print(f"[red]Error loading ECU {ecu_name}: {str(e)}[/red]")
        raise typer.Exit(code=1)


@app.command(help="Validate the system topology configuration.")
def validate_topology(
    config_dir: str = typer.Option(
        "./configs", "--config-dir", help="Root directory containing topology.yaml"
    ),
    verbose: bool = typer.Option(
        False,
        "--verbose",
        "-v",
        help="Show detailed output including Pydantic model details",
    ),
    quiet: bool = typer.Option(
        False, "--quiet", "-q", help="Suppress non-error output"
    ),
):
    """Validate the system topology configuration."""
    config_dir = Path(config_dir)
    try:
        topology = SystemTopology.load_from_folder(config_dir)
        if not quiet:
            console.print(f"[green]Topology validated successfully![/green]")
        if verbose and not quiet:
            console.print(Panel(str(topology), title="Topology Details"))
        return topology
    except ValidationError as e:
        console.print(
            f"[red]Topology validation failed for {config_dir / 'topology.yaml'}:[/red]"
        )
        console.print(str(e))
        raise typer.Exit(code=1)
    except Exception as e:
        console.print(f"[red]Error loading topology: {str(e)}[/red]")
        raise typer.Exit(code=1)


@app.command(
    help="Validate all ECUs, topology, service interfaces, and metadata in the configuration directory."
)
def validate_all(
    config_dir: str = typer.Option(
        "./configs",
        "--config-dir",
        help="Root directory containing configuration files",
    ),
    verbose: bool = typer.Option(False, "--verbose", "-v", help="Show detailed output"),
    quiet: bool = typer.Option(
        False, "--quiet", "-q", help="Suppress non-error output"
    ),
):
    """Validate all ECUs, topology, service interfaces, and metadata."""
    config_dir = Path(config_dir)
    try:
        # Load ECUs
        ecus = load_ecus(config_dir)

        # Load topology
        topology = SystemTopology.load_from_folder(config_dir)

        # Load service interfaces
        service_interfaces = load_service_interfaces(config_dir)
        someip_config = SomeIPConfig(
            services=service_interfaces,
            sd_config=SDConfig(ip_address="224.224.224.255"),
        )

        # Load metadata
        info = load_metadata(config_dir)

        # Create and validate FlyncModel
        conf_model = FlyncModel.build_model(ecus, topology, info, someip_config)

        if not quiet:
            console.print(f"[green]Full model validated successfully![/green]")
            console.print(f"SOME/IP Services: {conf_model.someip_config}")
            if verbose:
                console.print(Panel(str(conf_model), title="Flync Model Details"))
        return conf_model
    except ValidationError as e:
        console.print(f"[red]Model validation failed: {e}[/red]")
        raise typer.Exit(code=1)
    except Exception as e:
        console.print(f"[red]Error validating model: {str(e)}[/red]")
        raise typer.Exit(code=1)


@app.command(help="List all ECUs in the configuration directory.")
def list_ecus(
    config_dir: str = typer.Option(
        "./configs",
        "--config-dir",
        help="Root directory containing configuration files",
    ),
):
    """List all ECUs in the configuration directory."""
    config_dir = Path(config_dir)
    ecus_dir = config_dir / "ecus"
    if not ecus_dir.is_dir():
        console.print(f"[red]ECUs directory {ecus_dir} does not exist.[/red]")
        raise typer.Exit(code=1)

    ecus = [d.name for d in ecus_dir.iterdir() if d.is_dir()]
    if not ecus:
        console.print("[yellow]No ECUs found in the configuration directory.[/yellow]")
    else:
        console.print("[blue]Available ECUs:[/blue]")
        for ecu in ecus:
            console.print(f"- {ecu}")


@app.command(help="Generate a sample YAML template for an entity.")
def generate_template(
    entity: str = typer.Argument(
        ...,
        help="Entity to generate template for (controller, ecu_ports, switch, internal_topology, someip_deployment, system_topology, someip)",
    ),
    output: str = typer.Option(
        "exports/generated_templates/template.yaml",
        "--output",
        "-o",
        help="Output file path",
    ),
):
    # Ensure the output directory exists
    output_dir = os.path.dirname(output)
    os.makedirs(output_dir, exist_ok=True)

    """Generate a sample YAML template for an entity."""
    comment = (
        "# This is a generated YAML template. Add your own configuration parameters\n"
    )
    output_path = Path(output)
    if entity.lower() == "controller":
        template = controller_template
        comment = (
            comment
            + "# Add/Remove as many controller interfaces, virtual interfaces, Multicast and PTP Ports as your controller demands.\n"
        )
    elif entity.lower() == "ecu_ports":
        template = ecu_ports_template
        comment = comment + "# Add/Remove as many ECU ports as your ECU demands.\n"
    elif entity.lower() == "switch":
        template = switch_template
        comment = (
            comment
            + "# Add/Remove as many switch ports, VLANs, Multicast groups, PTP Ports, streams and traffic classes as your Switch demands.\n"
        )
    elif entity.lower() == "internal_topology":
        template = internal_topology_template
        comment = (
            comment
            + "# Add/Remove as many internal connections of the right type as your ECU demands.\n"
        )
    elif entity.lower() == "system_topology":
        template = system_topology_template
        comment = (
            comment + "# Add/Remove as many external connections System demands.\n"
        )
    elif entity.lower() == "someip":
        template = someip_template
        comment = comment + "# Add/Remove as many services the System demands.\n"
    elif entity.lower() == "someip_deployment":
        template = someip_deployment_template
        comment = (
            comment + "# Add/Remove services deployed on each ECU in the System.\n"
        )
    else:
        console.print(
            f"[red]Unknown entity: {entity}. Use 'flync generate-template --help' to check your options.[/red]"
        )
        raise typer.Exit(code=1)

    yaml_content = yaml.dump(template, sort_keys=False, default_flow_style=False)
    final_content = comment + yaml_content

    with output_path.open("w", encoding="utf-8") as f:
        f.write(final_content)
    console.print(f"[green]Example {entity} template generated at {output}[/green]")


@app.command(help="Generate a sample ECU configuration directory")
def generate_ecu(
    ecu_name: str = typer.Argument(..., help="Name of the ECU directory to create"),
    output: str = typer.Option(
        "exports/generated_ecus",
        "--output",
        "-o",
        help="Output directory for the ECU folder",
    ),
):
    # Ensure the output directory exists
    output_dir = os.path.dirname(output)
    os.makedirs(output_dir, exist_ok=True)

    """Generate an ECU directory with a correct FLYNC structure."""
    output_dir = Path(output) / ecu_name
    controllers_path = Path(output_dir) / "controllers"
    ports_path = Path(output_dir) / "ports"
    switches_path = Path(output_dir) / "switches"
    topology_path = Path(output_dir) / "internal_topology"
    someip_path = Path(output_dir) / "someip"
    someip_deployment_path = Path(output_dir) / "someip_deployment"
    metadata_file = Path(output_dir) / "info.yaml"

    if output_dir.exists():
        console.print(f"[red]ECU directory {output_dir} already exists.[/red]")
        raise typer.Exit(code=1)

    try:
        output_dir.mkdir(parents=True, exist_ok=False)
        controllers_path.mkdir(parents=True, exist_ok=False)
        ports_path.mkdir(parents=True, exist_ok=False)
        switches_path.mkdir(parents=True, exist_ok=False)
        topology_path.mkdir(parents=True, exist_ok=False)
        someip_path.mkdir(parents=True, exist_ok=False)
        someip_deployment_path.mkdir(parents=True, exist_ok=False)

        # Add templates to the dirs
        controller_file = generate_template(
            entity="controller",
            output=Path(controllers_path) / "controller_example.yaml",
        )
        ports_file = generate_template(
            entity="ecu_ports", output=Path(ports_path) / "ecu_ports_example.yaml"
        )
        switch_file = generate_template(
            entity="switch", output=Path(switches_path) / "switch_example.yaml"
        )
        topology_file = generate_template(
            entity="internal_topology",
            output=Path(topology_path) / "internal_topology_example.yaml",
        )
        someip_file = generate_template(
            entity="someip",
            output=Path(topology_path) / "someip_example.yaml",
        )
        someip_deployment_file = generate_template(
            entity="someip_deployment",
            output=Path(topology_path) / "someip_deployment_example.yaml",
        )

        with controllers_path.open("w", encoding="utf-8") as f:
            yaml.dump(controller_file, f, sort_keys=False)
        with ports_path.open("w", encoding="utf-8") as f:
            yaml.dump(ports_file, f, sort_keys=False)
        with switches_path.open("w", encoding="utf-8") as f:
            yaml.dump(switch_file, f, sort_keys=False)
        with topology_path.open("w", encoding="utf-8") as f:
            yaml.dump(topology_file, f, sort_keys=False)
        with someip_path.open("w", encoding="utf-8") as f:
            yaml.dump(someip_file, f, sort_keys=False)
        with someip_deployment_path.open("w", encoding="utf-8") as f:
            yaml.dump(someip_deployment_file, f, sort_keys=False)

        console.print(f"[green]ECU directory created at {output_dir}")
    except OSError as e:
        console.print(f"[red]Error creating ECU directory {output_dir}: {str(e)}[/red]")
        raise typer.Exit(code=1)


@app.command(help="Generate a UML representation of a given system configuration.")
def generate_system_uml(
    config_dir: str = typer.Option(
        "./configs", "--config-dir", help="Root directory containing ecus/"
    ),
    output: str = typer.Option(
        "exports/uml/system_uml.puml",
        "--output",
        "-o",
        help="Output file path for UML diagram",
    ),
    vlan_id: Optional[int] = typer.Option(
        None,
        "--vlan-id",
        help="Filter diagram to only include components using this VLAN ID",
    ),
    show_macsec: Optional[bool] = typer.Option(
        False,
        "--macsec-status",
        help="Show the MACsec annotation if present in the ports",
    ),
    show_qos: Optional[bool] = typer.Option(
        False, "--qos-status", help="Show the QoS annotation if present in the ports"
    ),
    show_iface_info: Optional[bool] = typer.Option(
        False,
        "--iface-info",
        help="Show the Information of the Interface (VLANs, Multicast, IPs)",
    ),
    show_ptp_info: Optional[bool] = typer.Option(
        False, "--ptp-info", help="Show the PTP role if present in the port"
    ),
):
    output_dir = os.path.dirname(output)
    os.makedirs(output_dir, exist_ok=True)

    config_dir = Path(config_dir)
    output_path = Path(output)
    ecus_dir = config_dir / "ecus"
    system_topology_dir = config_dir / "topology"

    if not ecus_dir.is_dir():
        console.print(f"[red]ECUs directory {ecus_dir} does not exist.[/red]")
        raise typer.Exit(code=1)

    uml_lines = [
        "@startuml",
        "skinparam linetype ortho",
        "skinparam ArrowThickness 1.5",
        "top to bottom direction",
        "skinparam RankSep 200",
        "skinparam PackageStyle rectangle",
        "",
    ]
    defined_nodes = set()
    node_types = {}
    included_nodes = set()
    included_ecus = set()
    internally_connected_ports = set()
    macsec_nodes = {}
    ptp_nodes = {}
    qos_nodes = {}
    interface_nodes = {}

    ecu_data = {}
    iface_info_nodes = {}
    # First pass: gather nodes by ECU
    for ecu_path in ecus_dir.iterdir():
        if not ecu_path.is_dir():
            continue

        ecu_name = ecu_path.name
        ecu_nodes = {"ports": set(), "controllers": {}, "switches": {}}

        # Ports
        ports_dir = ecu_path / "ports"
        if ports_dir.is_dir():
            for ports_file in ports_dir.glob("*.yaml"):
                try:
                    data = load_yaml(ports_file)
                    ports = data.get("ports", [])
                    for port in ports:
                        port_name = port.get("name", f"{ecu_name}_unknown_port")
                        ecu_nodes["ports"].add(port_name)
                        node_types[port_name] = "ecu_port"
                except Exception as e:
                    console.print(
                        f"[red]Error processing ports file {ports_file}: {str(e)}[/red]"
                    )
                    raise typer.Exit(code=1)

        # Controllers
        controllers_dir = ecu_path / "controllers"
        if controllers_dir.is_dir():
            for controller_file in controllers_dir.glob("*.yaml"):
                controller_name = controller_file.stem
                try:
                    data = load_yaml(controller_file)
                    interfaces = data.get("interfaces", [])
                    iface_dict = {}
                    include_controller = False
                    for iface in interfaces:
                        iface_name = iface.get(
                            "name", f"{ecu_name}_{controller_name}_unknown_interface"
                        )
                        include_iface = True
                        if vlan_id is not None:
                            virtual_ifaces = iface.get("virtual_interfaces", [])
                            include_iface = any(
                                vif.get("vlanid") == vlan_id for vif in virtual_ifaces
                            )
                        if include_iface:
                            virtual_ifaces = iface.get("virtual_interfaces", [])
                            iface_dict[iface_name] = True
                            node_types[iface_name] = "controller_interface"
                            include_controller = True
                    if include_controller:
                        ecu_nodes["controllers"][controller_name] = iface_dict

                    """From here: Specific features enabled by command."""
                    # Show interface information

                    if show_iface_info:
                        for iface in interfaces:
                            iface_name = iface.get(
                                "name",
                                f"{ecu_name}_{controller_name}_unknown_interface",
                            )
                            viface_list = []  # reset here for each interface

                            vifaces = iface.get("virtual_interfaces", [])
                            mac_address = iface.get("mac_address", None)

                            for viface in vifaces:
                                viface_info = {
                                    "name": viface.get("name", None),
                                    "vlanid": viface.get("vlanid", None),
                                    "multicast": viface.get("multicast", []),
                                    "addresses": [
                                        addr.get("address")
                                        for addr in viface.get("addresses", [])
                                    ],
                                }
                                viface_list.append(viface_info)

                            # assign per-interface
                            iface_info_nodes[iface_name] = {
                                "mac": mac_address,
                                "vfaces": viface_list,
                            }
                    if show_ptp_info:
                        for iface in interfaces:
                            iface_name = iface.get(
                                "name",
                                f"{ecu_name}_{controller_name}_unknown_interface",
                            )
                            ptp_port_list = []
                            if "ptp_config" in iface:
                                for ptp_port in iface["ptp_config"]:
                                    if (
                                        ptp_port["sync_config"]["type"]
                                        == "time_transmitter"
                                    ):
                                        role = "Time Transmitter"
                                    else:
                                        role = "Time Receiver"
                                    ptp_info = {
                                        "domain_id": ptp_port["domain_id"],
                                        "role": role,
                                    }
                                    ptp_port_list.append(ptp_info)
                                if ptp_port_list is not []:
                                    ptp_nodes[iface_name] = ptp_port_list

                except Exception as e:
                    console.print(
                        f"[red]Error processing controller {controller_file}: {str(e)}[/red]"
                    )
                    raise typer.Exit(code=1)

        # Switches
        switches_dir = ecu_path / "switches"
        if switches_dir.is_dir():
            for switch_file in switches_dir.glob("*.yaml"):
                switch_name = switch_file.stem
                try:
                    data = load_yaml(switch_file)
                    vlans = data.get("vlans", [])
                    ports = data.get("ports", [])

                    match_vlan = False
                    allowed_ports = set()
                    if vlan_id is not None:
                        for vlan in vlans:
                            if vlan.get("id") == vlan_id or str(vlan_id) in vlan.get(
                                "name", ""
                            ):
                                match_vlan = True
                                allowed_ports = set(vlan.get("ports", []))
                                break
                    else:
                        match_vlan = True
                        allowed_ports = set(p.get("name") for p in ports)

                    if match_vlan:
                        port_dict = {}
                        for port in ports:
                            port_name = port.get("name")
                            if port_name in allowed_ports:
                                port_dict[port_name] = True
                                node_types[port_name] = "switch_port"
                        ecu_nodes["switches"][switch_name] = port_dict

                    """From here: Specific features enabled by command."""

                    # Get the MACsec nodes
                    if show_macsec:
                        for port in ports:
                            # Check if port is a dictionary and has a name
                            if isinstance(port, dict) and port.get("name") is not None:
                                port_name = port.get("name")
                                # Check if macsec_config exists and is a dictionary
                                if "macsec_config" in port and isinstance(
                                    port.get("macsec_config"), dict
                                ):
                                    macsec_config = port.get("macsec_config")
                                    key_role = macsec_config.get("key_role", [])
                                    macsec_nodes[port_name] = key_role

                    # Get the PTP nodes
                    if show_ptp_info:
                        for port in ports:
                            # Check if port is a dictionary and has a name
                            if isinstance(port, dict) and port.get("name") is not None:
                                port_name = port.get("name")
                                ptp_port_list = []
                                # Check if macsec_config exists and is a dictionary
                                if (
                                    "ptp_config" in port
                                    and port["ptp_config"] is not None
                                ):
                                    for ptp_port in port["ptp_config"]:
                                        if (
                                            ptp_port["sync_config"]["type"]
                                            == "time_transmitter"
                                        ):
                                            role = "Time Transmitter"
                                        else:
                                            role = "Time Receiver"
                                        ptp_info = {
                                            "domain_id": ptp_port["domain_id"],
                                            "role": role,
                                        }
                                        ptp_port_list.append(ptp_info)
                                if ptp_port_list is not []:
                                    ptp_nodes[port_name] = ptp_port_list

                    # Get the QoS nodes
                    if show_qos:
                        for port in ports:
                            port_shaper_list = []
                            # Check if port is a dictionary and has a name
                            if isinstance(port, dict) and port.get("name") is not None:
                                port_name = port.get("name")
                                # traffic classes
                                traffic_classes = port.get("traffic_classes", [])
                                if traffic_classes is not None:
                                    for tc in traffic_classes:
                                        sm = tc.get("selection_mechanisms")
                                        if sm and isinstance(sm, dict):
                                            shaper_info = {
                                                "tc_name": tc.get("name"),
                                                "pcp": tc.get("frame_priority_values"),
                                                "ipv": tc.get(
                                                    "internal_priority_values"
                                                ),
                                            }

                                            if sm.get("type") == "cbs":
                                                shaper_info["type"] = "CBS"
                                                shaper_info["params"] = [
                                                    "idle: " + str(sm.get("idleslope")),
                                                    "hilimit: "
                                                    + str(sm.get("hilimit")),
                                                    "lolimit: "
                                                    + str(sm.get("lolimit")),
                                                ]

                                            elif sm.get("type") == "ats":
                                                shaper_info["type"] = "ATS"
                                                shaper_info["params"] = [
                                                    "cir: "
                                                    + str(
                                                        sm.get(
                                                            "committed_information_rate"
                                                        )
                                                    ),
                                                    "cbs: "
                                                    + str(
                                                        sm.get("committed_burst_size")
                                                    ),
                                                    "max_res_time: "
                                                    + str(sm.get("max_residence_time")),
                                                ]

                                            port_shaper_list.append(shaper_info)

                                # assign the collected list (after processing all TCs)
                                qos_nodes[port_name] = port_shaper_list

                except Exception as e:
                    console.print(
                        f"[red]Error processing switch {switch_file}: {str(e)}[/red]"
                    )
                    raise typer.Exit(code=1)

        # Only keep ECUs that have relevant components
        if ecu_nodes["controllers"] or ecu_nodes["switches"]:
            included_ecus.add(ecu_name)
            ecu_data[ecu_name] = ecu_nodes

    # Second pass: build UML lines
    for ecu_name in included_ecus:
        uml_lines.append(f'package "{ecu_name}" #WhiteSmoke {{')
        ecu_nodes = ecu_data[ecu_name]

        for port_name in ecu_nodes["ports"]:
            uml_lines.append(f"  [{port_name}] #PaleGreen")  # draw inside ECU
            defined_nodes.add(port_name)  # so connections can find it
            included_nodes.add(port_name)

        if ecu_nodes["controllers"]:
            uml_lines.append("  ' Controllers")
            for controller_name, iface_dict in ecu_nodes["controllers"].items():
                uml_lines.append(
                    f'  package "Controller: {controller_name}" #LightSteelBlue {{'
                )
                for iface_name in iface_dict:
                    uml_lines.append(f"    [{iface_name}] #SteelBlue")
                    # For Interface information
                    if iface_name in iface_info_nodes:
                        for viface in iface_info_nodes[iface_name]["vfaces"]:
                            uml_lines.append(
                                f"    note right of [{iface_name}] #RosyBrown"
                            )
                            uml_lines.append(
                                f'        **viface: {viface.get("name")}**'
                            )
                            uml_lines.append(f'        vlan_id: {viface.get("vlanid")}')
                            if not viface.get("multicast"):

                                uml_lines.append(f"        multicast: None")
                            else:
                                uml_lines.append(f"        multicast:")
                                for add in viface.get("multicast"):
                                    uml_lines.append(f"        - {add}")
                            if not viface.get("addresses"):

                                uml_lines.append(f"        ip_addresses: None")
                            else:
                                uml_lines.append(f"        ip_addresses:")
                                for add in viface.get("addresses"):
                                    uml_lines.append(f"        - {add}")
                            uml_lines.append(f"    end note")
                    # For PTP Roles
                    if iface_name in ptp_nodes:
                        for ptp_port in ptp_nodes[iface_name]:
                            uml_lines.append(
                                f"    note right of [{iface_name}] #HotPink"
                            )
                            uml_lines.append(
                                f'        **PTP Domain: {ptp_port.get("domain_id")}**'
                            )
                            uml_lines.append(
                                f'        PTP Role: {ptp_port.get("role")}'
                            )
                            uml_lines.append(f"    end note")

                    defined_nodes.add(iface_name)
                    included_nodes.add(iface_name)

                uml_lines.append("  }")

        if ecu_nodes["switches"]:
            uml_lines.append("  ' Switches")
            for switch_name, port_dict in ecu_nodes["switches"].items():
                uml_lines.append(
                    f'  package "Switch: {switch_name}" #LightGoldenRodYellow{{'
                )
                for port_name in port_dict:

                    # For MACsec config
                    if port_name in macsec_nodes.keys():
                        uml_lines.append(f"    [{port_name}] #Orange")
                        uml_lines.append(
                            f"    note right of [{port_name}] #MediumOrchid"
                        )
                        uml_lines.append(f"        **MACsec**")
                        uml_lines.append(f"        {macsec_nodes[port_name]}")
                        uml_lines.append(f"    end note")
                    else:
                        uml_lines.append(f"    [{port_name}] #LightSalmon")
                    # For PTP config
                    if port_name in ptp_nodes:
                        for ptp_port in ptp_nodes[port_name]:
                            uml_lines.append(
                                f"    note right of [{port_name}] #HotPink"
                            )
                            uml_lines.append(
                                f'        **PTP Domain: {ptp_port.get("domain_id")}**'
                            )
                            uml_lines.append(
                                f'        PTP Role: {ptp_port.get("role")}'
                            )
                            uml_lines.append(f"    end note")

                    # For Shaping config
                    if port_name in qos_nodes:
                        for tc in qos_nodes[port_name]:
                            uml_lines.append(f"    note right of [{port_name}] #Gold")
                            uml_lines.append(f'        **{tc["tc_name"]}**')
                            uml_lines.append(f'        pcp: {tc["pcp"]}')
                            uml_lines.append(f'        ipv: {tc["ipv"]}')

                            # shaper type
                            uml_lines.append(f'        **{tc.get("type", "None")}**')

                            # params
                            params = tc.get("params", [])
                            for param in params:
                                uml_lines.append(f"        {param}")

                            uml_lines.append(f"    end note")

                    defined_nodes.add(port_name)
                    included_nodes.add(port_name)
                uml_lines.append("  }")

        uml_lines.append("}")
        uml_lines.append("")

    for ecu_name in included_ecus:
        ecu_path = ecus_dir / ecu_name
        topology_dir = ecu_path / "internal_topology"
        if not topology_dir.is_dir():
            continue

        for topology_file in topology_dir.glob("*.yaml"):
            try:
                data = load_yaml(topology_file)
                topology_connections = data.get("connections", [])
                for conn in topology_connections:
                    conn_type = conn.get("type")
                    if not conn_type:
                        continue

                    mapping = {
                        "ecu_port_to_switch_port": ("ecu_port", "switch_port"),
                        "ecu_port_to_controller_interface": (
                            "ecu_port",
                            "controller_interface",
                        ),
                        "switch_port_to_controller_interface": (
                            "switch_port",
                            "controller_interface",
                        ),
                        "switch_port_to_switch_port": ("switch_port", "switch2_port"),
                        "controller_interface_to_controller_interface": (
                            "controller_interface1",
                            "controller_interface2",
                        ),
                        "controller_interface_to_ecu_port": (
                            "controller_interface",
                            "ecu_port",
                        ),
                    }

                    if conn_type not in mapping:
                        continue

                    src_key, dst_key = mapping[conn_type]
                    src = conn.get(src_key)
                    dst = conn.get(dst_key)
                    conn_id = conn.get("id", "")

                    if src in defined_nodes and dst in defined_nodes:
                        uml_lines.append(f"[{src}] O--O [{dst}] : {conn_id}")
                        if vlan_id is not None:
                            for port in (src, dst):
                                if node_types.get(port) == "ecu_port":
                                    internally_connected_ports.add(port)
            except Exception as e:
                console.print(
                    f"[red]Error processing topology file {topology_file}: {str(e)}[/red]"
                )
                raise typer.Exit(code=1)

    if system_topology_dir.is_dir():
        uml_lines.append("' Inter-ECU Connections")
        for topology_file in system_topology_dir.glob("*.yaml"):
            try:
                data = load_yaml(topology_file)
                topology_connections = data.get("connections", [])
                for conn in topology_connections:
                    if conn.get("type") != "ecu_port_to_ecu_port":
                        continue
                    ecu1_port = conn.get("ecu1_port")
                    ecu2_port = conn.get("ecu2_port")
                    conn_id = conn.get("id", "")

                    include_conn = False
                    if vlan_id is None:
                        include_conn = True
                    else:
                        if (
                            ecu1_port in internally_connected_ports
                            or ecu2_port in internally_connected_ports
                        ):
                            include_conn = True

                    if include_conn:
                        for port in (ecu1_port, ecu2_port):
                            if port not in defined_nodes:
                                uml_lines.insert(1, f"[{port}]")
                                defined_nodes.add(port)
                        uml_lines.append(
                            f"[{ecu1_port}] O--O [{ecu2_port}] : {conn_id}"
                        )
            except Exception as e:
                console.print(
                    f"[red]Error processing inter-ECU topology file {topology_file}: {str(e)}[/red]"
                )
                raise typer.Exit(code=1)

    uml_lines.append("@enduml")

    try:
        with output_path.open("w", encoding="utf-8") as f:
            f.write("\n".join(uml_lines))
        console.print(f"[green]UML diagram generated at {output_path}[/green]")
    except OSError as e:
        console.print(f"[red]Error writing UML file {output_path}: {str(e)}[/red]")
        raise typer.Exit(code=1)


@app.command(help="Get a list of all available Flync Models.")
def check_available_models():
    rprint("AVAILABLE MODELS:")
    rprint(MODEL_REGISTRY)
    rprint("These models need unique names:")
    rprint(UNIQUE_REGISTRY)


@app.command(help="Validate a Flync Model or parts of a Model.")
def validate(
    config_dir: str = typer.Option(
        "./configs",
        "--config-dir",
        help="Path to flync config directory or to a flync config yaml file.",
    )
):
    try:
        load_flync_config(config_dir)
    except Exception as e:
        console.print(f"[red]{e}[/red]")
        raise typer.Exit(code=1)


if __name__ == "__main__":
    app()
