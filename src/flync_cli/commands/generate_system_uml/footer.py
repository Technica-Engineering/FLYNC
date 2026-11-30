"""The closing part of a diagram: its provenance (when, by which FLYNC, from which workspace) and the legend that frames it."""

import hashlib
import importlib.metadata
from pathlib import Path
from typing import NamedTuple

from .common import GM_FILL, KEY_SERVER_FILL, MACSEC_MEMBER_FILL, NEUTRAL, TABLE_ROW, TR_FILL, TT_FILL, TT_TR_FILL, DiagramView, cell

UNKNOWN = "unknown"


def workspace_content_hash(ws) -> str:
    """Hash of every workspace document's raw text, in sorted path order, so the digest is the same on every machine."""
    digest = hashlib.sha256()
    entries = []
    for uri, document in ws.documents.items():
        try:
            key = Path(uri).absolute().relative_to(Path(ws.workspace_root).absolute()).as_posix()
        except (TypeError, ValueError):
            key = str(uri)
        entries.append((key, document.text or ""))
    for key, text in sorted(entries):
        digest.update(key.encode("utf-8"))
        digest.update(b"\0")
        digest.update(text.encode("utf-8"))
        digest.update(b"\0")
    return digest.hexdigest()


def _installed_flync_version() -> str:
    """Return the version of the FLYNC distribution that is running, or ``unknown`` when it is not installed."""
    try:
        return importlib.metadata.version("flync")
    except importlib.metadata.PackageNotFoundError:
        return UNKNOWN


def _format_filters(vlan_id, target_ecu, options, view=DiagramView.ethernet.value) -> str:
    """Describe the options the diagram was drawn with, in a form a reader can match to the command line."""
    parts = [
        f"view={view}",
        f"vlan_id={vlan_id if vlan_id is not None else 'all'}",
        f"target_ecu={target_ecu or 'all'}",
        f"annotations={','.join(options) if options else 'none'}",
    ]
    return ", ".join(parts)


class GenerationInfo(NamedTuple):
    """Provenance of a diagram: ``comments`` keep the full detail in the .puml source, ``box`` is the legend section readers see."""

    comments: list[str]
    box: list[str]


def _workspace_label(ws) -> str:
    """The workspace folder name, e.g. ``flync_example``. ``ws.name`` is no use: validation names every workspace ``validation_workspace``."""
    root = getattr(ws, "workspace_root", None)
    return Path(root).name if root else str(ws.name)


def build_generation_info(ws, flync_model, vlan_id, target_ecu, options, generated_at, view=DiagramView.ethernet.value) -> GenerationInfo:
    """The provenance of a diagram: time, FLYNC version, workspace, hash and options."""
    flync_version = _installed_flync_version()
    workspace_format_version = getattr(getattr(ws.configuration, "version", None), "version", UNKNOWN)
    metadata = getattr(flync_model, "metadata", None)
    release = getattr(getattr(metadata, "release", None), "version", None) or UNKNOWN
    content_hash = workspace_content_hash(ws)
    filters = _format_filters(vlan_id, target_ecu, options, view)
    workspace = _workspace_label(ws)

    comments = [
        "' Generation info",
        f"' generated_at: {generated_at}",
        f"' flync_version: {flync_version}",
        f"' workspace: {workspace}",
        f"' workspace_release: {release}",
        f"' workspace_format_version: {workspace_format_version}",
        f"' workspace_content_sha256: {content_hash}",
        f"' filters: {filters}",
    ]
    rows = [
        ("Generated (UTC)", generated_at),
        ("FLYNC version", flync_version),
        ("Workspace", workspace),
        ("Workspace release", release),
        ("Content SHA-256", content_hash[:12]),
        ("Filters", filters),
    ]
    box = ["<b><size:20>Generation info</size></b>", *(f"{TABLE_ROW}|<b>{name}</b> | {cell(value)} |" for name, value in rows)]
    return GenerationInfo(comments, box)


#: A feature view's key: ``(fill, meaning)`` rows, then line styles.
LEGEND_KEYS = {
    DiagramView.gptp.value: (
        [
            (GM_FILL, "GM: grandmaster, an end station that only transmits time"),
            (TT_FILL, "TT: time transmitter"),
            (TR_FILL, "TR: time receiver"),
            (TT_TR_FILL, "TT in one domain, TR in another"),
            (NEUTRAL, "no gPTP"),
        ],
        [
            "arrow: sync flows from transmitter to receiver",
            "orange: gPTP on one side only",
            "red: both ends transmit, both receive, or a domain is on one end only",
            "dashed: a link inside an ECU, solid: a link between ECUs",
        ],
    ),
    DiagramView.macsec.value: (
        [
            (KEY_SERVER_FILL, "MACsec, key server"),
            (MACSEC_MEMBER_FILL, "MACsec"),
            (NEUTRAL, "no MACsec, or MACsec disabled"),
        ],
        [
            "thick purple: secured link",
            "orange: MACsec on one side only",
            "red: the two ends use different MACsec modes",
            "dashed: a link inside an ECU, solid: a link between ECUs",
        ],
    ),
}


def legend_key_lines(view):
    """A feature view's colour and line key, as a section of the legend. The other views have none."""
    if view not in LEGEND_KEYS:
        return []
    rows, lines = LEGEND_KEYS[view]
    return [
        "<b><size:20>Key</size></b>",
        f"{TABLE_ROW}|= Fill |= Meaning |",
        *(f"{TABLE_ROW}|<{color}>| {meaning} |" for color, meaning in rows),
        *lines,
    ]


def legend_block(sections) -> list[str]:
    """The framed legend box at the bottom right, drawn by PlantUML so every render format shows it alike."""
    if not sections:
        return []
    body = []
    for index, section in enumerate(sections):
        if index:
            body.append("----")
        body.extend(section)
    return [
        "legend bottom right",
        *body,
        "endlegend",
    ]


def closing_lines(view, info) -> list[str]:
    """Lines closing a diagram above ``@enduml``: provenance comments, then the legend.

    *info* is ``None`` to leave provenance out, so the same workspace always yields the same file.
    """
    sections = [info.box] if info else []
    key = legend_key_lines(view)
    if key:
        sections.append(key)
    return [*(info.comments if info else []), *legend_block(sections)]
