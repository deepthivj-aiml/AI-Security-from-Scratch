"""Run every lesson's tests in its own process (each lesson has a module named `main`)."""
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def main():
    code_dirs = sorted(p.parent for p in ROOT.glob("phases/*/*/code/tests"))
    failed = []
    for code_dir in code_dirs:
        lesson = code_dir.parent.relative_to(ROOT)
        result = subprocess.run(
            [sys.executable, "-m", "unittest", "discover", "-s", "tests"],
            cwd=code_dir, capture_output=True, text=True,
        )
        status = "PASS" if result.returncode == 0 else "FAIL"
        print(f"{status}  {lesson}")
        if result.returncode:
            failed.append(lesson)
            print(result.stderr)
    print(f"\n{len(code_dirs) - len(failed)}/{len(code_dirs)} lessons passed")
    return 1 if failed or not code_dirs else 0


if __name__ == "__main__":
    sys.exit(main())
