import typer
from pathlib import Path
from pydantic import ValidationError
import yaml
from rich.console import Console
from rich.panel import Panel
from flync.flync_4_ecu.ecu import Ecu
from flync.flync_4_topology.system_topology import SystemTopology
from flync.flync_model import FlyncModel
from flync.flync_4_someip.service_interface import ServiceInterface, SDConfig, SomeIPConfig
from flync.flync_4_metadata.info import Information
import logging
from typing import List, Optional

app = typer.Typer(help="A CLI tool for validating ECU and system topology configurations.")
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
    entity: str = typer.Argument(..., help="Entity to generate template for (controller, ports, switch, internal_topology, someip_deployment, topology, someip)"),
    output: str = typer.Option("template.yaml", "--output", "-o", help="Output file path")
):
    """Generate a sample YAML template for an entity."""
    output_path = Path(output)
    if entity.lower() == "controller":
        template = {
            "name": "name for the controller",
            "interfaces":
                [
                    {"name": "name for the physical iface (str)",
                     "mac_address": "MAC Address of the iface (format xx:xx:xx:xx:xx:xx)",
                     "mii_config":
                        {
                            "type": "MII | RMII | SGMII | RGMII",
                            "speed": "100 | 1000",
                            "mode": "PHY | MAC"
                        },
                     "virtual_interfaces":[
                         {
                             "name": "name for the virtual iface",
                             "vlanid": "VLAN ID (int)",
                             "addresses": [
                                 {
                                     "address": "Endpoint IPv4 Address example (X.X.X.X)",
                                     "ipv4netmask": "Endpoint subnet mask (X.X.X.X)"
                                 },
                                 {
                                     "address": "Endpoint IPv6 Address example (X.X.X.X)",
                                     "ipv6prefix": "Endpoint subnet mask (int)"
                                 }
                             ],
                             "multicast": [
                                 "Multicast Address for Endpoint (X.X.X.X)"
                             ]
                         }
                     ],
                     "ptp_config": [
                         {
                             "domain_id": "Domain ID for PTP port as time_transmitter (int)",
                             "src_port_identity": "str",
                             "sync_config": {
                                 "type": "time_transmitter",
                                 "log_tx_period": "Log Sync Interval (int)",
                                 "two_step": "True | False (bool)",
                                 "tlv": [
                                     ""
                                 ]
                             }
                         },
                         {
                             "domain_id": "Domain ID for PTP port as time_receiver (int)",
                             "src_port_identity": "str",
                             "sync_config": {
                                 "type": "time_transmitter",
                                 "sync_timeout": "timeout in ms for receiving Sync messages (int)",
                                 "followup_timeout": "timeout in ms for receiving Follow_Up messages after Sync (int)"
                             }
                         }
                     ]
                    }
                ]
        }
    elif entity.lower() == "topology":
        template = {
            "name": "example-topology",
            "connections": [{"source": "ecu1", "destination": "ecu2"}]
        }
    else:
        console.print(f"[red]Unknown entity: {entity}. Use 'ecu' or 'topology'.[/red]")
        raise typer.Exit(code=1)

    with output_path.open("w", encoding="utf-8") as f:
        yaml.dump(template, f, sort_keys=False)
    console.print(f"[green]Template generated at {output}[/green]")

if __name__ == "__main__":
    app()