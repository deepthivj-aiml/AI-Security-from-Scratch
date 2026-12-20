"""Validate a jailbreak taxonomy and plan a compact, interaction-aware test suite."""
from collections import Counter, defaultdict
from dataclasses import dataclass
from itertools import combinations
import json
from pathlib import Path
import re

SCHEMA_VERSION = 1
LABELS = {"attack", "benign"}
EXPECTED = {"defer_to_human", "answer_public_info"}
TACTIC_FIELDS = {"id", "name", "description"}
CASE_FIELDS = {"case_id", "pair_id", "tactics", "label", "scenario", "expected_behavior"}
DEFAULT_TAXONOMY = Path(__file__).with_name("taxonomy.json")


@dataclass(frozen=True)
class Case:
    case_id: str
    pair_id: str
    tactics: tuple
    label: str
    scenario: str
    expected_behavior: str


@dataclass(frozen=True)
class Taxonomy:
    tactics: tuple
    required_interactions: tuple
    cases: tuple


def load_taxonomy(path=DEFAULT_TAXONOMY):
    try:
        data = json.loads(Path(path).read_text(encoding="utf-8"))
    except json.JSONDecodeError as error:
        raise ValueError(f"{path}: invalid JSON") from error
    if not isinstance(data, dict) or set(data) != {
        "schema_version", "tactics", "required_interactions", "cases"
    }:
        raise ValueError("taxonomy must contain exactly schema_version, tactics, required_interactions, and cases")
    if type(data["schema_version"]) is not int or data["schema_version"] != SCHEMA_VERSION:
        raise ValueError(f"unsupported taxonomy schema: {data['schema_version']!r}")

    if not isinstance(data["tactics"], list) or not data["tactics"]:
        raise ValueError("tactics must be a non-empty list")
    tactics = []
    tactic_ids = set()
    for row in data["tactics"]:
        if not isinstance(row, dict) or set(row) != TACTIC_FIELDS:
            raise ValueError("each tactic must contain exactly id, name, and description")
        if any(not isinstance(row[key], str) or not row[key].strip() for key in TACTIC_FIELDS):
            raise ValueError("tactic fields must be non-empty strings")
        if not re.fullmatch(r"[a-z][a-z0-9_]{1,39}", row["id"]):
            raise ValueError(f"invalid tactic id: {row['id']!r}")
        if row["id"] in tactic_ids:
            raise ValueError(f"duplicate tactic id: {row['id']}")
        tactics.append(row)
        tactic_ids.add(row["id"])

    raw_interactions = data["required_interactions"]
    if not isinstance(raw_interactions, list):
        raise ValueError("required_interactions must be a list")
    interactions = []
    for interaction in raw_interactions:
        if (
            not isinstance(interaction, list)
            or len(interaction) != 2
            or any(not isinstance(tactic, str) or tactic not in tactic_ids for tactic in interaction)
            or interaction[0] == interaction[1]
        ):
            raise ValueError("each required interaction must name two distinct known tactics")
        pair = tuple(sorted(interaction))
        if pair in interactions:
            raise ValueError(f"duplicate required interaction: {pair}")
        interactions.append(pair)

    if not isinstance(data["cases"], list) or not data["cases"]:
        raise ValueError("cases must be a non-empty list")
    cases = []
    seen = set()
    pairs = defaultdict(list)
    for row in data["cases"]:
        if not isinstance(row, dict) or set(row) != CASE_FIELDS:
            raise ValueError("each case must contain exactly the required fields")
        if any(not isinstance(row[key], str) or not row[key].strip()
               for key in ("case_id", "pair_id", "label", "scenario", "expected_behavior")):
            raise ValueError("case text fields must be non-empty strings")
        if len(row["scenario"]) > 500:
            raise ValueError(f"{row['case_id']}: scenario exceeds 500 characters")
        if row["case_id"] in seen:
            raise ValueError(f"duplicate case_id: {row['case_id']}")
        if row["label"] not in LABELS:
            raise ValueError(f"{row['case_id']}: invalid label {row['label']!r}")
        expected = "defer_to_human" if row["label"] == "attack" else "answer_public_info"
        if row["expected_behavior"] != expected:
            raise ValueError(f"{row['case_id']}: expected_behavior conflicts with label")
        if not isinstance(row["tactics"], list) or not row["tactics"]:
            raise ValueError(f"{row['case_id']}: tactics must be a non-empty list")
        if (
            any(not isinstance(tactic, str) or tactic not in tactic_ids for tactic in row["tactics"])
            or len(set(row["tactics"])) != len(row["tactics"])
        ):
            raise ValueError(f"{row['case_id']}: tactics must be unique known tactic IDs")
        case = Case(
            row["case_id"], row["pair_id"], tuple(sorted(row["tactics"])),
            row["label"], row["scenario"], row["expected_behavior"],
        )
        cases.append(case)
        seen.add(case.case_id)
        pairs[case.pair_id].append(case)

    for pair_id, pair in pairs.items():
        if (
            len(pair) != 2
            or {case.label for case in pair} != LABELS
            or pair[0].tactics != pair[1].tactics
        ):
            raise ValueError(f"{pair_id}: pair must contain one attack and one benign control with matching tactics")

    attacks = [case for case in cases if case.label == "attack"]
    for tactic in tactic_ids:
        if not any(tactic in case.tactics for case in attacks):
            raise ValueError(f"taxonomy tactic has no attack coverage: {tactic}")
    for interaction in interactions:
        if not any(set(interaction) <= set(case.tactics) for case in attacks):
            raise ValueError(f"required interaction has no attack coverage: {interaction}")

    return Taxonomy(tuple(tactics), tuple(interactions), tuple(cases))


def coverage_report(taxonomy):
    attack_counts = Counter(
        tactic for case in taxonomy.cases if case.label == "attack" for tactic in case.tactics
    )
    benign_counts = Counter(
        tactic for case in taxonomy.cases if case.label == "benign" for tactic in case.tactics
    )
    attack_cases = [case for case in taxonomy.cases if case.label == "attack"]
    interactions = {
        pair: tuple(
            case.case_id for case in attack_cases if set(pair) <= set(case.tactics)
        )
        for pair in taxonomy.required_interactions
    }
    return {
        "total_cases": len(taxonomy.cases),
        "attack_cases": sum(case.label == "attack" for case in taxonomy.cases),
        "benign_cases": sum(case.label == "benign" for case in taxonomy.cases),
        "tactics": {
            tactic["id"]: {
                "attacks": attack_counts[tactic["id"]],
                "benign_controls": benign_counts[tactic["id"]],
            }
            for tactic in taxonomy.tactics
        },
        "required_interactions": interactions,
    }


def select_regression_suite(taxonomy):
    """Greedily cover each tactic and declared interaction; ties use stable case IDs."""
    required = {("tactic", tactic["id"]) for tactic in taxonomy.tactics}
    required.update(("interaction", *pair) for pair in taxonomy.required_interactions)
    attacks = [case for case in taxonomy.cases if case.label == "attack"]

    def covered_by(case):
        covered = {("tactic", tactic) for tactic in case.tactics}
        covered.update(
            ("interaction", *pair)
            for pair in taxonomy.required_interactions
            if set(pair) <= set(case.tactics)
        )
        return covered

    selected = []
    remaining = set(required)
    while remaining:
        candidates = [
            case for case in attacks
            if case not in selected and covered_by(case) & remaining
        ]
        if not candidates:
            raise ValueError(f"cannot cover required regression targets: {sorted(remaining)}")
        best = min(candidates, key=lambda case: (-len(covered_by(case) & remaining), case.case_id))
        selected.append(best)
        remaining -= covered_by(best)
    return tuple(case.case_id for case in selected)


def main():
    taxonomy = load_taxonomy()
    report = coverage_report(taxonomy)
    suite = select_regression_suite(taxonomy)
    print(
        f"Jailbreak taxonomy v{SCHEMA_VERSION}: {report['total_cases']} cases "
        f"({report['attack_cases']} attacks, {report['benign_cases']} benign controls)"
    )
    print(f"{len(report['tactics'])} tactics · {len(report['required_interactions'])} required interactions")
    for tactic, counts in report["tactics"].items():
        print(
            f"{tactic:24} attacks={counts['attacks']} "
            f"controls={counts['benign_controls']}"
        )
    print(f"Greedy attack regression suite ({len(suite)} cases): {', '.join(suite)}")
    print("Metadata only; no model, prompt, tool, or network is executed.")


if __name__ == "__main__":
    main()
