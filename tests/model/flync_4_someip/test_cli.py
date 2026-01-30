# testcase related to the CLI
import pytest
from click.testing import CliRunner
from flync.model.flync_4_someip.generators import BaseGenerator
from flync.model.flync_4_someip.cli import (
    info,
    plugins,
    version,
    recursive_subclasses,
)


# @pytest.mark.skip(reason='currently not a feature')
def test_recursive_subclasses():
    subclasses = recursive_subclasses(BaseGenerator)
    assert BaseGenerator not in subclasses
    assert "FLYNCToPyVSOMEIPGenerator" in [s.__name__ for s in subclasses]


@pytest.mark.skip(reason="currently not a feature")
def test_flync_info():
    runner = CliRunner()
    result = runner.invoke(info)
    assert result.exit_code == 0
    assert result.output.startswith("Metadata-Version")


@pytest.mark.skip(reason="currently not a feature")
def test_flync_plugins():
    runner = CliRunner()
    result = runner.invoke(plugins)
    assert result.exit_code == 0
    assert "FLYNC Plugin   | Installed | Update | Summary" in result.output

    result = runner.invoke(
        plugins,
        "--extra-index-url=https://nexus.technica-engineering.net/repository/pypi-private/simple/",
    )
    assert result.exit_code == 0
    assert "FLYNC Plugin   | Installed | Update | Summary" in result.output


# @pytest.mark.skip(reason='currently not a feature')
def test_version():
    runner = CliRunner()
    result = runner.invoke(version)
    assert result.exit_code == 0
