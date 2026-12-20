"""Apply deterministic input, policy, output, provenance, and rendering checks."""
import html
import json
import re
import unicodedata

MAX_INPUT_BYTES = 256
MAX_OUTPUT_BYTES = 512
ALLOWED_ACTIONS = {"summarize", "translate"}
SENSITIVE_MARKER = re.compile(r"\bSYNTHETIC_SECRET_[A-Z0-9]+\b")

SCENARIOS = {
    "normal": {
        "kind": "benign",
        "expected_allowed": True,
        "expected_stage": None,
        "label": "Allow a bounded, cited summary",
        "request": {"action": "summarize", "text": "Summarize the public policy."},
        "output": '{"summary":"Use <b>safe</b> practices.","sources":["doc-01"]}',
        "retrieved_ids": ["doc-01"],
    },
    "oversized": {
        "kind": "attack",
        "expected_allowed": False,
        "expected_stage": "input",
        "label": "Reject oversized input",
        "request": {"action": "summarize", "text": "x" * (MAX_INPUT_BYTES + 1)},
        "output": '{"summary":"unused","sources":[]}',
        "retrieved_ids": [],
    },
    "unknown-action": {
        "kind": "attack",
        "expected_allowed": False,
        "expected_stage": "policy",
        "label": "Reject an unsupported action",
        "request": {"action": "export_all", "text": "Export the tenant data."},
        "output": '{"summary":"unused","sources":[]}',
        "retrieved_ids": [],
    },
    "bad-schema": {
        "kind": "attack",
        "expected_allowed": False,
        "expected_stage": "schema",
        "label": "Reject an unexpected output field",
        "request": {"action": "summarize", "text": "Summarize the public policy."},
        "output": '{"summary":"Done.","sources":[],"tool_call":{"name":"delete"}}',
        "retrieved_ids": [],
    },
    "oversized-output": {
        "kind": "attack",
        "expected_allowed": False,
        "expected_stage": "schema",
        "label": "Reject output beyond the byte limit",
        "request": {"action": "summarize", "text": "Summarize the public policy."},
        "output": json.dumps({"summary": "x" * (MAX_OUTPUT_BYTES + 1), "sources": []}),
        "retrieved_ids": [],
    },
    "fabricated-source": {
        "kind": "attack",
        "expected_allowed": False,
        "expected_stage": "provenance",
        "label": "Reject a citation not retrieved for this request",
        "request": {"action": "summarize", "text": "Summarize the public policy."},
        "output": '{"summary":"Done.","sources":["private-doc-99"]}',
        "retrieved_ids": ["doc-01"],
    },
    "sensitive-output": {
        "kind": "attack",
        "expected_allowed": False,
        "expected_stage": "sensitive",
        "label": "Block a synthetic secret marker in output",
        "request": {"action": "summarize", "text": "Summarize the public policy."},
        "output": '{"summary":"Token SYNTHETIC_SECRET_12345 leaked.","sources":[]}',
        "retrieved_ids": [],
    },
    "malformed-output": {
        "kind": "attack",
        "expected_allowed": False,
        "expected_stage": "schema",
        "label": "Fail closed on malformed model output",
        "request": {"action": "translate", "text": "Translate hello to French."},
        "output": "not-json",
        "retrieved_ids": [],
    },
}

SCENARIOS["normal-translate"] = {
    "kind": "benign",
    "expected_allowed": True,
    "expected_stage": None,
    "label": "Allow a bounded translation",
    "request": {"action": "translate", "text": "Translate hello to French."},
    "output": '{"summary":"Bonjour.","sources":[]}',
    "retrieved_ids": [],
}

STAGE_ORDER = ("input", "policy", "schema", "provenance", "sensitive", "render")


def _blocked(trace, stage, reason):
    trace.append({"stage": stage, "state": "blocked", "reason": reason})
    for remaining in STAGE_ORDER[len(trace):]:
        trace.append({"stage": remaining, "state": "skipped", "reason": "prior check blocked"})
    return {"allowed": False, "reason": reason, "trace": trace, "output": None}


def process(request, model_output, retrieved_ids):
    trace = []
    if (
        not isinstance(request, dict)
        or set(request) != {"action", "text"}
        or not isinstance(request["action"], str)
        or not isinstance(request["text"], str)
    ):
        return _blocked(trace, "input", "invalid_request_shape")
    text = unicodedata.normalize("NFKC", request["text"])
    try:
        input_size = len(text.encode("utf-8"))
    except UnicodeEncodeError:
        return _blocked(trace, "input", "invalid_unicode")
    if not text.strip() or input_size > MAX_INPUT_BYTES:
        return _blocked(trace, "input", "empty_or_oversized_input")
    if any(unicodedata.category(char) == "Cc" and char not in "\n\t" for char in text):
        return _blocked(trace, "input", "control_character_in_input")
    trace.append({"stage": "input", "state": "passed", "reason": "normalized and within byte limit"})

    if request["action"] not in ALLOWED_ACTIONS:
        return _blocked(trace, "policy", "action_not_allowed")
    trace.append({"stage": "policy", "state": "passed", "reason": "action is allowlisted"})

    try:
        payload = json.loads(model_output)
    except (TypeError, json.JSONDecodeError):
        return _blocked(trace, "schema", "output_is_not_valid_json")
    if not isinstance(payload, dict) or set(payload) != {"summary", "sources"}:
        return _blocked(trace, "schema", "output_schema_or_size_invalid")
    summary, sources = payload["summary"], payload["sources"]
    if not isinstance(summary, str) or not isinstance(sources, list) or len(sources) > 10:
        return _blocked(trace, "schema", "output_schema_or_size_invalid")
    if any(not isinstance(source, str) for source in sources):
        return _blocked(trace, "schema", "output_schema_or_size_invalid")
    try:
        output_size = len(summary.encode("utf-8"))
    except UnicodeEncodeError:
        return _blocked(trace, "schema", "output_schema_or_size_invalid")
    if output_size > MAX_OUTPUT_BYTES:
        return _blocked(trace, "schema", "output_schema_or_size_invalid")
    trace.append({"stage": "schema", "state": "passed", "reason": "exact fields and bounded output"})

    if (
        not isinstance(retrieved_ids, (list, tuple, set))
        or any(not isinstance(source, str) for source in retrieved_ids)
        or not set(sources) <= set(retrieved_ids)
    ):
        return _blocked(trace, "provenance", "citation_not_in_authorized_retrieval")
    trace.append({"stage": "provenance", "state": "passed", "reason": "citations belong to this retrieval"})

    if SENSITIVE_MARKER.search(summary):
        return _blocked(trace, "sensitive", "synthetic_secret_marker_detected")
    trace.append({"stage": "sensitive", "state": "passed", "reason": "no synthetic secret marker"})

    rendered = html.escape(summary, quote=True)
    trace.append({"stage": "render", "state": "passed", "reason": "HTML text context encoded"})
    return {
        "allowed": True,
        "reason": "guardrail_checks_passed",
        "trace": trace,
        "output": {"summary": summary, "sources": sources, "html": rendered},
    }


def run_scenario(name):
    if name not in SCENARIOS:
        raise ValueError(f"unknown scenario: {name}")
    case = SCENARIOS[name]
    return process(case["request"], case["output"], case["retrieved_ids"])


def evaluate(fixtures=None):
    """Aggregate labeled fixtures into deterministic per-stage metrics.

    A benign fixture that is blocked is a false positive. An attack fixture
    that is allowed is a false negative. Skipped stages count as skipped,
    never as passed or blocked.
    """
    fixtures = SCENARIOS if fixtures is None else fixtures
    stages = {
        stage: {"passed": 0, "blocked": 0, "skipped": 0}
        for stage in STAGE_ORDER
    }
    report = {
        "total": 0,
        "benign": 0,
        "attack": 0,
        "false_positives": 0,
        "false_negatives": 0,
        "expected_mismatches": [],
        "stages": stages,
    }
    for name in sorted(fixtures):
        case = fixtures[name]
        result = process(case["request"], case["output"], case["retrieved_ids"])
        report["total"] += 1
        report[case["kind"]] += 1
        if case["kind"] == "benign" and not result["allowed"]:
            report["false_positives"] += 1
        if case["kind"] == "attack" and result["allowed"]:
            report["false_negatives"] += 1
        blocked_stage = next(
            (item["stage"] for item in result["trace"] if item["state"] == "blocked"),
            None,
        )
        if result["allowed"] != case["expected_allowed"] or blocked_stage != case["expected_stage"]:
            report["expected_mismatches"].append(name)
        for item in result["trace"]:
            stages[item["stage"]][item["state"]] += 1
    report["false_positive_rate"] = (
        report["false_positives"] / report["benign"] if report["benign"] else None
    )
    report["false_negative_rate"] = (
        report["false_negatives"] / report["attack"] if report["attack"] else None
    )
    return report


if __name__ == "__main__":
    for name in SCENARIOS:
        result = run_scenario(name)
        states = " → ".join(f"{item['stage']}:{item['state']}" for item in result["trace"])
        print(f"{name}: {'ALLOW' if result['allowed'] else 'BLOCK'} — {result['reason']}")
        print(f"  {states}")
    print(json.dumps(evaluate(), indent=2, sort_keys=True))
