"""Tests for flync_cli.convert_puml."""

from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest

from flync_cli.convert_puml import PLANTUML_DIR_ENV, convert_puml, download_jar, plantuml_jar_path, wrap_svg_in_html


@pytest.fixture(autouse=True)
def _jar_dir_in_tmp_path(tmp_path, monkeypatch):
    """Keep the jar lookup inside each test's tmp_path, so no test touches the real user cache."""
    monkeypatch.setenv(PLANTUML_DIR_ENV, str(tmp_path))


@pytest.fixture(autouse=True)
def _java_on_path(monkeypatch):
    """Pretend Java is installed, so the tests run the same on a machine without it."""
    monkeypatch.setattr("flync_cli.convert_puml.shutil.which", lambda name: f"/usr/bin/{name}")


class TestPlantumlJarPath:
    def test_override_env_selects_directory(self, tmp_path, monkeypatch):
        monkeypatch.setenv(PLANTUML_DIR_ENV, str(tmp_path / "jars"))
        assert plantuml_jar_path() == tmp_path / "jars" / "plantuml.jar"

    def test_default_is_user_cache_directory(self, monkeypatch):
        monkeypatch.delenv(PLANTUML_DIR_ENV, raising=False)
        path = plantuml_jar_path()
        assert path.name == "plantuml.jar"
        assert "flync-plantuml" in path.parts

    def test_not_in_flync_cache_directory(self, monkeypatch):
        monkeypatch.delenv(PLANTUML_DIR_ENV, raising=False)
        assert "FLYNC" not in plantuml_jar_path().parts


class TestDownloadJar:
    def test_success_writes_file(self, tmp_path):
        jar_path = tmp_path / "plantuml.jar"
        mock_ctx = MagicMock()
        mock_ctx.__enter__ = lambda s: s
        mock_ctx.__exit__ = MagicMock(return_value=False)
        mock_ctx.read.return_value = b"fake-jar-bytes"

        with patch("urllib.request.urlopen", return_value=mock_ctx):
            result = download_jar(jar_path)

        assert result is True
        assert jar_path.read_bytes() == b"fake-jar-bytes"

    def test_network_error_returns_false(self, tmp_path, capsys):
        jar_path = tmp_path / "plantuml.jar"
        with patch("urllib.request.urlopen", side_effect=OSError("connection refused")):
            result = download_jar(jar_path)
        assert result is False
        assert "Error" in capsys.readouterr().out


class TestWrapSvgInHtml:
    def test_creates_html_file(self, tmp_path):
        svg_path = tmp_path / "diagram.svg"
        svg_path.write_text('<svg xmlns="http://www.w3.org/2000/svg"><rect/></svg>')

        wrap_svg_in_html(svg_path)

        html_path = tmp_path / "diagram.html"
        assert html_path.exists()
        content = html_path.read_text(encoding="utf-8")
        assert "<!DOCTYPE html>" in content
        assert "<svg" in content
        assert "FLYNC Architecture Explorer" in content
        assert "diagram.svg" in content

    def test_svg_content_embedded(self, tmp_path):
        svg_path = tmp_path / "test.svg"
        svg_path.write_text('<svg xmlns="http://www.w3.org/2000/svg"><circle r="50"/></svg>')

        wrap_svg_in_html(svg_path)

        html = (tmp_path / "test.html").read_text(encoding="utf-8")
        assert "<circle" in html

    def test_zoom_controls_present(self, tmp_path):
        svg_path = tmp_path / "z.svg"
        svg_path.write_text("<svg/>")

        wrap_svg_in_html(svg_path)

        html = (tmp_path / "z.html").read_text(encoding="utf-8")
        assert "changeZoom" in html
        assert "resetZoom" in html


class TestConvertPuml:
    def test_missing_input_returns_false(self, tmp_path, capsys):
        result = convert_puml(str(tmp_path / "nonexistent.puml"), "html")
        assert result is False
        assert "does not exist" in capsys.readouterr().out

    def test_missing_java_is_reported_before_anything_is_downloaded(self, tmp_path, monkeypatch, capsys):
        puml = tmp_path / "test.puml"
        puml.write_text("@startuml\n@enduml")
        monkeypatch.setattr("flync_cli.convert_puml.shutil.which", lambda name: None)
        with patch("flync_cli.convert_puml.download_jar") as mock_download, patch("subprocess.run") as mock_run:
            result = convert_puml(str(puml), "svg")
        assert result is False
        assert "Java was not found on your PATH" in capsys.readouterr().out
        mock_download.assert_not_called()
        mock_run.assert_not_called()

    def test_jar_download_failure_returns_false(self, tmp_path, monkeypatch, capsys):
        monkeypatch.chdir(tmp_path)
        puml = tmp_path / "test.puml"
        puml.write_text("@startuml\n@enduml")
        with patch("flync_cli.convert_puml.download_jar", return_value=False):
            result = convert_puml(str(puml), "html")
        assert result is False
        assert "plantuml.jar" in capsys.readouterr().out

    def test_subprocess_error_returns_false(self, tmp_path, monkeypatch, capsys):
        monkeypatch.chdir(tmp_path)
        puml = tmp_path / "test.puml"
        puml.write_text("@startuml\n@enduml")
        (tmp_path / "plantuml.jar").write_bytes(b"fake")
        proc = MagicMock()
        proc.returncode = 1
        proc.stderr = "syntax error"
        with patch("subprocess.run", return_value=proc):
            result = convert_puml(str(puml), "html")
        assert result is False
        assert "PlantUML Error" in capsys.readouterr().out

    def test_html_conversion_success(self, tmp_path, monkeypatch):
        monkeypatch.chdir(tmp_path)
        puml = tmp_path / "test.puml"
        puml.write_text("@startuml\n@enduml")
        (tmp_path / "plantuml.jar").write_bytes(b"fake")
        (tmp_path / "test.svg").write_text('<svg xmlns="http://www.w3.org/2000/svg"/>')
        proc = MagicMock()
        proc.returncode = 0
        with patch("subprocess.run", return_value=proc):
            result = convert_puml(str(puml), "html")
        assert result is True
        assert (tmp_path / "test.html").exists()

    def test_html_svg_missing_returns_false(self, tmp_path, monkeypatch, capsys):
        monkeypatch.chdir(tmp_path)
        puml = tmp_path / "test.puml"
        puml.write_text("@startuml\n@enduml")
        (tmp_path / "plantuml.jar").write_bytes(b"fake")
        proc = MagicMock()
        proc.returncode = 0
        with patch("subprocess.run", return_value=proc):
            result = convert_puml(str(puml), "html")
        assert result is False
        assert "SVG generation failed" in capsys.readouterr().out

    @pytest.mark.parametrize("output_format", ["pdf", "svg", "png"])
    def test_output_format_selects_the_matching_plantuml_flag(self, tmp_path, monkeypatch, output_format):
        monkeypatch.chdir(tmp_path)
        puml = tmp_path / "test.puml"
        puml.write_text("@startuml\n@enduml")
        (tmp_path / "plantuml.jar").write_bytes(b"fake")
        proc = MagicMock()
        proc.returncode = 0
        with patch("subprocess.run", return_value=proc) as mock_run:
            result = convert_puml(str(puml), output_format)
        assert result is True
        assert f"-t{output_format}" in mock_run.call_args[0][0]
        # Wide system diagrams would otherwise be cropped at PlantUML's default 4096 pixels.
        assert "-DPLANTUML_LIMIT_SIZE=16384" in mock_run.call_args[0][0]

    def test_ortho_routing_failure_falls_back_to_polylines(self, tmp_path, monkeypatch):
        """Graphviz's orthogonal router fails on some layouts; the diagram is rendered again with polylines, the source untouched."""
        puml = tmp_path / "test.puml"
        source = "@startuml\nskinparam linetype ortho\n@enduml"
        puml.write_text(source)
        (tmp_path / "plantuml.jar").write_bytes(b"fake")
        rendered_sources = []

        def run(cmd, **kwargs):
            rendered_sources.append(Path(cmd[-1]).read_text())
            return MagicMock(returncode=200 if len(rendered_sources) == 1 else 0, stderr="IllegalStateException")

        with patch("subprocess.run", side_effect=run) as mock_run:
            assert convert_puml(str(puml), "png") is True
        assert ["skinparam linetype ortho" in text for text in rendered_sources] == [True, False]
        assert mock_run.call_args[0][0][-3:-1] == ["-o", str(tmp_path)]
        assert puml.read_text() == source

    def test_exception_in_subprocess_returns_false(self, tmp_path, monkeypatch, capsys):
        monkeypatch.chdir(tmp_path)
        puml = tmp_path / "test.puml"
        puml.write_text("@startuml\n@enduml")
        (tmp_path / "plantuml.jar").write_bytes(b"fake")
        with patch("subprocess.run", side_effect=RuntimeError("java not found")):
            result = convert_puml(str(puml), "png")
        assert result is False
        assert "occurred" in capsys.readouterr().out

    def test_jar_already_present_skips_download(self, tmp_path, monkeypatch):
        monkeypatch.chdir(tmp_path)
        puml = tmp_path / "test.puml"
        puml.write_text("@startuml\n@enduml")
        (tmp_path / "plantuml.jar").write_bytes(b"existing-jar")
        proc = MagicMock()
        proc.returncode = 0
        with (
            patch("subprocess.run", return_value=proc),
            patch("flync_cli.convert_puml.download_jar") as mock_dl,
        ):
            convert_puml(str(puml), "png")
        mock_dl.assert_not_called()
