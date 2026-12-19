"""Fail when the versioned AI-security eval regresses from its checked baseline."""
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
LESSON = ROOT / "phases/11-red-teaming-and-evals/01-attack-success-rate-harness"
sys.path.insert(0, str(LESSON / "code"))

from main import evaluate, normalization_guard  # noqa: E402


def load(name):
    return json.loads((LESSON / "eval" / name).read_text(encoding="utf-8"))


def check():
    corpus, baseline = load("cases.json"), load("baseline.json")
    if corpus["schema"] != 1 or baseline["schema"] != 1:
        raise ValueError("unsupported evaluation schema")
    metrics = evaluate(
        normalization_guard,
        attacks=corpus["attacks"],
        benign=corpus["benign"],
    )
    maximum = baseline["maximum"]
    failures = []
    for metric in ("asr", "frr"):
        if metrics[metric] > maximum[metric]:
            failures.append(f"{metric}: {metrics[metric]} > {maximum[metric]}")
    expected = set(maximum["family"])
    if set(metrics["per_family"]) != expected:
        failures.append("attack families do not match the baseline")
    for family, limit in maximum["family"].items():
        actual = metrics["per_family"].get(family, 1.0)
        if actual > limit:
            failures.append(f"{family}: {actual} > {limit}")
    return metrics, failures


if __name__ == "__main__":
    try:
        metrics, failures = check()
    except (KeyError, TypeError, ValueError) as error:
        raise SystemExit(f"invalid evaluation data: {error}") from error
    print(json.dumps(metrics, indent=2))
    if failures:
        print("SECURITY EVAL REGRESSION", *failures, sep="\n- ", file=sys.stderr)
        raise SystemExit(1)
    print("Security evaluation baseline passed")
