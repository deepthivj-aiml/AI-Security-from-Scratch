"""Initialize and grade staged, standard-library learning projects."""
import argparse
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
PROJECTS = ROOT / "projects"


def manifest(project_id):
    root = (PROJECTS / project_id).resolve()
    if root.parent != PROJECTS.resolve() or not (root / "project.json").is_file():
        raise ValueError(f"unknown project: {project_id}")
    data = json.loads((root / "project.json").read_text(encoding="utf-8"))
    if data.get("id") != project_id or not data.get("stages"):
        raise ValueError("invalid project manifest")
    return root, data


def initialize(root, workspace):
    if workspace.exists() and any(workspace.iterdir()):
        raise ValueError(f"workspace is not empty: {workspace}")
    workspace.mkdir(parents=True, exist_ok=True)
    for item in (root / "starter").iterdir():
        shutil.copy2(item, workspace / item.name) if item.is_file() else shutil.copytree(item, workspace / item.name)
    print(f"Created {workspace}")
    print("Next: implement the starter file, then run stage 1 again.")


def local_command(language, tests):
    if language == "python":
        return [sys.executable, "-m", "unittest", "discover", "-s", str(tests), "-v"]
    if language == "typescript":
        return ["node", "--experimental-strip-types", "--test", *map(str, sorted(tests.glob("*.ts")))]
    raise ValueError(f"unsupported stage language: {language}")


def container_command(language, workspace, tests):
    common = [
        "docker", "run", "--rm", "--network=none", "--read-only",
        "--cap-drop=ALL", "--security-opt=no-new-privileges",
        "--pids-limit=64", "--memory=512m", "--tmpfs", "/tmp",
        "--mount", f"type=bind,src={workspace.resolve()},dst=/workspace,readonly",
        "--mount", f"type=bind,src={tests.resolve()},dst=/tests,readonly",
        "-w", "/workspace",
    ]
    if language == "python":
        return common + [
            "--env", "PYTHONPATH=/workspace", "python:3.12-slim",
            "python", "-m", "unittest", "discover", "-s", "/tests", "-v",
        ]
    if language == "typescript":
        files = [f"/tests/{path.name}" for path in sorted(tests.glob("*.ts"))]
        return common + [
            "--env", "GATEWAY_WORKSPACE=/workspace", "node:22.18-slim",
            "node", "--experimental-strip-types", "--test", *files,
        ]
    raise ValueError(f"unsupported stage language: {language}")


def grade(root, project, workspace, stages, strict, container):
    if container and not shutil.which("docker"):
        raise ValueError("--container requires Docker")
    failed = False
    for number in stages:
        stage = project["stages"][number - 1]
        tests = root / "stages" / stage["id"] / "tests"
        language = str(stage.get("language", project["languages"][0])).lower()
        command = container_command(language, workspace, tests) if container else local_command(language, tests)
        result = subprocess.run(
            command,
            cwd=workspace,
            env={
                **os.environ,
                "PYTHONPATH": str(workspace),
                "GATEWAY_WORKSPACE": str(workspace),
                "PYTHONDONTWRITEBYTECODE": "1",
            },
            text=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=30,
        )
        status = "PASS" if result.returncode == 0 else "FAIL"
        skipped = re.search(r"(?:skipped=|skipped\\s+)(\\d+)", result.stdout)
        if strict and skipped and int(skipped.group(1)):
            status = "FAIL"
            result.returncode = 1
        print(f"{status} Stage {number}: {stage['title']}")
        if result.returncode:
            failed = True
            print("\n".join(result.stdout.splitlines()[-12:]))
    return 1 if failed else 0


def parse_args():
    parser = argparse.ArgumentParser()
    parser.add_argument("project")
    parser.add_argument("--init", type=Path)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--stage", type=int)
    mode.add_argument("--all", action="store_true")
    parser.add_argument("--path", type=Path)
    parser.add_argument("--solution", action="store_true")
    parser.add_argument("--strict", action="store_true")
    parser.add_argument("--container", action="store_true",
                        help="run learner code in a read-only, no-network container")
    return parser.parse_args()


def main():
    args = parse_args()
    root, project = manifest(args.project)
    if args.init:
        initialize(root, args.init)
        return 0
    workspace = root / "solution" if args.solution else args.path
    if not workspace or not workspace.is_dir():
        raise SystemExit("choose --path WORKSPACE or --solution")
    stages = list(range(1, (args.stage or len(project["stages"])) + 1))
    if any(stage < 1 or stage > len(project["stages"]) for stage in stages):
        raise SystemExit(f"stage must be between 1 and {len(project['stages'])}")
    return grade(root, project, workspace, stages, args.strict, args.container)


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (OSError, subprocess.TimeoutExpired, ValueError) as error:
        raise SystemExit(f"error: {error}") from error
