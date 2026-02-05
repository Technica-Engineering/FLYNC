from pathlib import Path
import subprocess

idx = Path(__file__).resolve().parts.index("flync-library")

PROJECT_BASE = Path(__file__).resolve().parents[idx + 1]
VALIDATE_WORKSPACE_SCRIPT = Path.joinpath(
    Path(__file__).resolve().parent, Path("validate_workspace.py")
)
EXAMPLES_DIR = PROJECT_BASE / "examples"


for example_dir in list(EXAMPLES_DIR.iterdir()):
    subprocess.run(
        [
            "poetry",
            "run",
            "python",
            VALIDATE_WORKSPACE_SCRIPT,
            example_dir,
        ]
    )
