"""Run the complete repository verification contract from one command."""
import argparse
from importlib.util import find_spec
import json
from pathlib import Path
import shutil
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]


def command(label, argv, cwd=ROOT):
    print(f"\n== {label} ==")
    result = subprocess.run(argv, cwd=cwd)
    if result.returncode:
        raise SystemExit(result.returncode)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--container", action="store_true",
                        help="also grade every project in the no-network container")
    args = parser.parse_args()
    if args.container and not shutil.which("docker"):
        raise SystemExit("--container requires Docker")
    command("Lesson and project structure", [sys.executable, "scripts/check_structure.py"])
    command("Lesson tests", [sys.executable, "scripts/run_tests.py"])
    command("Artifact index", [sys.executable, "scripts/build_outputs.py", "--check"])
    command("Site index", [sys.executable, "scripts/build_site_data.py", "--check"])
    command("Launch assets", [sys.executable, "scripts/build_launch_assets.py", "--check"])
    command("Security release gate", [sys.executable, "scripts/security_eval_gate.py"])
    for manifest in sorted((ROOT / "projects").glob("*/project.json")):
        data = json.loads(manifest.read_text(encoding="utf-8"))
        argv = [
            sys.executable, "scripts/project_test.py", data["id"],
            "--all", "--solution", "--strict",
        ]
        if args.container:
            argv.append("--container")
        command(f"Project: {data['title']}", argv)
    site_python = sys.executable
    if find_spec("markdown_it") is None:
        local = ROOT / ".venv/bin/python"
        if not local.is_file():
            raise SystemExit("install site dependencies with: python3 -m pip install -r requirements-site.txt")
        site_python = str(local)
    command(
        "Site and API tests",
        [site_python, "-m", "unittest", "discover", "-s", "tests", "-v"],
        ROOT / "scripts",
    )
    print("\nAll repository checks passed.")


if __name__ == "__main__":
    try:
        main()
    except (FileNotFoundError, json.JSONDecodeError, OSError) as error:
        raise SystemExit(f"verification failed: {error}") from error
