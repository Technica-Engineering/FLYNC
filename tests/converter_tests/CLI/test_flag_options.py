"""Tests for ``enum.Flag`` converter options: parsing, CLI type, serialization, and preview."""

import enum
from unittest.mock import MagicMock, patch

import click
import pytest
from click.testing import CliRunner

from flync_converter.base import ConverterConfig
from flync_converter.cli import cli
from flync_converter.cli.dynamic import DST_PREFIX, serialize_option_value
from flync_converter.cli.preview import config_endpoint, join_command
from flync_converter.cli.types import _annotation_to_click_type, _FlagNameType, parse_field_input
from flync_converter.utils import cast_value, flag_members, flag_names, parse_flag


class _Extracts(enum.Flag):
    SYSTEM = enum.auto()
    BUS = enum.auto()
    ECU = enum.auto()
    ALL = SYSTEM | BUS | ECU


class _Protocols(enum.Flag):
    NONE = 0
    CAN = enum.auto()
    LIN = enum.auto()


class _Channels(enum.IntFlag):
    A = 1
    B = 2


class _FlagConfig(ConverterConfig):
    extracts: _Extracts = _Extracts.ALL
    disabled_protocols: _Protocols = _Protocols.NONE


def test_flag_members_leave_out_aliases_and_the_zero_member():
    assert flag_members(_Extracts) == [_Extracts.SYSTEM, _Extracts.BUS, _Extracts.ECU]
    assert flag_members(_Protocols) == [_Protocols.CAN, _Protocols.LIN]


@pytest.mark.parametrize(
    "value, names",
    [
        pytest.param(_Extracts.ALL, ["SYSTEM", "BUS", "ECU"], id="alias"),
        pytest.param(_Extracts.ECU | _Extracts.SYSTEM, ["SYSTEM", "ECU"], id="combination"),
        pytest.param(_Extracts.BUS, ["BUS"], id="single"),
        pytest.param(_Protocols.NONE, [], id="zero"),
    ],
)
def test_flag_names_list_single_bit_members_in_declaration_order(value, names):
    assert flag_names(value) == names


@pytest.mark.parametrize(
    "flag_type, text, value",
    [
        pytest.param(_Extracts, "SYSTEM|ECU", _Extracts.SYSTEM | _Extracts.ECU, id="pipe"),
        pytest.param(_Extracts, "SYSTEM,ECU", _Extracts.SYSTEM | _Extracts.ECU, id="comma"),
        pytest.param(_Extracts, " system | ecu ", _Extracts.SYSTEM | _Extracts.ECU, id="case-and-spaces"),
        pytest.param(_Extracts, "BUS", _Extracts.BUS, id="single"),
        pytest.param(_Extracts, "ALL", _Extracts.ALL, id="alias"),
        pytest.param(_Extracts, "", _Extracts(0), id="empty"),
        pytest.param(_Protocols, "NONE", _Protocols.NONE, id="zero-member"),
    ],
)
def test_parse_flag_accepts_names_aliases_and_the_empty_string(flag_type, text, value):
    assert parse_flag(flag_type, text) == value


def test_parse_flag_rejects_an_unknown_name_with_the_choices():
    with pytest.raises(ValueError, match=r"'CHASSIS' is not one of \['SYSTEM', 'BUS', 'ECU'\]"):
        parse_flag(_Extracts, "SYSTEM|CHASSIS")


def test_cast_value_parses_a_flag_and_keeps_invalid_text():
    assert cast_value("SYSTEM|BUS", _Extracts) == _Extracts.SYSTEM | _Extracts.BUS
    assert parse_field_input("extracts", "ECU", _Extracts) == _Extracts.ECU
    assert cast_value("nope", _Extracts) == "nope"


@pytest.mark.parametrize("flag_type", [_Extracts, _Channels], ids=["flag", "int-flag"])
def test_annotation_to_click_type_maps_flags_to_the_flag_type(flag_type):
    assert isinstance(_annotation_to_click_type(flag_type), _FlagNameType)


class TestFlagNameType:
    def test_metavar_lists_single_bit_members(self):
        assert _FlagNameType(_Extracts).get_metavar(None) == "[SYSTEM|BUS|ECU]"

    def test_convert_accepts_a_combination(self):
        assert _FlagNameType(_Extracts).convert("SYSTEM|ECU", None, None) == _Extracts.SYSTEM | _Extracts.ECU

    def test_convert_keeps_a_flag_value(self):
        assert _FlagNameType(_Extracts).convert(_Extracts.BUS, None, None) is _Extracts.BUS

    def test_convert_fails_on_an_unknown_name(self):
        flag_type = _FlagNameType(_Extracts)
        with pytest.raises(click.exceptions.BadParameter, match="'CHASSIS' is not one of"):
            flag_type.convert("CHASSIS", None, None)


@pytest.mark.parametrize(
    "value, text",
    [
        pytest.param(_Extracts.SYSTEM | _Extracts.ECU, "SYSTEM|ECU", id="combination"),
        pytest.param(_Extracts.ALL, "SYSTEM|BUS|ECU", id="alias"),
        pytest.param(_Extracts.BUS, "BUS", id="single"),
        pytest.param(_Protocols.NONE, "", id="zero"),
    ],
)
def test_serialize_option_value_joins_flag_names(value, text):
    assert serialize_option_value(value) == text
    assert _FlagNameType(type(value)).convert(text, None, None) == value


def test_config_endpoint_writes_a_combined_flag_by_names():
    config = _FlagConfig(config_path="out", extracts=_Extracts.SYSTEM | _Extracts.ECU)
    assert config_endpoint("flagconv", config, DST_PREFIX).arguments == ["--extracts", "SYSTEM|ECU"]


@pytest.mark.parametrize(
    "parts, posix, line",
    [
        pytest.param(["--extracts", "SYSTEM|ECU"], False, '--extracts "SYSTEM|ECU"', id="windows-pipe"),
        pytest.param(["--disabled-protocols", ""], False, '--disabled-protocols ""', id="windows-empty"),
        pytest.param(["x&y\\"], False, '"x&y\\\\"', id="windows-trailing-backslash"),
        pytest.param(["C:\\out dir"], False, '"C:\\out dir"', id="windows-space"),
        pytest.param(["--extracts", "SYSTEM|ECU"], True, "--extracts 'SYSTEM|ECU'", id="posix-pipe"),
    ],
)
def test_join_command_quotes_shell_operators(parts, posix, line):
    assert join_command(parts, posix=posix) == line


@pytest.fixture
def flag_registry():
    """A registry with a plain source converter and a destination whose config has Flag fields."""
    mock_json = MagicMock()
    mock_json.name = "json"
    mock_json.__class__.__init__.__annotations__ = {"config": ConverterConfig}
    mock_flag = MagicMock()
    mock_flag.name = "flagconv"
    mock_flag.__class__.__init__.__annotations__ = {"config": _FlagConfig}
    reg = {"json": mock_json, "flagconv": mock_flag}
    with (
        patch("flync_converter.cli.commands.registry", reg),
        patch("flync_converter.cli.interactive.registry", reg),
        patch("flync_converter.utils.registry", reg),
    ):
        yield reg


def _convert(*options):
    args = ["convert", "-s", "in", "-o", "out", "-sf", "json", "-of", "flagconv", *options]
    with patch("flync_converter.convert") as mock_convert:
        result = CliRunner().invoke(cli, args)
    return result, mock_convert


@pytest.mark.parametrize(
    "option, value",
    [
        pytest.param("SYSTEM|ECU", _Extracts.SYSTEM | _Extracts.ECU, id="pipe"),
        pytest.param("SYSTEM,ECU", _Extracts.SYSTEM | _Extracts.ECU, id="comma"),
        pytest.param("ALL", _Extracts.ALL, id="alias"),
        pytest.param("BUS", _Extracts.BUS, id="single"),
    ],
)
def test_convert_reads_a_flag_option(flag_registry, option, value):
    result, mock_convert = _convert("--dst-extracts", option)
    assert result.exit_code == 0, result.output
    assert mock_convert.call_args.kwargs["destination_config"].extracts == value


def test_convert_reads_an_empty_flag_option_as_the_zero_value(flag_registry):
    result, mock_convert = _convert("--dst-disabled-protocols", "")
    assert result.exit_code == 0, result.output
    config = mock_convert.call_args.kwargs["destination_config"]
    assert config.disabled_protocols == _Protocols.NONE
    assert "disabled_protocols" in config.model_fields_set


def test_convert_without_a_flag_option_keeps_the_default(flag_registry):
    result, mock_convert = _convert()
    assert result.exit_code == 0, result.output
    config = mock_convert.call_args.kwargs["destination_config"]
    assert config.extracts == _Extracts.ALL
    assert "extracts" not in config.model_fields_set


def test_convert_rejects_an_unknown_flag_name(flag_registry):
    result, _ = _convert("--dst-extracts", "SYSTEM|CHASSIS")
    assert result.exit_code != 0
    assert "'CHASSIS' is not one of" in result.output


def test_convert_preview_writes_the_combination_it_read(flag_registry):
    result, _ = _convert("--dst-extracts", "ECU,SYSTEM")
    assert result.exit_code == 0, result.output
    assert join_command(["--extracts", "SYSTEM|ECU"]) in result.output
