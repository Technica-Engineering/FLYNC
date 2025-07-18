import typer
from pathlib import Path
from pydantic import ValidationError
import yaml
import tomllib
from rich.console import Console
from rich.panel import Panel
from flync.flync_4_ecu.ecu import Ecu
from flync.flync_4_topology.system_topology import SystemTopology
from flync.flync_model import FlyncModel
from flync.flync_4_someip.service_interface import ServiceInterface, SDConfig, SomeIPConfig
from flync.flync_4_metadata.info import Information
import logging
from typing import List, Optional

app = typer.Typer(help="FLYNC CLI tool for generation of configuration templates and configuration validation.",
                  context_settings={"allow_extra_args": True}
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
                console.print(f"[red]Validation error in ECU {ecu_path.name}: {e}[/red]")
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
                console.print(f"[red]Validation error in SOME/IP file {file}: {e}[/red]")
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
    version: bool = typer.Option(False, "--version", help="Show the version from pyproject.toml"),
    toml_path: str = typer.Option("pyproject.toml", "--toml-path", help="Path to pyproject.toml file")
):
    """Handle global options like --version."""
    if version and ctx.invoked_subcommand is None:
        version_str = load_toml(Path(toml_path))
        console.print(f"[green]Version: {version_str}[/green]")
        raise typer.Exit(code=0)


@app.command(help="Validate a single ECU configuration from its directory.")
def validate_ecu(
    ecu_name: str = typer.Argument(..., help="Name of the ECU to validate (directory name under ecus/)"),
    config_dir: str = typer.Option("./configs", "--config-dir", help="Root directory containing ecus/ and topology.yaml"),
    verbose: bool = typer.Option(False, "--verbose", "-v", help="Show detailed output including Pydantic model details"),
    quiet: bool = typer.Option(False, "--quiet", "-q", help="Suppress non-error output")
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
    config_dir: str = typer.Option("./configs", "--config-dir", help="Root directory containing topology.yaml"),
    verbose: bool = typer.Option(False, "--verbose", "-v", help="Show detailed output including Pydantic model details"),
    quiet: bool = typer.Option(False, "--quiet", "-q", help="Suppress non-error output")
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
        console.print(f"[red]Topology validation failed for {config_dir / 'topology.yaml'}:[/red]")
        console.print(str(e))
        raise typer.Exit(code=1)
    except Exception as e:
        console.print(f"[red]Error loading topology: {str(e)}[/red]")
        raise typer.Exit(code=1)

@app.command(help="Validate all ECUs, topology, service interfaces, and metadata in the configuration directory.")
def validate_all(
    config_dir: str = typer.Option("./configs", "--config-dir", help="Root directory containing configuration files"),
    verbose: bool = typer.Option(False, "--verbose", "-v", help="Show detailed output"),
    quiet: bool = typer.Option(False, "--quiet", "-q", help="Suppress non-error output")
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
            sd_config=SDConfig(ip_address="224.224.224.255")
        )
        
        # Load metadata
        info = load_metadata(config_dir)
        
        # Create and validate FlyncModel
        conf_model = FlyncModel.from_ecus_and_topology(ecus, topology, info, someip_config)
        
        if not quiet:
            console.print(f"[green]Full model validated successfully![/green]")
            console.print(f"SOME/IP Services: {conf_model.someip_services}")
            if verbose:
                console.print(Panel(str(conf_model), title="Flync Model Details"))
        return conf_model
    except ValidationError as e:
        console.print(f"[red]Model validation failed: {e}[/red]")
        raise typer.Exit(code=1)
    except Exception as e:
        console.print(f"[red]Error validating model: {str(e)}[/red]")
        raise typer.Exit(code=1)


'''FLYNC template generators'''

ptp_transmitter_template = {"domain_id": "example_domainID_gptp_transmitter (int)",
                            "src_port_identity": "example_src_port_id",
                            "sync_config": {
                                "type": "time_transmitter",
                                "log_tx_period": "log_sync_interval (-7 - 1)",
                                "two_step": "True | False (bool)",
                                "tlv": [
                                    "example_tlv_entry"
                                ]
                            }
                            }

ptp_receiver_template = {"domain_id": "example_domainID_gptp_receiver (int)",
                         "src_port_identity": "example_src_port_id",
                         "sync_config": {
                             "type": "time_receiver",
                             "sync_timeout": "example_sync_tiemout (int)",
                             "followup_timeout": "example_followup_timeout (int)"
                        }
                        }

macsec_template = {"macsec_config": {
                    "vlan_bypass": ["name_vlan1", "name_vlan2", "name_vlan3"],
                    "mka_enabled": "True | False (bool)",
                    "hello_time": "example_hello_time (int)",
                    "bounded_hello_time": "example_bounded_hello_time",
                    "life_time": "example_life_time (int)",
                    "sak_retire_time": "example_sak_retire_time (int)",
                    "macsec_mode": "disabled | integrity | integrity_confidentiality",
                    "kay_on": "True | False (bool)",
                    "key_role": "key_server | key_client",
                    "delay_protect": "True | False (bool)",
                    "participant_activation": "disabled | onoperup | always",
                    "sci_included": "True | False (bool)",
                    "cipher_preference": {
                        "type": "integrity_without_confidentiality",
                        "offset_preference": 0
                    }
                    }
}

mii_config_template = {
                    "type": "mii | rmii | sgmii | rgmii",
                    "speed": "100 | 1000",
                    "mode": "phy | mac"
}

mdi_config_template = {
                    "mode": "base-t1 | base-t1s",
                    "speed": "100 | 1000",
                    "duplex": "full | half",
                    "role": "master | slave",
                    "autonegotiation": "True | False (bool)"
}   

controller_template = {
    "name": "example_controller",
    "interfaces":
        [
            {"name": "example_interface",
                "mac_address": "mac_address (xx:xx:xx:xx:xx:xx)",
                "mii_config": mii_config_template,
                "virtual_interfaces":[
                    {
                        "name": "example_viface",
                        "vlanid": "vlanid (0-4095)",
                        "addresses": [
                            {
                                "address": "example_endpoint_ipv4 (X.X.X.X)",
                                "ipv4netmask": "example_ipv4_subnet (X.X.X.X)"
                            },
                            {
                                "address": "example_endpoint_ipv6 (X.X.X.X)",
                                "ipv6prefix": "example_ipv6_subnet (0-128)"
                            }
                        ],
                        "multicast": [
                            "example_endpoint_multicast (X.X.X.X)"
                        ]
                    }
                ],
                "ptp_config": [ptp_transmitter_template, ptp_receiver_template],
                "macsec_config": macsec_template,   
            }
        ]
    }

ecu_ports_template = {"ports": [{"name": "example_port_name", "mii_config": mii_config_template, "mdi_config": mdi_config_template}]}
switch_template = {"name": "example_switch_name",
                   "ports": [
                       {"name": "example_port_name",
                       "silicon_port_no": "example_hw_port_no (int)",
                       "default_vlan_id": "default_vlan_id (0-4095)",
                       "mii_config": mii_config_template,
                       "ptp_config": ptp_receiver_template,
                       "ingress_streams": "",
                       "traffic classes": "",
                       "macsec_config": macsec_template
                       }
                   ],
                   "vlans": [
                       {"name": "example_vlan_name",
                        "id": "example_vlanid (0-4095)",
                        "default_priority": "default_prio (0-7)",
                        "ports": ["name_port1", "name_port2"],
                        "multicast": [{"address": "multicast_address (X.X.X.X)", "ports": ["name_port1", "name_port2"]}]
                       }
                   ]
}
internal_topology_template = {"connections": [{"type": "ecu_port_to_switch_port", "id": "example_conn_id (int)", "ecu_port": "name_ecu_port", "switch_port": "name_switch_port"},
                                              {"type": "ecu_port_to_controller_interface", "id": "example_conn_id (int)", "ecu_port": "name_ecu_port", "controller_interface": "name_controller_interface"},
                                              {"type": "switch_port_to_controller_interface", "id": "example_conn_id (int)", "switch_port": "name_ecu_port", "controller_interface": "name_controller_interface"},
                                              {"type": "switch_port_to_switch_port", "id": "example_conn_id (int)", "switch_port": "name_ecu_port", "switch2_port": "name_switch_port"},
                                              {"type": "controller_interface_to_controller_interface", "id": "example_conn_id (int)", "controller_interface1": "name_controller_interface", "controller_interface2": "name_controller_interface"}]
}

system_topology_template = {"connections": [{"type": "ecu_port_to_ecu_port", "id": "example_conn_id (int)", "ecu1_port": "name_ecu_port", "ecu2_port": "name_ecu_port"},
                                              {"type": "ecu_port_to_ecu_port", "id": "example_conn_id (int)", "ecu1_port": "name_ecu_port", "ecu2_port": "name_ecu_port"}]
}

@app.command(help="List all ECUs in the configuration directory.")
def list_ecus(
    config_dir: str = typer.Option("./configs", "--config-dir", help="Root directory containing configuration files")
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
    entity: str = typer.Argument(..., help="Entity to generate template for (controller, ecu_ports, switch, internal_topology, someip_deployment, system_topology, someip)"),
    output: str = typer.Option("template.yaml", "--output", "-o", help="Output file path")
):
    """Generate a sample YAML template for an entity."""
    comment = "# This is a generated YAML template. Add your own configuration parameters\n"
    output_path = Path(output)
    if entity.lower() == "controller":
        template = controller_template
        comment = comment + "# Add/Remove as many controller interfaces, virtual interfaces, Multicast and PTP Ports as your controller demands.\n"
    elif entity.lower() == "ecu_ports":
        template = ecu_ports_template
        comment = comment + "# Add/Remove as many ECU ports as your ECU demands.\n"
    elif entity.lower() == "switch":
        template = switch_template
        comment = comment + "# Add/Remove as many switch ports, VLANs, Multicast groups, PTP Ports, streams and traffic classes as your Switch demands.\n"
    elif entity.lower() == "internal_topology":
        template = internal_topology_template
        comment = comment + "# Add/Remove as many internal connections of the right type as your ECU demands.\n"
    elif entity.lower() == "system_topology":
        template = system_topology_template
        comment = comment + "# Add/Remove as many external connections System demands.\n"
    else:
        console.print(f"[red]Unknown entity: {entity}. Use 'flync generate-template --help' to check your options.[/red]")
        raise typer.Exit(code=1)

    yaml_content = yaml.dump(template, sort_keys=False, default_flow_style=False)
    final_content = comment + yaml_content

    with output_path.open("w", encoding="utf-8") as f:
        f.write(final_content)
    console.print(f"[green]Example {entity} template generated at {output}[/green]")


@app.command(help="Generate a sample ECU configuration directory")
def generate_ecu(
    ecu_name: str = typer.Argument(..., help="Name of the ECU directory to create"),
    output: str = typer.Option("exports", "--output", "-o", help="Output directory for the ECU folder")
):
    """Generate an ECU directory with a correct FLYNC structure."""
    output_dir = Path(output) / ecu_name
    controllers_path = Path(output_dir) / "controllers"
    ports_path = Path(output_dir) / "ports"
    switches_path = Path(output_dir) / "switches"
    topology_path = Path(output_dir) / "internal_topology"
    someip_path = Path(output_dir) / "someip_deployment"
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

        # Add templates to the dirs
        controller_file = generate_template(entity="controller", output= Path(controllers_path) / "controller_example.yaml")
        ports_file = generate_template(entity="ecu_ports", output= Path(ports_path) / "ecu_ports_example.yaml")
        switch_file = generate_template(entity="switch", output= Path(switches_path) / "switch_example.yaml")
        topology_file = generate_template(entity="internal_topology", output= Path(topology_path) / "internal_topology_example.yaml")

        with controllers_path.open("w", encoding="utf-8") as f:
            yaml.dump(controller_file, f, sort_keys=False)
        with ports_path.open("w", encoding="utf-8") as f:
            yaml.dump(ports_file, f, sort_keys=False)
        with switches_path.open("w", encoding="utf-8") as f:
            yaml.dump(switch_file, f, sort_keys=False)
        with topology_path.open("w", encoding="utf-8") as f:
            yaml.dump(topology_file, f, sort_keys=False)

        console.print(f"[green]ECU directory created at {output_dir}")
    except OSError as e:
        console.print(f"[red]Error creating ECU directory {output_dir}: {str(e)}[/red]")
        raise typer.Exit(code=1)
    

@app.command(help="Generate a UML representation of a given system configuration.")
def generate_system_uml(
    config_dir: str = typer.Option("./configs", "--config-dir", help="Root directory containing ecus/"),
    output: str = typer.Option("system_uml.puml", "--output", "-o", help="Output file path for UML diagram")
):
    """Generate a UML representation of ECU configurations, showing controllers, switches, ports, and internal topology."""
    config_dir = Path(config_dir)
    output_path = Path(output)
    ecus_dir = config_dir / "ecus"
    system_topology_dir = config_dir / "topology"

    if not ecus_dir.is_dir():
        console.print(f"[red]ECUs directory {ecus_dir} does not exist.[/red]")
        raise typer.Exit(code=1)

    uml_lines = ["@startuml", "skinparam linetype ortho", "skinparam ArrowThickness 1.5","top to bottom direction", "skinparam RankSep 200", "skinparam PackageStyle rectangle", ""]
    defined_nodes = set()  # Track all node names globally to detect duplicates
    node_types = {}  # Map node names to their types (ecu_port, controller_interface, switch_port)

    for ecu_path in ecus_dir.iterdir():
        if ecu_path.is_dir():
            ecu_name = ecu_path.name
            uml_lines.append(f'package "{ecu_name}" #LightBlue {{')
            valid_nodes = set()  # Track valid nodes for this ECU

            # Load ECU ports from ports.yaml
            ports_dir = ecu_path / "ports"
            if ports_dir.is_dir():
                for ports_file in ports_dir.glob("*.yaml"):
                    try:
                        data = load_yaml(ports_file)
                        ports = data.get("ports", [])
                        for port in ports:
                            port_name = port.get("name", f"{ecu_name}_unknown_port")
                            if port_name in defined_nodes:
                                console.print(f"[yellow]Warning: Duplicate node name '{port_name}' in {ports_file}[/yellow]")
                            defined_nodes.add(port_name)
                            valid_nodes.add(port_name)
                            node_types[port_name] = "ecu_port"
                            uml_lines.append(f'  [{port_name}]')
                    except Exception as e:
                        console.print(f"[red]Error processing ports file {ports_file}: {str(e)}[/red]")
                        raise typer.Exit(code=1)
            else:
                console.print(f"[yellow]Warning: ports.yaml not found in {ecu_path / 'ports'}[/yellow]")

            # Load controllers and their interfaces
            controllers_dir = ecu_path / "controllers"
            if controllers_dir.is_dir():
                uml_lines.append("  ' Controllers")
                for controller_file in controllers_dir.glob("*.yaml"):
                    controller_name = controller_file.stem
                    uml_lines.append(f'  package "Controller: {controller_name}" #Pink {{')
                    try:
                        data = load_yaml(controller_file)
                        interfaces = data.get("interfaces", [])
                        for iface in interfaces:
                            iface_name = iface.get("name", f"{ecu_name}_{controller_name}_unknown_interface")
                            if iface_name in defined_nodes:
                                console.print(f"[yellow]Warning: Duplicate node name '{iface_name}' in {controller_file}[/yellow]")
                            defined_nodes.add(iface_name)
                            valid_nodes.add(iface_name)
                            node_types[iface_name] = "controller_interface"
                            uml_lines.append(f'    [{iface_name}]')
                    except Exception as e:
                        console.print(f"[red]Error processing controller {controller_file}: {str(e)}[/red]")
                        raise typer.Exit(code=1)
                    uml_lines.append('  }')

            # Load switches and their ports
            switches_dir = ecu_path / "switches"
            if switches_dir.is_dir():
                uml_lines.append("  ' Switches")
                for switch_file in switches_dir.glob("*.yaml"):
                    switch_name = switch_file.stem
                    uml_lines.append(f'  package "Switch: {switch_name}" #LightGreen{{')
                    try:
                        data = load_yaml(switch_file)
                        switch_ports = data.get("ports", [])
                        for port in switch_ports:
                            port_name = port.get("name", f"{ecu_name}_{switch_name}_unknown_port")
                            if port_name in defined_nodes:
                                console.print(f"[yellow]Warning: Duplicate node name '{port_name}' in {switch_file}[/yellow]")
                            defined_nodes.add(port_name)
                            valid_nodes.add(port_name)
                            node_types[port_name] = "switch_port"
                            uml_lines.append(f'    [{port_name}]')
                    except Exception as e:
                        console.print(f"[red]Error processing switch {switch_file}: {str(e)}[/red]")
                        raise typer.Exit(code=1)
                    uml_lines.append('  }')

            # Log node mappings for debugging
            logger.info(f"Node mappings for {ecu_name}: {node_types}")

            # Load internal topology connections
            topology_dir = ecu_path / "internal_topology"
            if topology_dir.is_dir():
                uml_lines.append("  ' Connections")
                for topology_file in topology_dir.glob("*.yaml"):
                    try:
                        data = load_yaml(topology_file)
                        topology_connections = data.get("connections", [])
                        for conn in topology_connections:
                            conn_type = conn.get("type")
                            if not conn_type:
                                console.print(f"[yellow]Warning: Missing connection type in {topology_file}[/yellow]")
                                continue
                            
                            valid_conn_types = {
                                "ecu_port_to_switch_port": ("ecu_port", "switch_port"),
                                "ecu_port_to_controller_interface": ("ecu_port", "controller_interface"),
                                "switch_port_to_controller_interface": ("switch_port", "controller_interface"),
                                "switch_port_to_switch_port": ("switch_port", "switch2_port"),
                                "controller_interface_to_controller_interface": ("controller_interface1", "controller_interface2"),
                                "controller_interface_to_ecu_port": ("controller_interface", "ecu_port")
                            }
                            
                            if conn_type not in valid_conn_types:
                                console.print(f"[yellow]Warning: Invalid connection type '{conn_type}' in {topology_file}[/yellow]")
                                continue
                            
                            source_field, dest_field = valid_conn_types[conn_type]
                            source = conn.get(source_field, "unknown")
                            destination = conn.get(dest_field, "unknown")
                            conn_id = conn.get("id", "unknown_id")
                            
                            # Verify source and destination exist in node_types
                            if source in node_types and destination in node_types:
                                uml_lines.append(f'  [{source}] O--O [{destination}] : {conn_id}')
                            else:
                                console.print(f"[yellow]Warning: Invalid connection in {topology_file}: {source} --> {destination} (id: {conn_id}) not found in node mappings[/yellow]")
                    except Exception as e:
                        console.print(f"[red]Error processing topology file {topology_file}: {str(e)}[/red]")
                        raise typer.Exit(code=1)
            

            uml_lines.append("}")
            uml_lines.append("")

    # Load inter-ECU topology connections from config_dir/topology/
    if system_topology_dir.is_dir():
        uml_lines.append("' Inter-ECU Connections")
        for topology_file in system_topology_dir.glob("*.yaml"):
            try:
                data = load_yaml(topology_file)
                topology_connections = data.get("connections", [])
                for conn in topology_connections:
                    conn_type = conn.get("type")
                    if not conn_type:
                        console.print(f"[yellow]Warning: Missing connection type in {topology_file}[/yellow]")
                        continue
                    
                    if conn_type == "ecu_port_to_ecu_port":
                        ecu1_port = conn.get("ecu1_port", "unknown")
                        ecu2_port = conn.get("ecu2_port", "unknown")
                        conn_id = conn.get("id", "unknown_id")
                        
                        # Verify both ports exist and are ecu_ports
                        if (ecu1_port in defined_nodes and ecu2_port in defined_nodes and
                            node_types.get(ecu1_port) == "ecu_port" and node_types.get(ecu2_port) == "ecu_port"):
                            uml_lines.append(f'[{ecu1_port}] O--O [{ecu2_port}] : {conn_id}')
                        else:
                            console.print(f"[yellow]Warning: Invalid inter-ECU connection in {topology_file}: {ecu1_port} --> {ecu2_port} (id: {conn_id}) not found or not ecu_port[/yellow]")
                    else:
                        console.print(f"[yellow]Warning: Unsupported connection type '{conn_type}' in {topology_file}[/yellow]")
            except Exception as e:
                console.print(f"[red]Error processing topology file {topology_file}: {str(e)}[/red]")
                raise typer.Exit(code=1)
    else:
        console.print(f"[yellow]Warning: Topology directory {topology_dir} does not exist.[/yellow]")

    uml_lines.append("@enduml")

    try:
        with output_path.open("w", encoding="utf-8") as f:
            f.write("\n".join(uml_lines))
        console.print(f"[green]UML diagram generated at {output_path}[/green]")
    except OSError as e:
        console.print(f"[red]Error writing UML file {output_path}: {str(e)}[/red]")
        raise typer.Exit(code=1)
if __name__ == "__main__":
    app()