"""TUI rendering and reading of ``enum.Flag`` config fields."""

import enum

from textual.widgets import SelectionList

from flync_converter.base import ConverterConfig
from flync_converter.cli.tui.app import FlyncTUI
from flync_converter.cli.tui.widgets.converter_panel import ConverterPanel


class Extracts(enum.Flag):
    SYSTEM = enum.auto()
    BUS = enum.auto()
    ECU = enum.auto()
    ALL = SYSTEM | BUS | ECU


class Protocols(enum.Flag):
    NONE = 0
    CAN = enum.auto()
    LIN = enum.auto()


class FlagConfig(ConverterConfig):
    extracts: Extracts = Extracts.ALL
    disabled_protocols: Protocols = Protocols.NONE
    combined: Extracts = Extracts.SYSTEM | Extracts.ECU


def _run_with_panel(helpers, check):
    """Open the TUI with the Flag converter on the first source panel and run ``check(panel)``."""
    with helpers.register("flagtui", FlagConfig) as name:

        async def _impl():
            app = FlyncTUI()
            async with app.run_test() as pilot:
                await pilot.pause()
                panel = app.query_one("#source-panel-1", ConverterPanel)
                await helpers.select_format(panel, name, pilot)
                helpers.set_config_path(panel, "/tmp/x")
                check(panel)

        helpers.run(_impl())


def _flag_list(panel, field):
    return panel.query_one(f"#field-{panel.id}-{field}", SelectionList)


def test_flag_fields_list_single_bit_members_checked_from_the_default(helpers):
    def check(panel):
        for field, options, checked in (
            ("extracts", ["SYSTEM", "BUS", "ECU"], {"SYSTEM", "BUS", "ECU"}),
            ("disabled_protocols", ["CAN", "LIN"], set()),
            ("combined", ["SYSTEM", "BUS", "ECU"], {"SYSTEM", "ECU"}),
        ):
            widget = _flag_list(panel, field)
            assert [widget.get_option_at_index(i).value for i in range(widget.option_count)] == options
            assert set(widget.selected) == checked

    _run_with_panel(helpers, check)


def test_untouched_flag_fields_are_left_out_of_the_config(helpers):
    def check(panel):
        cfg = panel.read_config()
        assert (cfg.extracts, cfg.disabled_protocols, cfg.combined) == (Extracts.ALL, Protocols.NONE, Extracts.SYSTEM | Extracts.ECU)
        assert {"extracts", "disabled_protocols", "combined"}.isdisjoint(cfg.model_fields_set)

    _run_with_panel(helpers, check)


def test_a_changed_flag_selection_reaches_the_config(helpers):
    def check(panel):
        _flag_list(panel, "extracts").deselect("BUS")
        _flag_list(panel, "disabled_protocols").select("LIN")
        cfg = panel.read_config()
        assert cfg.extracts == Extracts.SYSTEM | Extracts.ECU
        assert cfg.disabled_protocols == Protocols.LIN

    _run_with_panel(helpers, check)


def test_an_emptied_flag_selection_reaches_the_config_as_zero(helpers):
    def check(panel):
        _flag_list(panel, "extracts").deselect_all()
        cfg = panel.read_config()
        assert cfg.extracts == Extracts(0)
        assert "extracts" in cfg.model_fields_set

    _run_with_panel(helpers, check)
