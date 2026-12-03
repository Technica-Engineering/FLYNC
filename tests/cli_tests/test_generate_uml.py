"""
Tests for ``flync generate-system-uml``.

Behavior is tested end to end on real models (the bundled example workspaces and ``build_multidrop_model``) and asserts on the diagram
text. The unit tests that remain cover what those workspaces cannot reach: filter semantics, shaper types, and the exact text of each note.
"""

import re
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import MagicMock, patch

import pytest
from typer.testing import CliRunner

from flync.model.flync_4_tsn.qos import ATSShaper
from flync_cli.commands.generate_system_uml.bus_view import _attachment_label
from flync_cli.commands.generate_system_uml.collect import (
    add_ecu_port_nodes,
    add_iface_nodes,
    add_qos_iface,
    add_qos_switch,
    add_shapers_switch_port,
    add_switch_port_nodes,
    phy_label,
)
from flync_cli.commands.generate_system_uml.command import app
from flync_cli.commands.generate_system_uml.common import (
    ANNOTATION_FLAGS,
    COMPUTE_NODE_FILL,
    CONTROLLER_FILL,
    END_NOTE,
    GM_FILL,
    IFACE_FILL,
    KEY_SERVER_FILL,
    MEDIUM_FILL,
    NEUTRAL,
    NEUTRAL_LINE,
    NOTE_IFACE_FILL,
    NOTE_QOS_FILL,
    SECURED_LINE,
    SWITCH_FILL,
    SYNC_LINE,
    TABLE_ROW,
    TT_FILL,
    TT_TR_FILL,
    DiagramState,
)
from flync_cli.commands.generate_system_uml.draw import (
    draw_iface_info_uml,
    draw_qos_info_uml,
    draw_qos_info_uml_switch,
    draw_switches_uml,
    node_line,
    render_edge,
    resolve_links,
)
from flync_cli.commands.generate_system_uml.ethernet import (
    add_inter_ecu_uml,
    add_internally_connected_ports,
    generate_intra_ecu_uml,
    parse_and_generate_uml,
)
from flync_cli.commands.generate_system_uml.footer import build_generation_info, workspace_content_hash
from tests.example_paths import FLYNC_EXAMPLE
from tests.multidrop_workspace import build_multidrop_model

from .cli_assertions import assert_cli_ok
from .helpers import make_controller, make_ecu, make_ethernet_interface, make_port
from .rich_output import plain

runner = CliRunner()

REPO = Path(__file__).resolve().parents[2]
CAN_LIN = REPO / "examples" / "can_lin_example"
LOAD_WORKSPACE = "flync_cli.commands.generate_system_uml.command.load_workspace"
RENDER_PUML = "flync_cli.commands.generate_system_uml.command.render_puml"
TIMESTAMP = "2026-11-10T12:00:00+00:00"


# ---------------------------------------------------------------------------
# Fixtures and helpers
# ---------------------------------------------------------------------------


def _state():
    """A diagram state; ``declaration_index`` is where late declarations go (``parse_and_generate_uml`` sets it after the skinparams)."""
    return DiagramState(declaration_index=1)


def _make_ws(tmp_path=None):
    """A mocked workspace whose single ECU carries one Ethernet controller, so it lands on the diagram."""
    ws = MagicMock()
    ecu = make_ecu()
    ecu.ethernet_ports = []
    ecu.controllers = [make_controller()]
    ecu.switches = []
    ws.flync_model.get_ecu_by_name.return_value = ecu
    ws.flync_model.ecus = [ecu]
    ws.flync_model.topology.ethernet_topology.connections = []
    ws.documents = {}
    ws.workspace_root = tmp_path
    ws.configuration.version.version = "0.1.0"
    return ws


@pytest.fixture
def run_mocked(tmp_path):
    """Run the command on a mocked workspace; returns ``(result, output_path)``. Pass ``ws=`` to customize the workspace."""

    def run(*args, ws=None):
        ws = ws or _make_ws(tmp_path)
        output = tmp_path / "out.puml"
        with patch(LOAD_WORKSPACE, return_value=ws):
            return runner.invoke(app, [str(tmp_path), "--output", str(output), *args]), output

    return run


@pytest.fixture(scope="module")
def example_ws():
    """The bundled example workspace, loaded once: validating it per test would dominate the run time."""
    from flync.sdk.helpers.validation_helpers import validate_workspace

    return validate_workspace(FLYNC_EXAMPLE).workspace


def _generate(ws, tmp_path, *args):
    """Run the command on *ws* and return the result and the written diagram (``None`` if no file was written)."""
    output_file = tmp_path / "out.puml"
    with patch(LOAD_WORKSPACE, return_value=ws):
        result = runner.invoke(app, [str(tmp_path), "--output", str(output_file), "--no-generation-info", *args])
    return result, output_file.read_text(encoding="utf-8") if output_file.exists() else None


@pytest.fixture(scope="module")
def make_text(example_ws, tmp_path_factory):
    """Factory for the diagram the example workspace gives with *args*; one run per distinct argument list in the module."""
    cache = {}

    def make(*args):
        if args not in cache:
            _, cache[args] = _generate(example_ws, tmp_path_factory.mktemp("uml"), *args)
        return cache[args]

    return make


def _has_block(text, block):
    """Whether *block* (a list of lines) appears in *text* as consecutive lines."""
    lines = text.splitlines()
    return any(lines[i : i + len(block)] == block for i in range(len(lines)))


def _declared_order(text, names):
    """The order in which *names* are first declared as components in *text*."""
    first = {}
    for index, line in enumerate(text.splitlines()):
        stripped = line.strip()
        for name in names:
            declared = stripped.startswith((f"[{name}]", f"portin {name} ", f"portout {name} "))
            if name not in first and declared and " -" not in stripped and "O--O" not in stripped:
                first[name] = index
    return sorted(first, key=first.get)


# ---------------------------------------------------------------------------
# Collecting the nodes: what the real workspaces cannot reach
# ---------------------------------------------------------------------------


class TestCollect:
    @pytest.mark.parametrize("ports, expected", [([make_port("P0")], {"P0"}), ([], set()), (None, set())], ids=["port", "empty", "none"])
    def test_ecu_ports(self, ports, expected):
        """CAN/LIN-only ECUs declare no ports, so ``ecu.ethernet_ports`` is ``None``."""
        ecu_nodes, node_types = {"ports": set()}, {}
        add_ecu_port_nodes(ports, ecu_nodes, node_types)
        assert ecu_nodes["ports"] == expected
        assert set(node_types.values()) <= {"ecu_port"}

    @pytest.mark.parametrize("vlan_id, included", [(None, True), (10, True), (99, False)], ids=["no-filter", "match", "no-match"])
    def test_interfaces_are_filtered_by_vlan(self, vlan_id, included):
        ecu_nodes = {"controllers": {}}
        add_iface_nodes([make_ethernet_interface("ETH0", vlan_id=10)], vlan_id, _state(), ecu_nodes, "CTRL0")
        assert ("CTRL0" in ecu_nodes["controllers"]) is included

    @pytest.mark.parametrize(
        "vlan_id, vlan_id_of_vlan, vlan_name, expected_ports",
        [
            (None, 0, "any", ["P0", "P1"]),
            (10, 10, "vlan10", ["P0"]),
            (10, 99, "vlan10", ["P0"]),
            (10, 20, "vlan20", None),
        ],
        ids=["no-filter", "by-id", "by-name-substring", "no-match"],
    )
    def test_switch_ports_are_filtered_by_vlan(self, vlan_id, vlan_id_of_vlan, vlan_name, expected_ports):
        """Only the ports of the matching VLAN stay; a switch no VLAN reaches is left out."""
        vlan = SimpleNamespace(id=vlan_id_of_vlan, name=vlan_name, ports=["P0"])
        ports = [make_port("P0"), make_port("P1")]
        ecu_nodes = {"switches": {}}
        add_switch_port_nodes(ports, _state(), vlan_id, [vlan], "SW0", ecu_nodes)
        assert (list(ecu_nodes["switches"]["SW0"]) if "SW0" in ecu_nodes["switches"] else None) == expected_ports

    def test_ports_come_out_in_silicon_order_and_unnumbered_ones_last_by_name(self):
        def port(name, number=None):
            return SimpleNamespace(name=name, silicon_port_no=number)

        ecu_nodes = {"switches": {}}
        ports = [port("cpu", 3), port("p10"), port("p0", 0), port("p2"), port("p1", 1)]
        add_switch_port_nodes(ports, _state(), None, [], "SW", ecu_nodes)
        assert list(ecu_nodes["switches"]["SW"]) == ["p0", "p1", "cpu", "p2", "p10"]

    @pytest.mark.parametrize("htb, expected", [(SimpleNamespace(root_id=1, default_class=2), {"root_id": 1, "default_class": 2}), (None, None)])
    def test_htb_of_an_interface(self, htb, expected):
        iface = make_ethernet_interface("ETH0")
        iface.name = "ETH0"
        iface.interface_config.htb = htb
        state = _state()
        add_qos_iface([iface], state)
        assert state.qos_nodes.get("ETH0") == expected

    @pytest.mark.parametrize(
        "shaper, expected_type, expected_params",
        [
            (SimpleNamespace(type="cbs", idleslope=500), "CBS", ["idle: 500"]),
            (ATSShaper(), "ATS", None),
            (None, None, None),
        ],
        ids=["cbs", "ats", "none"],
    )
    def test_traffic_class_shapers(self, shaper, expected_type, expected_params):
        """The ATS case uses the real model: it has no ``.get``, so reading the type that way crashed ``--qos-info``."""
        tc = SimpleNamespace(name="tc0", frame_priority_values=[0], internal_priority_values=[1], selection_mechanisms=shaper)
        result = []
        add_shapers_switch_port(tc, result)
        assert [(r["type"], r.get("params")) for r in result] == ([(expected_type, expected_params)] if expected_type else [])

    def test_a_switch_port_without_traffic_classes_still_gets_an_empty_qos_entry(self):
        port = SimpleNamespace(name="P0", traffic_classes=None)
        state = _state()
        add_qos_switch([port], state)
        assert state.qos_nodes == {"P0": []}


# ---------------------------------------------------------------------------
# Drawing: the exact text of each note
# ---------------------------------------------------------------------------


class TestNotes:
    @pytest.mark.parametrize(
        "draw, attribute, data, expected",
        [
            (
                draw_iface_info_uml,
                "iface_info_nodes",
                {"vfaces": [{"name": "vi0", "vlanid": 10, "multicast": ["239.0.0.1"], "addresses": None}]},
                ["**viface: vi0**", "vlan_id: 10", "multicast:", "- 239.0.0.1", "ip_addresses: None"],
            ),
            (draw_qos_info_uml, "qos_nodes", {"root_id": "1:", "default_class": 12}, ["**HTB**", "Root ID: 1:", "Default Class: 12"]),
            (
                draw_qos_info_uml_switch,
                "qos_nodes",
                [{"tc_name": "tc0", "pcp": [0], "ipv": [1], "type": "CBS", "params": ["idle: 100"]}],
                ["**tc0**", "pcp: [0]", "ipv: [1]", "**CBS**", "idle: 100"],
            ),
        ],
        ids=["iface-info", "htb", "switch-qos"],
    )
    def test_note_text(self, draw, attribute, data, expected):
        fill = {
            "iface_info_nodes": NOTE_IFACE_FILL,
            "qos_nodes": NOTE_QOS_FILL,
        }[attribute]
        state = _state()
        getattr(state, attribute)["N"] = data
        lines = []
        draw("N", state, lines)
        assert lines == [f"    note right of [N] {fill}", *(f"        {line}" for line in expected), END_NOTE]

    def test_hidden_chain_holds_switch_ports_side_by_side(self):
        lines = []
        draw_switches_uml({"switches": {"SW": {"p0": True, "p1": True, "p2": True}}}, _state(), lines)
        assert [line.strip() for line in lines if "-[hidden]right-" in line] == ["[p0] -[hidden]right- [p1]", "[p1] -[hidden]right- [p2]"]


# ---------------------------------------------------------------------------
# Wiring: intra-ECU and inter-ECU connections and the VLAN filter
# ---------------------------------------------------------------------------


class TestWiring:
    @pytest.mark.parametrize(
        "defined, vlan_id, drawn, tracked",
        [(set(), None, False, set()), ({"P0", "SP0"}, None, True, set()), ({"P0", "SP0"}, 10, True, {"P0"})],
        ids=["undefined", "defined", "defined-under-vlan"],
    )
    def test_internal_connection(self, defined, vlan_id, drawn, tracked):
        state = _state()
        state.defined_nodes = set(defined)
        state.node_types["P0"] = "ecu_port"
        lines = []
        add_internally_connected_ports(lines, state, vlan_id, "P0", "SP0", "C1")
        assert lines == (["[P0] O-[dashed]-O [SP0] : C1"] if drawn else [])
        assert state.internally_connected_ports == tracked

    @pytest.mark.parametrize(
        "conn_type, root_type, expected",
        [("ecu_port_to_switch_port", "known", ["[P0] O-[dashed]-O [SP0] : C1"]), ("unknown_type", "unknown", []), (None, "none", [])],
        ids=["known", "unknown", "none"],
    )
    def test_intra_ecu_connection_types(self, conn_type, root_type, expected):
        conn = MagicMock()
        conn.root.type = conn_type
        conn.root.ecu_port.name, conn.root.switch_port.name, conn.root.id = "P0", "SP0", "C1"
        state = _state()
        state.defined_nodes = {"P0", "SP0"}
        lines = []
        generate_intra_ecu_uml([conn], lines, state, None)
        assert lines == expected

    @pytest.mark.parametrize(
        "conn_type, vlan_id, connected, drawn",
        [
            ("other_type", None, set(), False),
            ("ecu_port_to_ecu_port", None, set(), True),
            ("ecu_port_to_ecu_port", 10, set(), False),
            ("ecu_port_to_ecu_port", 10, {"P0"}, True),
        ],
        ids=["other-type", "no-filter", "vlan-unconnected", "vlan-connected"],
    )
    def test_inter_ecu_connection(self, conn_type, vlan_id, connected, drawn):
        conn = MagicMock()
        conn.type = conn_type
        conn.ecu1_port.name, conn.ecu2_port.name, conn.id = "P0", "P1", "IC1"
        state = _state()
        state.defined_nodes = {"P0", "P1"}
        state.internally_connected_ports = set(connected)
        lines = []
        add_inter_ecu_uml(conn, state, lines, vlan_id)
        if not drawn:
            assert lines == []
            return
        # The link runs through a waypoint declared ahead of the edges, so it never crosses an ECU box.
        assert '() " " as wp_IC1' in lines
        # The hidden edge holds the waypoint below the upper port, so the link leaves it vertically and meets the waypoint exactly.
        assert lines[-3:] == ["[P0] O-- [wp_IC1]", "[P0] -[hidden]- [wp_IC1]", "[wp_IC1] --O [P1] : IC1"]

    def test_ports_outside_any_diagram_ecu_are_declared_before_the_edge(self):
        conn = MagicMock()
        conn.type = "ecu_port_to_ecu_port"
        conn.ecu1_port.name, conn.ecu2_port.name, conn.id = "NewP0", "NewP1", "IC2"
        lines = ["@startuml"]
        add_inter_ecu_uml(conn, _state(), lines, None)
        assert lines[-3:] == ["[NewP0] O-- [wp_IC2]", "[NewP0] -[hidden]- [wp_IC2]", "[wp_IC2] --O [NewP1] : IC2"]
        # Both ports and the waypoint are declared before the edges that use them.
        assert {"[NewP0]", "[NewP1]", '() " " as wp_IC2'} <= set(lines[1:-3])


class TestResolveLinks:
    """gPTP and MACsec sit on the two ends of a link; an ECU port in between is only the connector."""

    NODE_TYPES = {"sp": "switch_port", "ep1": "ecu_port", "ep2": "ecu_port", "if": "controller_interface"}

    def test_link_runs_through_ecu_ports_to_the_far_endpoint(self):
        links = resolve_links([("sp", "ep1"), ("ep1", "ep2"), ("ep2", "if")], self.NODE_TYPES)
        assert {frozenset(link[:2]) for link in links.values()} == {frozenset(("sp", "if"))}
        first, _, near = links[frozenset(("ep1", "ep2"))]
        assert near == ("ep1" if first == "sp" else "ep2")

    def test_ecu_port_with_nothing_beyond_ends_the_link(self):
        assert resolve_links([("sp", "ep1")], self.NODE_TYPES)[frozenset(("sp", "ep1"))] == ("sp", None, "sp")


# ---------------------------------------------------------------------------
# The command on a mocked workspace: output file, footer, rendering, warnings, options
# ---------------------------------------------------------------------------


class TestCommand:
    def test_writes_ecu_package_and_a_legend_box_before_enduml(self, run_mocked):
        """The box is drawn by PlantUML itself, so it shows in every rendered format."""
        result, output = run_mocked()
        assert result.exit_code == 0
        text = output.read_text()
        assert f'package "{make_ecu().name}"' in text
        lines = text.splitlines()
        assert lines[-2:] == ["endlegend", "@enduml"]
        assert "legend bottom right" in lines
        assert not any(line.startswith("footer ") for line in lines)

    def test_no_generation_info_flag_leaves_no_legend_at_all(self, run_mocked):
        """The Ethernet view has no key either, so nothing is left to put in a legend."""
        _, output = run_mocked("--no-generation-info")
        text = output.read_text()
        assert "Generation info" not in text
        assert "legend" not in text

    def test_write_error_exits_nonzero_with_the_reason(self, run_mocked):
        with patch("flync_cli.commands.generate_system_uml.command.Path") as mock_path_cls:
            mock_p = MagicMock()
            mock_p.open.side_effect = OSError("disk full")
            mock_path_cls.return_value = mock_p
            result, _ = run_mocked()
        assert result.exit_code == 1
        assert "disk full" in result.output

    @pytest.mark.parametrize("option, value", [("-f", "html"), ("--format", "png")], ids=["short", "long"])
    def test_format_renders_the_written_puml(self, run_mocked, option, value):
        with patch(RENDER_PUML, return_value=True) as mock_render:
            result, output = run_mocked(option, value)
        assert result.exit_code == 0
        mock_render.assert_called_once_with(str(output), value)

    def test_render_failure_exits_1_but_keeps_the_puml(self, run_mocked):
        with patch(RENDER_PUML, return_value=False):
            result, output = run_mocked("--format", "pdf")
        assert result.exit_code == 1
        assert output.exists()

    def test_without_format_nothing_is_rendered(self, run_mocked):
        with patch(RENDER_PUML) as mock_render:
            run_mocked()
        mock_render.assert_not_called()

    def test_unknown_format_is_a_usage_error(self, run_mocked):
        result, _ = run_mocked("--format", "docx")
        assert result.exit_code == 2

    @pytest.mark.parametrize("flag", [*ANNOTATION_FLAGS.values(), "--vlan-id=10"])
    def test_ethernet_options_are_rejected_on_bus_views(self, run_mocked, flag):
        result, output = run_mocked("--view", "lin", flag)
        assert result.exit_code == 2
        assert flag.split("=")[0] in plain(result.output)
        assert "only apply to the Ethernet views" in plain(result.output)
        assert not output.exists()

    @pytest.mark.parametrize("view, expected", [("ethernet", "system_uml.puml"), ("can", "system_uml_can.puml")], ids=["ethernet", "can"])
    def test_default_output_file_is_named_after_the_view(self, example_ws, tmp_path, monkeypatch, view, expected):
        monkeypatch.chdir(tmp_path)
        with patch(LOAD_WORKSPACE, return_value=example_ws):
            result = runner.invoke(app, [str(tmp_path), "--view", view, "--no-generation-info"])
        assert_cli_ok(result)
        assert (tmp_path / "exports" / "uml" / expected).exists()


class TestNothingToDraw:
    """A diagram with nothing on it is not written; the warning says why, because the reason differs."""

    @pytest.mark.parametrize(
        "view, expected",
        [("ethernet", "no Ethernet interfaces and no switches"), ("lin", "no LIN bus has an interface attached")],
        ids=["can-lin-workspace-in-ethernet-view", "lin-bus-without-attachments"],
    )
    def test_can_lin_workspace(self, tmp_path, view, expected):
        output = tmp_path / "out.puml"
        result = runner.invoke(app, [str(CAN_LIN), "--view", view, "--output", str(output)])
        assert_cli_ok(result)
        assert expected in plain(result.output)
        assert not output.exists()

    def test_can_lin_workspace_can_view_draws_its_bus(self, tmp_path):
        output = tmp_path / "out.puml"
        assert_cli_ok(runner.invoke(app, [str(CAN_LIN), "--view", "can", "--output", str(output)]))
        assert "CAN bus: DiagCAN" in output.read_text(encoding="utf-8")

    def test_ecu_without_ports_or_switches_is_skipped_not_fatal(self, run_mocked, tmp_path):
        """``ports`` and ``switches`` arrive as None, not as an empty list."""
        ws = _make_ws(tmp_path)
        ecu = ws.flync_model.ecus[0]
        ecu.ethernet_ports, ecu.switches, ecu.controllers = None, None, []
        result, output = run_mocked(ws=ws)
        assert_cli_ok(result)
        assert "--view can or --view lin" in plain(result.output)
        assert not output.exists()

    def test_vlan_filter_that_matches_nothing_names_the_vlan(self, run_mocked):
        result, output = run_mocked("--vlan-id", "999")
        assert_cli_ok(result)
        assert "no Ethernet interface or switch port carries VLAN 999" in plain(result.output)
        assert "CAN/LIN-only" not in plain(result.output)
        assert not output.exists()

    def test_unknown_target_ecu_writes_nothing(self, example_ws, tmp_path):
        result, text = _generate(example_ws, tmp_path, "--target-ecu", "does_not_exist")
        assert_cli_ok(result)
        assert text is None
        assert "no ECU named 'does_not_exist'" in plain(result.output)
        assert "zonal_platform1" in plain(result.output)
        assert "no Ethernet interfaces" not in plain(result.output)


# ---------------------------------------------------------------------------
# Ethernet view on the example workspace: annotations, filters, port order
# ---------------------------------------------------------------------------


class TestAnnotationsAndFilters:
    @pytest.mark.parametrize(
        "flag, block",
        [
            (
                "--iface-info",
                [
                    f"    note right of [z1_c1_iface1] {NOTE_IFACE_FILL}",
                    "        **viface: z1_c1_i1_viface3**",
                    "        vlan_id: 40",
                    "        multicast:",
                    "        - 224.0.0.1",
                    "        ip_addresses:",
                    "        - 10.0.40.1",
                    END_NOTE,
                ],
            ),
            (
                "--qos-info",
                [
                    f"    note right of [z1_s1_p0] {NOTE_QOS_FILL}",
                    "        **high_prio**",
                    "        pcp: [7, 6, 5, 4]",
                    "        ipv: []",
                    "        **CBS**",
                    "        idle: 50000",
                    END_NOTE,
                ],
            ),
        ],
        ids=["iface", "qos"],
    )
    def test_each_annotation_flag_adds_its_note(self, make_text, flag, block):
        assert _has_block(make_text(flag), block)
        assert not _has_block(make_text(), block)

    def test_vlan_filter_keeps_only_components_carrying_the_vlan(self, make_text):
        """``z1_controller2`` carries VLANs 20, 30 and 40 only."""
        text = make_text("--vlan-id", "10")
        assert "[z1_c1_iface1]" in text
        assert "z1_c2_iface1" not in text

    def test_target_ecu_draws_only_that_ecu(self, make_text):
        text = make_text("--target-ecu", "zonal_platform1")
        assert [line for line in text.splitlines() if line.startswith("package ")] == [f'package "zonal_platform1" {"#F8FAFC"} {{']
        assert "high_performance_compute" not in text


class TestSwitchPortOrder:
    """Switch ports come out in silicon port order every run, instead of in YAML or hash order."""

    def test_example_switch_ports_follow_silicon_order(self, make_text):
        # hpc_s1_cpu_port is silicon port 5, so it sits between p4 and p6 rather than where the YAML lists it.
        expected = ["hpc_s1_p0", "hpc_s1_p1", "hpc_s1_p2", "hpc_s1_p3", "hpc_s1_p4", "hpc_s1_cpu_port", "hpc_s1_p6"]
        assert _declared_order(make_text(), expected) == expected

    def test_ecu_ports_are_declared_in_the_order_of_the_switch_ports_they_feed(self, make_text):
        """Declaration order breaks layout ties: matching it to the switch keeps the lines from crossing and the ports in place."""
        # hpc1_p3 feeds hpc_s1_p3 and hpc1_p2 feeds hpc_s1_p4, so p3 comes before p2.
        ports = ["hpc1_p1", "hpc1_p2", "hpc1_p3", "hpc1_p5"]
        assert _declared_order(make_text(), ports) == ["hpc1_p1", "hpc1_p3", "hpc1_p2", "hpc1_p5"]

    def test_ecu_ports_sit_side_by_side_on_the_ecu_border(self, make_text):
        """External ports are components inside the ECU package, held next to each other in that order by hidden edges."""
        block = [
            "  [hpc1_p1] #BBF7D0",
            "  [hpc1_p3] #BBF7D0",
            "  [hpc1_p2] #BBF7D0",
            "  [hpc1_p5] #BBF7D0",
            "  [hpc1_p1] -[hidden]right- [hpc1_p3]",
            "  [hpc1_p3] -[hidden]right- [hpc1_p2]",
            "  [hpc1_p2] -[hidden]right- [hpc1_p5]",
        ]
        text = make_text()
        assert _has_block(text, block)
        # Declared inside the ECU's own package, which is what keeps them within its box.
        lines = text.splitlines()
        assert lines.index(block[0]) > lines.index(f'package "high_performance_compute" {"#F8FAFC"} {{')


class TestPhys:
    """Every ECU port has a PHY between it and its MAC: an external chip in the ECU, or integrated in the controller or switch."""

    @pytest.mark.parametrize(
        "mii, subport_of, expected",
        [
            (SimpleNamespace(type="rmii"), None, "PHY\\nrmii | 100 Mbit/s | master"),
            (None, "p0", "PHY\\n100 Mbit/s | master"),
            (None, None, "IntPHY\\n100 Mbit/s | master"),
        ],
        ids=["own-xmii", "channel-of-sibling-link", "integrated"],
    )
    def test_label_names_the_kind_type_speed_and_role(self, mii, subport_of, expected):
        port = SimpleNamespace(mdi_config=SimpleNamespace(speed=100, role="master"), mii_config=mii, mii_subport_of=subport_of)
        assert phy_label(port) == expected

    def test_external_phy_sits_in_the_ecu_and_the_link_runs_through_it(self, make_text):
        text = make_text()
        assert '  component "PHY\\nrmii | 100 Mbit/s | master" as hpc1_p1_phy #E5E7EB' in text.splitlines()
        assert "[hpc1_p1_phy] -[dashed]-O [hpc1_p1] : conn1" in text

    def test_integrated_phy_sits_inside_its_controller(self, make_text):
        lines = make_text().splitlines()
        start = lines.index('  package "Controller: rll_ctrl1" #DBEAFE {')
        assert '    component "IntPHY\\n10 Mbit/s | follower" as rear_lamp_left_p1_phy #E5E7EB' in lines[start : lines.index("  }", start)]

    def test_integrated_phy_of_a_switch_port_sits_beside_the_switch(self, make_text):
        """Inside the switch box it would push the switch out of its one row of ports."""
        assert '  component "IntPHY\\n100 Mbit/s | slave" as z1_p1_phy #E5E7EB' in make_text().splitlines()


class TestHierarchy:
    """ECUs are laid out top-down along their ECU-to-ECU links, so the links run down to the next level instead of across."""

    def test_ports_linking_down_sit_at_the_bottom_of_their_ecu(self, make_text):
        """The HPC links to most ECUs, so it is the top; zonal_platform2 sits above the zonal gateway it shares two links with."""
        text = make_text()
        assert "  [z2_p2] #BBF7D0" in text
        assert "  [z1_p1] #BBF7D0" in text

    def test_every_edge_is_written_upper_end_first(self, make_text):
        """Graphviz draws an edge's first node above its second: inter-ECU links start at the upper ECU, internal links at the port."""
        text = make_text()
        assert "[hpc1_p1] O-- [wp_conn1]" in text
        assert "[wp_conn1] --O [z1_p1] : conn1" in text
        assert "[z2_p2] O-- [wp_conn5]" in text
        assert "[wp_conn5] --O [zgw_p2] : conn5" in text
        # A top border port comes before what it feeds; a bottom border port after.
        assert "[z1_p1] O-[dashed]- [z1_p1_phy]" in text
        assert "[z1_p1_phy] -[dashed]-O [z1_s1_p0] : conn1" in text
        assert "[hpc_s1_p0] O-[dashed]- [hpc1_p1_phy]" in text
        assert "[hpc1_p1_phy] -[dashed]-O [hpc1_p1] : conn1" in text

    def test_links_inside_an_ecu_are_dashed_and_links_between_ecus_solid(self, make_text):
        """Orthogonal links are drawn as horizontal and vertical segments only, so no link between ECUs runs on a diagonal."""
        lines = make_text().splitlines()
        assert lines[1] == "skinparam linetype ortho"
        inter_ecu = lines[lines.index("' Inter-ECU Connections") + 1 :]
        assert "[wp_conn1] --O [z1_p1] : conn1" in inter_ecu
        assert not any("dashed" in line for line in inter_ecu)
        assert "[z1_s1_p1] O-[dashed]-O [z1_c1_iface1] : conn2" in lines

    def test_bottom_border_ports_are_held_below_the_controllers(self, make_text):
        """Without these hidden edges a bottom border port floats halfway up its ECU box."""
        text = make_text()
        for iface in ("z2_c1_iface1", "z2_c1_iface2", "z2_c2_iface1", "z2_c2_iface2"):
            assert f"  [{iface}] -[hidden]- [z2_p2]" in text


class TestHostControllers:
    def test_not_drawn_by_default(self, make_text):
        assert "Host controller" not in make_text()
        assert "hpc_switch1_host_iface1" not in make_text()

    def test_linked_to_the_cpu_port_without_rank(self, make_text):
        """``norank`` keeps the link from pulling the CPU port out of silicon order towards the host controller."""
        assert "[hpc_s1_cpu_port] O-[dashed,norank]-O [hpc_switch1_host_iface1] : conn7" in make_text("--host-controllers")

    def test_drawn_inside_its_switch_in_controller_blue(self, make_text):
        lines = make_text("--host-controllers").splitlines()
        start = lines.index(f'  package "Switch: hpc_switch1" {SWITCH_FILL} {{')
        switch_box = lines[start : lines.index("  }", start)]
        assert any(line.strip().startswith('package "Host controller: switch_host_controller"') and CONTROLLER_FILL in line for line in switch_box)
        assert f"    [hpc_switch1_host_iface1] {IFACE_FILL}" in switch_box

    def test_held_below_the_port_row_by_the_outer_ports(self, make_text):
        text = make_text("--host-controllers")
        assert "  [hpc_s1_p0] -[hidden]- [hpc_switch1_host_iface1]" in text
        assert "  [hpc_s1_p6] -[hidden]- [hpc_switch1_host_iface1]" in text

    def test_each_switch_gets_its_own_package(self, make_text):
        """Every host controller is named after its folder; PlantUML merges packages that share a name unless each has an alias."""
        packages = [line.strip() for line in make_text("--host-controllers").splitlines() if "Host controller:" in line]
        assert len(packages) == 3
        assert len({line.split(" as ")[1].split()[0] for line in packages}) == 3

    def test_cpu_link_keeps_its_view_style(self, make_text):
        assert f"[hpc_s1_cpu_port] -[{NEUTRAL_LINE},dashed,norank]- [hpc_switch1_host_iface1] : conn7" in make_text(
            "--host-controllers", "--view", "gptp"
        )


# ---------------------------------------------------------------------------
# gPTP and MACsec views
# ---------------------------------------------------------------------------


def _feature_state(view, roles=None, macsec=None, node_types=None):
    state = _state()
    state.view = view
    state.ptp_roles = roles or {}
    state.macsec_cfg = macsec or {}
    state.node_types = node_types or {}
    return state


_MEMBER = {"mode": "integrity", "key_role": "key_server_never"}
_OTHER = {"mode": "integrity_confidentiality", "key_role": "key_server_never"}
_DISABLED = {"mode": "disabled", "key_role": "key_server_never"}
_TX, _RX = {0: "transmitter"}, {0: "receiver"}


class TestFeatureViews:
    @pytest.mark.parametrize(
        "view, state_args, src, dst, expected",
        [
            ("gptp", {"roles": {"A": _TX, "B": _RX}}, "A", "B", f"[A] -[{SYNC_LINE}]-> [B]"),
            # The text keeps the declared order, so only the arrow head moves and the layout stays the same as the Ethernet view.
            ("gptp", {"roles": {"A": _TX, "B": _RX}}, "B", "A", f"[B] <-[{SYNC_LINE}]- [A]"),
            ("gptp", {"roles": {"A": {0: "transmitter", 1: "transmitter"}, "B": {0: "receiver", 1: "receiver"}}}, "A", "B", "gPTP domain 0,1"),
            ("gptp", {"roles": {"A": _TX}}, "A", "B", "gPTP on one side only"),
            ("gptp", {"roles": {"A": _TX, "B": _TX}}, "A", "B", "gPTP role mismatch, domain 0"),
            ("gptp", {}, "A", "B", f"[A] -[{NEUTRAL_LINE}]- [B] : c1"),
            ("macsec", {"macsec": {"A": _MEMBER, "B": _MEMBER}}, "A", "B", f"[A] -[{SECURED_LINE}]- [B] : c1\\nMACsec integrity"),
            ("macsec", {"macsec": {"A": _MEMBER}}, "A", "B", "MACsec on one side only"),
            ("macsec", {"macsec": {"A": _MEMBER, "B": _OTHER}}, "A", "B", "MACsec mode mismatch: integrity / integrity_confidentiality"),
            ("macsec", {"macsec": {"A": _DISABLED, "B": _DISABLED}}, "A", "B", f"[A] -[{NEUTRAL_LINE}]- [B] : c1"),
        ],
        ids=[
            "arrow",
            "arrow-reversed",
            "domains",
            "gptp-one-sided",
            "gptp-mismatch",
            "gptp-none",
            "secured",
            "macsec-one-sided",
            "mode-mismatch",
            "disabled",
        ],
    )
    def test_edge_style(self, view, state_args, src, dst, expected):
        assert expected in render_edge(src, dst, "c1", _feature_state(view, **state_args))

    @pytest.mark.parametrize(
        "view, state_args, expected",
        [
            ("gptp", {"roles": {"N": _TX}, "node_types": {"N": "controller_interface"}}, f"[N] <<GM d0>> {GM_FILL}"),
            ("gptp", {"roles": {"N": _TX}, "node_types": {"N": "switch_port"}}, f"[N] <<TT d0>> {TT_FILL}"),
            ("gptp", {"roles": {"N": {0: "transmitter", 1: "receiver"}}}, f"[N] <<TT d0 | TR d1>> {TT_TR_FILL}"),
            ("macsec", {"macsec": {"N": _DISABLED}}, f"[N] <<MACsec disabled>> {NEUTRAL}"),
            ("macsec", {"macsec": {"N": {"mode": "integrity", "key_role": "key_server_always"}}}, f"[N] <<MACsec key server>> {KEY_SERVER_FILL}"),
        ],
        ids=["grandmaster", "bridge-port", "mixed", "disabled", "key-server"],
    )
    def test_node_style(self, view, state_args, expected):
        """A transmitting end station is the grandmaster; a bridge port transmitting is only passing time on."""
        assert node_line("N", IFACE_FILL, _feature_state(view, **state_args)).strip() == expected

    def test_gptp_sync_tree_of_the_example(self, make_text):
        text = make_text("--view", "gptp")
        assert f"[z1_c1_iface1] <<GM d0>> {GM_FILL}" in text
        # The sync reaches the HPC switch over two ECU ports, and the arrow is drawn on every hop. Each edge is written upper end
        # first, so the HPC (top of the hierarchy) comes first and the heads point up: sync flows from zonal_platform1 into the HPC.
        assert f"[wp_conn1] -[{SYNC_LINE}]- [z1_p1] : conn1\\ngPTP domain 0" in text
        assert f"[hpc1_p1] <-[{SYNC_LINE}]- [wp_conn1]" in text
        assert f"[hpc_s1_p0] <-[{SYNC_LINE},dashed]- [hpc1_p1_phy]" in text
        assert f"[hpc1_p1_phy] -[{SYNC_LINE},dashed]- [hpc1_p1] : conn1\\ngPTP domain 0" in text
        assert "legend bottom right" in text
        assert "<b><size:20>Key</size></b>" in text

    def test_macsec_key_servers_and_secured_links_of_the_example(self, make_text):
        text = make_text("--view", "macsec")
        assert f"[z1_c1_iface1] <<MACsec key server>> {KEY_SERVER_FILL}" in text
        assert f"[z1_s1_p1] -[{SECURED_LINE},dashed]- [z1_c1_iface1] : conn2\\nMACsec integrity" in text


# ---------------------------------------------------------------------------
# CAN and LIN views
# ---------------------------------------------------------------------------


class TestBusViews:
    def test_can_buses_are_shared_media_with_their_bit_rates(self, make_text):
        text = make_text("--view", "can")
        assert f'queue "CAN bus: DiagCAN\\n500 kbit/s | FD 2 Mbit/s" as can__bus__DiagCAN {MEDIUM_FILL}' in text
        assert "can__bus__BodyCAN -down- can__zonal_gateway__zgw_controller1__body_can_interface" in text

    def test_interfaces_sharing_a_name_stay_apart(self, make_text):
        """Three ECUs call their interface ``body_can_interface``; each needs its own component, or the edges merge."""
        components = [line for line in make_text("--view", "can").splitlines() if line.strip().startswith('component "body_can_interface"')]
        assert len(components) == 3
        assert len({line.split(" as ")[1].split()[0] for line in components}) == 3

    def test_lin_master_comes_first_and_slaves_carry_their_nad(self, make_text):
        text = make_text("--view", "lin")
        edges = [line for line in text.splitlines() if line.startswith("lin__bus__BodyLIN -down- ")]
        assert edges[0].endswith(": master")
        assert edges[1].endswith(": slave NAD 0x02")
        assert "19.2 kbit/s" in text

    def test_target_ecu_keeps_only_its_own_interfaces(self, make_text):
        text = make_text("--view", "can", "--target-ecu", "engine_ecu")
        assert "PowertrainCAN" in text
        assert "BodyCAN" not in text
        assert "transmission_ecu" not in text

    @pytest.mark.parametrize(
        "attachment, iface, expected",
        [
            (SimpleNamespace(role="lin_master"), None, "master"),
            (SimpleNamespace(role="lin_slave"), SimpleNamespace(configured_nad=10), "slave NAD 0x0A"),
            (SimpleNamespace(role="lin_slave"), SimpleNamespace(), "slave"),
            (SimpleNamespace(role="can_node"), None, ""),
            (
                SimpleNamespace(role="can_node"),
                SimpleNamespace(sender_frames=[1, 2], receiver_frames=[1], j1939_sender_frames=[3], source_address=0x1F),
                "tx 3 / rx 1 frames\\nSA 0x1F",
            ),
            (SimpleNamespace(role="can_node"), SimpleNamespace(sender_frames=None, receiver_frames=[]), "tx 0 / rx 0 frames"),
        ],
        ids=["master", "slave-nad", "slave-no-nad", "can-unresolved", "can-j1939", "can-no-frames"],
    )
    def test_attachment_label(self, attachment, iface, expected):
        assert _attachment_label(attachment, iface) == expected


# ---------------------------------------------------------------------------
# Compute nodes, --node ECU
# ---------------------------------------------------------------------------


@pytest.fixture(scope="module")
def vm_ws(tmp_path_factory):
    import shutil

    from flync.sdk.workspace.flync_workspace import FLYNCWorkspace

    variant = "ecu_variant_5_single_controller_single_iface_multiple_vms"
    root = tmp_path_factory.mktemp("vm_ws")
    (root / "ecus").mkdir()
    shutil.copytree(REPO / "examples" / "ecu_variants" / variant, root / "ecus" / variant)
    shutil.copy2(FLYNC_EXAMPLE / "system_metadata.flync.yaml", root / "system_metadata.flync.yaml")
    return FLYNCWorkspace.load_workspace(workspace_name=variant, workspace_path=root)


class TestComputeNodes:
    """``--compute-nodes`` draws what a controller hosts: its virtual switches and compute nodes, with their links."""

    def test_not_drawn_by_default(self, vm_ws, tmp_path):
        _, text = _generate(vm_ws, tmp_path)
        assert "Compute node" not in text
        assert "br0_p1" not in text

    def test_compute_nodes_and_virtual_switches_are_nested_in_the_controller(self, vm_ws, tmp_path):
        _, text = _generate(vm_ws, tmp_path, "--compute-nodes")
        lines = text.splitlines()
        start = next(i for i, line in enumerate(lines) if 'package "Controller: ecu1_controller1"' in line)
        box = "\n".join(lines[start : lines.index("  }", start)])
        assert "Virtual switch: br0" in box
        assert f'Compute node: ecu1_c1_node1" as compute__ecu1_controller1__ecu1_c1_node1 {COMPUTE_NODE_FILL}' in box
        assert "[ecu1_c1_node2_eth0]" in box
        assert "[ecu1_controller1_iface1] O-[dashed]-O [br0_p1] : vconn1" in text
        assert "[br0_p2] O-[dashed]-O [ecu1_c1_node1_eth0] : vconn2" in text


class TestNodeEcu:
    """``--node ECU`` draws the one ECU folder at PATH, validated on its own like ``flync validate --node ECU``."""

    ECU_DIR = REPO / "examples" / "ecu_variants" / "ecu_variant_10"

    def _run(self, tmp_path, *args, path=None):
        output = tmp_path / "out.puml"
        result = runner.invoke(app, [str(path or self.ECU_DIR), "--node", "ECU", "--output", str(output), *args])
        return result, output

    @pytest.mark.parametrize(
        "args, expected",
        [
            (["--no-generation-info"], 'package "ecu_variant_10"'),
            (["--no-generation-info", "--compute-nodes"], "Compute node: linux"),
            ([], "Generation info"),
        ],
        ids=["single-ecu", "compute-nodes", "generation-info"],
    )
    def test_draws_the_single_ecu(self, tmp_path, args, expected):
        result, output = self._run(tmp_path, *args)
        assert result.exit_code == 0, plain(result.output)
        assert expected in output.read_text(encoding="utf-8")

    def test_a_folder_that_is_not_an_ecu_exits_nonzero(self, tmp_path):
        (tmp_path / "empty").mkdir()
        result, output = self._run(tmp_path, path=tmp_path / "empty")
        assert result.exit_code == 1
        assert not output.exists()

    @pytest.mark.parametrize("args", [["--target-ecu", "x"], ["--view", "can"]], ids=["target-ecu", "bus-view"])
    def test_rejects_options_that_need_the_workspace(self, tmp_path, args):
        result, _ = self._run(tmp_path, *args)
        assert result.exit_code == 2


# ---------------------------------------------------------------------------
# Ethernet multidrop segments
# ---------------------------------------------------------------------------


@pytest.fixture(scope="module")
def lines():
    """The multidrop diagram, generated once for the whole module."""
    model = build_multidrop_model()
    return parse_and_generate_uml(model, None, [], model.ecus, model.topology.ethernet_topology.connections)[0]


class TestEthernetMultidrop:
    """
    A segment has to appear on the diagram, and it has to appear as a shared medium.

    Nothing else draws it as one: the inter-ECU pass renders point-to-point links, so a segment's nodes would sit on the diagram with
    only their ECU-internal link and nothing joining them. Built from Python so the class does not lean on ``flync_example``.
    """

    SEGMENT_EDGES = [
        "seg_RearLampSegment -down- [z1_p2] : slot 0 (coordinator)",
        "seg_RearLampSegment -down- [rear_lamp_left_p1] : slot 1",
        "seg_RearLampSegment -down- [rear_lamp_center_p1] : slot 2",
        "seg_RearLampSegment -down- [rear_lamp_right_p1] : slot 3",
    ]

    def test_segment_is_a_queue_with_every_node_attached_in_cycle_order(self, lines):
        """The order is the PLCA cycle: the coordinator at slot 0, then each node as its transmit opportunity comes round."""
        assert [line for line in lines if line.startswith("queue ") and "RearLampSegment" in line]
        assert [line for line in lines if line.startswith("seg_RearLampSegment -down- ")] == self.SEGMENT_EDGES

    def test_ecu_packages_follow_the_plca_cycle(self, lines):
        """
        PlantUML lays siblings out in declaration order, so the package order is the only handle on the bus layout.

        The caller collects ECUs in a set, which without sorting means hash order and a diagram that differs between runs.
        """
        names = [line.split('"')[1] for line in lines if line.startswith('package "')]
        # The four segment nodes lead, in node id order; the rest of the workspace follows by name.
        assert names[:4] == ["zonal_platform1", "rear_lamp_left", "rear_lamp_center", "rear_lamp_right"]
        assert names[4:] == sorted(names[4:])

    def test_nodes_sit_side_by_side_but_are_not_chained(self, lines):
        """A chain would say a node passes data along; every node taps the same medium through its own stub, so hidden edges order them."""
        assert len([line for line in lines if "-[hidden]right-" in line]) == 3
        # Only an edge with a segment port at BOTH ends would be a chain; a port wired to its own ECU's switch is an ordinary internal link.
        chained = [line for line in lines if len(set(re.findall(r"\[(rear_lamp_\w+_p1)\]", line))) == 2 and "-[hidden]" not in line]
        assert chained == []

    def test_target_ecu_draws_only_its_own_node(self):
        """Under --target-ecu the rest of the segment must not appear as bare components hanging off the queue."""
        model = build_multidrop_model()
        target = [ecu for ecu in model.ecus if ecu.name == "rear_lamp_left"]
        lines, _ = parse_and_generate_uml(model, None, [], target, [])
        assert [line for line in lines if line.startswith("seg_RearLampSegment -down- ")] == [self.SEGMENT_EDGES[1]]
        assert not any("z1_p2" in line or "rear_lamp_right_p1" in line or "rear_lamp_center_p1" in line for line in lines)


# ---------------------------------------------------------------------------
# Generation info
# ---------------------------------------------------------------------------


def _ws_with_documents(root: Path, docs: dict[str, str]):
    ws = MagicMock()
    ws.name = "demo_ws"
    ws.workspace_root = root
    ws.documents = {}
    for rel, text in docs.items():
        ws.documents[str(root / rel)] = MagicMock(text=text)
    return ws


class TestGenerationInfo:
    """The provenance block: timestamp, FLYNC version, workspace content hash and the filters used."""

    @pytest.mark.parametrize(
        "docs_a, docs_b, subdir_b, equal",
        [
            ({"a.flync.yaml": "x: 1", "b.flync.yaml": "y: 2"}, {"b.flync.yaml": "y: 2", "a.flync.yaml": "x: 1"}, "a", True),
            ({"a.flync.yaml": "x: 1"}, {"a.flync.yaml": "x: 2"}, "a", False),
            ({"a.flync.yaml": "x: 1"}, {"a.flync.yaml": "x: 1"}, "b", True),
        ],
        ids=["independent-of-order", "changes-with-text", "independent-of-location"],
    )
    def test_content_hash(self, tmp_path, docs_a, docs_b, subdir_b, equal):
        ws_a = _ws_with_documents(tmp_path / "a", docs_a)
        ws_b = _ws_with_documents(tmp_path / subdir_b, docs_b)
        assert (workspace_content_hash(ws_a) == workspace_content_hash(ws_b)) is equal

    def test_box_carries_time_version_workspace_and_filters(self, tmp_path):
        flync_model = MagicMock()
        flync_model.metadata.release.version = "1.2.3"
        ws = _ws_with_documents(tmp_path / "demo_ws", {"a.flync.yaml": "x: 1"})
        info = build_generation_info(ws, flync_model, 7, "ECU_A", ["ptp", "qos"], TIMESTAMP, "gptp")

        assert info.box[0] == "<b><size:20>Generation info</size></b>"
        rows = dict(tuple(cell.strip() for cell in line.removeprefix(TABLE_ROW).strip("|").split("|")) for line in info.box[1:])
        # The options share one row, and the workspace format version stays in the source comments only.
        assert list(rows) == [
            f"<b>{name}</b>" for name in ("Generated (UTC)", "FLYNC version", "Workspace", "Workspace release", "Content SHA-256", "Filters")
        ]
        assert rows["<b>Generated (UTC)</b>"] == TIMESTAMP
        assert rows["<b>Workspace</b>"] == "demo_ws"
        assert rows["<b>Workspace release</b>"] == "1.2.3"
        assert rows["<b>Filters</b>"] == "view=gptp, vlan_id=7, target_ecu=ECU_A, annotations=ptp,qos"
        assert "' filters: view=gptp, vlan_id=7, target_ecu=ECU_A, annotations=ptp,qos" in info.comments
        assert any(line.startswith("' workspace_format_version: ") for line in info.comments)
        assert any(line.startswith("' workspace_content_sha256: ") for line in info.comments)

    @pytest.mark.parametrize("folder, shown", [("flync_example", "flync_example"), ("a|b", "a/b")], ids=["folder-name", "pipe-escaped"])
    def test_workspace_is_named_by_its_folder_and_safe_in_a_table(self, tmp_path, folder, shown):
        """``validate_workspace`` names every workspace ``validation_workspace``, which tells a reader nothing; a ``|`` would split a cell."""
        ws = _ws_with_documents(tmp_path / folder, {"a.flync.yaml": "x: 1"})
        ws.name = "validation_workspace"
        info = build_generation_info(ws, MagicMock(), None, None, [], TIMESTAMP)
        assert f"{TABLE_ROW}|<b>Workspace</b> | {shown} |" in info.box


# ---------------------------------------------------------------------------
# Every bundled example can be drawn
# ---------------------------------------------------------------------------

_WORKSPACES = ["flync_example", "flync_example_experimental", "can_lin_example"]
_VIEW_ARGS = [["--host-controllers", "--compute-nodes"], ["--view", "gptp"], ["--view", "macsec"], ["--view", "can"], ["--view", "lin"]]


@pytest.fixture(scope="module")
def workspaces():
    """Each example workspace, validated once for the whole module."""
    from flync.sdk.helpers.validation_helpers import validate_workspace

    cache = {}

    def get(name):
        if name not in cache:
            cache[name] = validate_workspace(REPO / "examples" / name).workspace
        return cache[name]

    return get


class TestEveryExample:
    """Each example in every view: the diagram is written, or the command says why there is nothing to draw."""

    @pytest.mark.parametrize("args", _VIEW_ARGS, ids=["ethernet", "gptp", "macsec", "can", "lin"])
    @pytest.mark.parametrize("name", _WORKSPACES)
    def test_workspace(self, workspaces, tmp_path, name, args):
        result, text = _generate(workspaces(name), tmp_path, *args)
        assert_cli_ok(result)
        assert text is not None or "No file written" in plain(result.output)

    @pytest.mark.parametrize("variant", sorted(p.name for p in (REPO / "examples" / "ecu_variants").iterdir() if p.is_dir()))
    def test_ecu_variant(self, tmp_path, variant):
        output = tmp_path / "out.puml"
        args = [str(REPO / "examples" / "ecu_variants" / variant), "--node", "ECU", "--host-controllers", "--compute-nodes", "-o", str(output)]
        result = runner.invoke(app, args)
        assert_cli_ok(result)
        assert output.read_text(encoding="utf-8").rstrip().endswith("@enduml")
