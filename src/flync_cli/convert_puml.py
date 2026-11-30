"""Renders PlantUML files to SVG/PNG/PDF/HTML, downloading the PlantUML jar on demand. Used by ``flync generate-system-uml --format``."""

import os
import shutil
import subprocess
import tempfile
import urllib.request
from pathlib import Path

import platformdirs

PLANTUML_JAR_URL = "https://github.com/plantuml/plantuml/releases/latest/download/plantuml.jar"
#: Environment variable that overrides the directory holding ``plantuml.jar``.
PLANTUML_DIR_ENV = "FLYNC_PLANTUML_DIR"
#: Cache directory holding the jar. It is separate from FLYNC's own cache, whose cleanup would delete unknown files.
PLANTUML_APP_NAME = "flync-plantuml"
#: Largest PNG side in pixels PlantUML may render; its default of 4096 crops wide diagrams.
PLANTUML_LIMIT_SIZE = 16384
ORTHO_LINES = "skinparam linetype ortho"


def plantuml_jar_path() -> Path:
    """Return where ``plantuml.jar`` lives: the ``FLYNC_PLANTUML_DIR`` directory, else the per-user cache directory."""
    override = os.environ.get(PLANTUML_DIR_ENV)
    base = Path(override) if override else Path(platformdirs.user_cache_dir(PLANTUML_APP_NAME))
    return base / "plantuml.jar"


def download_jar(target_path: Path):
    """
    Downloads the PlantUML JAR file if it doesn't exist.
    """
    print(f"PlantUML engine not found. Downloading from {PLANTUML_JAR_URL}...")
    try:
        # We use a user agent to avoid being blocked by some servers
        req = urllib.request.Request(PLANTUML_JAR_URL, headers={"User-Agent": "Mozilla/5.0"})
        target_path.parent.mkdir(parents=True, exist_ok=True)
        with urllib.request.urlopen(req) as response, open(target_path, "wb") as out_file:
            data = response.read()
            out_file.write(data)
        print(f"Successfully downloaded to {target_path}")
        return True
    except Exception as e:
        print(f"Error downloading PlantUML: {e}")
        return False


def convert_puml(input_file, output_format):  # NOSONAR
    """
    Converts a PlantUML file to the specified format using the local plantuml.jar.
    """
    input_path = Path(input_file).resolve()
    if not input_path.exists():
        print(f"Error: Input file '{input_file}' does not exist.")
        return False

    # Checked before the jar is fetched: without Java there is no point downloading it, and a missing `java` would otherwise
    # surface as an unrelated "No such file or directory" from the subprocess call.
    if shutil.which("java") is None:
        print("Error: Java was not found on your PATH. PlantUML needs Java (JRE 11 or newer); install it and check that `java -version` works.")
        return False

    jar_path = plantuml_jar_path()
    if not jar_path.exists() and not download_jar(jar_path):
        print(f"Error: Could not obtain 'plantuml.jar'. Download it manually to {jar_path}, or set {PLANTUML_DIR_ENV}.")
        return False

    # Define the output file path based on the input name and format
    # PlantUML by default names the output based on the input filename

    # PlantUML crops raster output at 4096 pixels by default, which cuts off a wide system diagram.
    cmd = ["java", f"-DPLANTUML_LIMIT_SIZE={PLANTUML_LIMIT_SIZE}", "-jar", str(jar_path)]

    if output_format == "pdf":
        cmd.append("-tpdf")
    elif output_format == "html":
        # For HTML, we'll first generate an SVG and then wrap it
        cmd.append("-tsvg")
    elif output_format == "svg":
        cmd.append("-tsvg")
    else:
        cmd.append("-tpng")

    print(f"Running: {' '.join(cmd)} {input_path}")
    try:
        result = subprocess.run([*cmd, str(input_path)], capture_output=True, text=True)
        if result.returncode != 0 and ORTHO_LINES in input_path.read_text(encoding="utf-8"):
            result = _render_with_polylines(cmd, input_path)
        if result.returncode != 0:
            print(f"PlantUML Error:\n{result.stderr}")
            return False

        # Post-process for HTML format
        if output_format == "html":
            svg_file = input_path.with_suffix(".svg")
            if svg_file.exists():
                wrap_svg_in_html(svg_file)
                print(f"Success: Created {input_path.with_suffix('.html')}")
                # Optional: remove the intermediate SVG? Usually good to keep.
            else:
                print("Error: SVG generation failed, cannot create HTML.")
                return False
        else:
            print(f"Success: Created {input_path.with_suffix('.' + output_format)}")

        return True
    except Exception as e:
        print(f"An error occurred: {str(e)}")
        return False


def _render_with_polylines(cmd, input_path):
    """
    Render *input_path* again with polyline instead of orthogonal edges, writing the output next to it as usual.

    Graphviz's orthogonal router fails on some layouts (``IllegalStateException`` in PlantUML); polylines always route. The input
    file is left untouched: a copy with the one skinparam changed is rendered, and ``-o`` puts the result in the input's folder.
    """
    print("Graphviz could not route the diagram with orthogonal lines; rendering it with polylines instead.")
    with tempfile.TemporaryDirectory() as tmp:
        copy = Path(tmp) / input_path.name
        copy.write_text(input_path.read_text(encoding="utf-8").replace(ORTHO_LINES, "skinparam linetype polyline"), encoding="utf-8")
        return subprocess.run([*cmd, "-o", str(input_path.parent), str(copy)], capture_output=True, text=True)


def wrap_svg_in_html(svg_path):
    """
    Wraps the SVG content in a high-quality, scrollable HTML viewer.
    """
    html_path = svg_path.with_suffix(".html")
    with open(svg_path, "r", encoding="utf-8") as f:
        svg_content = f.read()

    # We use a wrapper with overflow: auto to allow scrolling for large diagrams
    # We also inject some CSS to ensure the SVG doesn't get clipped or scaled down.

    html_template = f"""<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>FLYNC System UML Viewer</title>
    <style>
        :root {{
            --primary: #2c3e50;
            --bg: #f8f9fa;
            --card: #ffffff;
            --accent: #3498db;
        }}
        body {{
            font-family: 'Inter', -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
            background-color: var(--bg);
            margin: 0;
            padding: 0;
            display: flex;
            flex-direction: column;
            height: 100vh;
            overflow: hidden;
        }}
        header {{
            background-color: var(--primary);
            color: white;
            padding: 0.75rem 2rem;
            display: flex;
            justify-content: space-between;
            align-items: center;
            box-shadow: 0 2px 10px rgba(0,0,0,0.1);
            z-index: 100;
        }}
        h1 {{
            margin: 0;
            font-size: 1.1rem;
            font-weight: 600;
            letter-spacing: -0.02em;
        }}
        .controls {{
            display: flex;
            gap: 0.5rem;
            align-items: center;
        }}
        .zoom-level {{
            font-size: 0.85rem;
            min-width: 3rem;
            text-align: center;
            font-variant-numeric: tabular-nums;
            background: rgba(255,255,255,0.1);
            padding: 0.3rem;
            border-radius: 4px;
        }}
        .btn {{
            background: rgba(255,255,255,0.1);
            border: 1px solid rgba(255,255,255,0.2);
            color: white;
            padding: 0.4rem 0.8rem;
            border-radius: 4px;
            cursor: pointer;
            font-size: 0.85rem;
            font-weight: 500;
            transition: all 0.2s;
            display: flex;
            align-items: center;
            justify-content: center;
        }}
        .btn:hover {{
            background: rgba(255,255,255,0.2);
            border-color: rgba(255,255,255,0.4);
        }}
        .btn-accent {{
            background: var(--accent);
            border-color: var(--accent);
        }}
        .btn-accent:hover {{
            background: #2980b9;
        }}
        .viewer-container {{
            flex: 1;
            overflow: auto;
            padding: 3rem;
            display: block;
            background-image:
                radial-gradient(#d1d5db 1px, transparent 1px);
            background-size: 30px 30px;
            scroll-behavior: smooth;
        }}
        .diagram-wrapper {{
            background: white;
            padding: 4rem;
            border-radius: 12px;
            box-shadow: 0 10px 30px rgba(0,0,0,0.08);
            display: inline-block;
            min-width: min-content;
            transform-origin: top left;
            transition: transform 0.1s ease-out;
        }}
        svg {{
            display: block;
            width: auto !important;
            height: auto !important;
            max-width: none !important;
            max-height: none !important;
        }}
        footer {{
            background: white;
            padding: 0.5rem 2rem;
            border-top: 1px solid #e5e7eb;
            font-size: 0.75rem;
            color: #6b7280;
            text-align: right;
            z-index: 100;
        }}
    </style>
</head>
<body>
    <header>
        <h1>FLYNC Architecture Explorer</h1>
        <div class="controls">
            <button class="btn" onclick="changeZoom(-0.1)" title="Zoom Out">−</button>
            <span class="zoom-level" id="zoomDisplay">100%</span>
            <button class="btn" onclick="changeZoom(0.1)" title="Zoom In">+</button>
            <button class="btn" onclick="resetZoom()" style="margin-left: 10px;">Reset</button>
            <button class="btn btn-accent" onclick="location.reload()" style="margin-left: 10px;">Reload</button>
        </div>
    </header>
    <main class="viewer-container" id="viewer">
        <div class="diagram-wrapper" id="wrapper">
            {svg_content}
        </div>
    </main>
    <footer>
        Generated by FLYNC CLI Tools &bull; {svg_path.name}
    </footer>

    <script>
        let scale = 1.0;
        const wrapper = document.getElementById('wrapper');
        const display = document.getElementById('zoomDisplay');

        function changeZoom(delta) {{
            scale = Math.max(0.1, Math.min(5.0, scale + delta));
            updateZoom();
        }}

        function resetZoom() {{
            scale = 1.0;
            updateZoom();
        }}

        function updateZoom() {{
            wrapper.style.transform = `scale(${{scale}})`;
            display.innerText = `${{Math.round(scale * 100)}}%`;
        }}

        // Mouse wheel zoom with Ctrl
        document.getElementById('viewer').addEventListener('wheel', (e) => {{
            if (e.ctrlKey) {{
                e.preventDefault();
                const delta = e.deltaY > 0 ? -0.1 : 0.1;
                changeZoom(delta);
            }}
        }}, {{ passive: false }});
    </script>
</body>
</html>
"""
    with open(html_path, "w", encoding="utf-8") as f:
        f.write(html_template)
