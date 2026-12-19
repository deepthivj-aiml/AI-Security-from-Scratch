"""Generate an inventory of reusable artifacts shipped by course lessons."""
import argparse
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
INDEX = ROOT / "outputs" / "index.json"


def build():
    records = []
    for output in sorted(ROOT.glob("phases/*/*/outputs/skill-*.md")):
        lesson = output.parents[1]
        title = output.read_text(encoding="utf-8").partition("\n")[0].removeprefix("# Skill: ")
        records.append({
            "name": output.stem,
            "title": title,
            "phase": lesson.parent.name[:2],
            "lesson": lesson.name,
            "path": output.relative_to(ROOT).as_posix(),
        })
    return json.dumps({"count": len(records), "skills": records}, indent=2) + "\n"


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    generated = build()
    if args.check:
        if not INDEX.is_file() or INDEX.read_text(encoding="utf-8") != generated:
            raise SystemExit("outputs/index.json is stale; run python3 scripts/build_outputs.py")
        print(f"Artifact index is current ({json.loads(generated)['count']} skills)")
        return
    INDEX.parent.mkdir(exist_ok=True)
    INDEX.write_text(generated, encoding="utf-8")
    print(f"Wrote {INDEX.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
