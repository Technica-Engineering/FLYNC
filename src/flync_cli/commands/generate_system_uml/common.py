"""Shared by every view: the enums, the per-run diagram state, the palette and PlantUML skinparams, and small text helpers."""

import re
from dataclasses import dataclass, field
from enum import Enum, StrEnum
from typing import Any, Optional


class RootNode(str, Enum):
    """What the path given to the command holds, selected with ``--node``; without it the path is a whole workspace."""

    ecu = "ECU"


class RenderFormat(str, Enum):
    """Formats the generated .puml file can be rendered to, next to it, with ``--format``."""

    pdf = "pdf"
    html = "html"
    svg = "svg"
    png = "png"


class DiagramView(str, Enum):
    """What the diagram shows, selected with ``--view``."""

    ethernet = "ethernet"
    gptp = "gptp"
    macsec = "macsec"
    can = "can"
    lin = "lin"


#: Views drawn on the Ethernet topology layout; the others draw CAN or LIN buses instead.
ETHERNET_VIEWS = frozenset({DiagramView.ethernet.value, DiagramView.gptp.value, DiagramView.macsec.value})


class Annotation(StrEnum):
    """An optional extra drawn on the Ethernet views, switched on by one command line flag each (see :data:`ANNOTATION_FLAGS`)."""

    iface = "iface"
    qos = "qos"
    host_controllers = "host_controllers"
    compute_nodes = "compute_nodes"


ANNOTATION_FLAGS = {
    Annotation.iface: "--iface-info",
    Annotation.qos: "--qos-info",
    Annotation.host_controllers: "--host-controllers",
    Annotation.compute_nodes: "--compute-nodes",
}


@dataclass
class DiagramState:
    """What one Ethernet-view run collects from the model and what drawing reads back."""

    view: str = DiagramView.ethernet.value
    #: Where late declarations are inserted.
    declaration_index: int = 0
    #: Components already declared, so an edge never names an unknown one.
    defined_nodes: set[str] = field(default_factory=set)
    node_types: dict[str, str] = field(default_factory=dict)
    included_ecus: set[str] = field(default_factory=set)
    #: Each ECU port's PHY: its label, and the controller interface it sits in (``None``: in the ECU).
    phys: dict[str, tuple[str, Optional[str]]] = field(default_factory=dict)
    internally_connected_ports: set[str] = field(default_factory=set)
    #: Interfaces of switch host controllers; their links are ``norank``.
    host_ifaces: set[str] = field(default_factory=set)
    #: Annotation data per node, filled by the ``--*-info`` flags.
    qos_nodes: dict[str, Any] = field(default_factory=dict)
    iface_info_nodes: dict[str, Any] = field(default_factory=dict)
    ecu_data: dict[str, dict] = field(default_factory=dict)
    #: gPTP and MACsec only: per-endpoint roles and configuration, and each connection's link.
    ptp_roles: dict[str, dict] = field(default_factory=dict)
    macsec_cfg: dict[str, dict] = field(default_factory=dict)
    links: dict[frozenset, tuple] = field(default_factory=dict)
    layout_rank: dict[str, tuple] = field(default_factory=dict)
    #: Top-down layout (see ``ethernet._rank_nodes``): each ECU's level, the bottom-border ports, and each node's sort key.
    ecu_level: dict[str, int] = field(default_factory=dict)
    out_ports: set[str] = field(default_factory=set)
    vertical: dict[str, tuple] = field(default_factory=dict)

    def register(self, name: str) -> None:
        """Record that the component *name* is declared in the diagram."""
        self.defined_nodes.add(name)


def natural_key(name) -> tuple:
    """Sort key that orders ``p2`` before ``p10``: digit runs compare as numbers, the rest as text."""
    return tuple(int(part) if part.isdigit() else part for part in re.split(r"(\d+)", str(name)))


def domain_list(domains) -> str:
    """``[0, 1]`` as ``0,1``, for stereotypes and labels."""
    return ",".join(str(d) for d in sorted(domains))


def alias(*parts) -> str:
    """A PlantUML identifier built from names that may repeat across ECUs, such as ``body_can_interface``."""
    return "__".join(re.sub(r"\W", "_", str(part)) for part in parts)


def format_bitrate(bits_per_second) -> str:
    """``500000`` as ``500 kbit/s``, ``2000000`` as ``2 Mbit/s``, ``19200`` as ``19.2 kbit/s``."""
    if bits_per_second >= 1_000_000:
        return f"{bits_per_second / 1_000_000:g} Mbit/s"
    if bits_per_second >= 1_000:
        return f"{bits_per_second / 1_000:g} kbit/s"
    return f"{bits_per_second} bit/s"


def cell(value) -> str:
    """A value safe inside a PlantUML table cell, where ``|`` would start a new column."""
    return str(value).replace("|", "/")


END_NOTE = "    end note"

# Palette: light tones, so dark text stays readable.
ECU_FILL = "#F8FAFC"
ECU_PORT_FILL = "#BBF7D0"
#: PHY fill, for an external or an integrated PHY.
PHY_FILL = "#E5E7EB"
CONTROLLER_FILL = "#DBEAFE"
IFACE_FILL = "#93C5FD"
#: Compute node (VM or container) and its virtual switches.
COMPUTE_NODE_FILL = "#E0E7FF"
SWITCH_FILL = "#FEF9C3"
SWITCH_PORT_FILL = "#FDBA74"
MEDIUM_FILL = "#FDE68A"

NOTE_IFACE_FILL = "#E7E5E4"
NOTE_QOS_FILL = "#FEF08A"

# gPTP view: grandmaster, time transmitter, time receiver, and the sync arrow.
GM_FILL = "#FACC15"
TT_FILL = "#F472B6"
TR_FILL = "#FBCFE8"
TT_TR_FILL = "#F9A8D4"
SYNC_LINE = "#DB2777,bold"

# MACsec view: key server, member, and the secured link.
KEY_SERVER_FILL = "#C084FC"
MACSEC_MEMBER_FILL = "#E9D5FF"
SECURED_LINE = "#9333EA,thickness=3"

#: Neutral fill and line: nothing is configured for this feature.
NEUTRAL = "#E5E7EB"
NEUTRAL_LINE = "#CBD5E1"
#: Flagged link: configured on one end only, or the ends do not fit.
ONE_SIDED_LINE = "#F97316,bold"
MISMATCH_LINE = "#DC2626,bold"
#: Internal links are dashed; links between ECUs are solid.
INTERNAL_LINE = "dashed"

#: Shared look. Helvetica renders as a clean sans-serif in every output format.
#: Each view puts its ``skinparam linetype`` before these: it is position sensitive.
STYLE_LINES = [
    "skinparam defaultFontName Helvetica",
    "skinparam defaultFontSize 13",
    "skinparam defaultFontColor #1F2937",
    "skinparam shadowing false",
    "skinparam roundCorner 10",
    "skinparam componentStyle rectangle",
    "skinparam PackageStyle rectangle",
    "skinparam PackageFontStyle bold",
    "skinparam PackageBorderColor #94A3B8",
    "skinparam ComponentBorderColor #64748B",
    "skinparam QueueBorderColor #64748B",
    "skinparam NoteBorderColor #A8A29E",
    "skinparam ArrowColor #475569",
    "skinparam ArrowThickness 1.5",
    "skinparam ArrowFontSize 11",
    "skinparam ArrowFontColor #475569",
    "skinparam LegendBackgroundColor #FFFFFF",
    "skinparam LegendBorderColor #CBD5E1",
    "skinparam LegendFontSize 14",
    "top to bottom direction",
]

#: Legend table row style: a light grid instead of PlantUML's black one.
TABLE_ROW = "<#FFFFFF,#CBD5E1>"
