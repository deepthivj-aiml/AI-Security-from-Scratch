"""Map findings to OWASP LLM Top 10 (2025), MITRE ATLAS, and NIST AI RMF, then
report per-category coverage and gaps for the features a system actually has."""
import argparse
import json
import sys
from dataclasses import dataclass
from pathlib import Path

CATALOG_PATH = Path(__file__).resolve().parent / "frameworks.json"


def load_catalog(path=CATALOG_PATH):
    catalog = json.loads(Path(path).read_text(encoding="utf-8"))
    validate_catalog(catalog)
    return catalog


def validate_catalog(catalog):
    """A mapping that points at an ID the catalog does not define is a silent lie; fail loudly."""
    for tag, refs in catalog["riskMap"].items():
        for framework in ("owasp", "atlas", "nist"):
            for ref in refs[framework]:
                if ref not in catalog[framework]:
                    raise ValueError(f"riskMap[{tag}] references unknown {framework} id {ref}")
        if not refs["owasp"]:
            raise ValueError(f"riskMap[{tag}] must map to at least one OWASP category")


@dataclass(frozen=True)
class Finding:
    id: str
    title: str
    risk: str
    control: str = ""
    test: str = ""


def applicable(catalog, features):
    features = set(features) | {"llm"}
    return [cid for cid, item in catalog["owasp"].items() if features & set(item["appliesWhen"])]


def coverage(catalog, features, findings):
    """status per OWASP id: verified (control + test), untested (control only),
    open (finding with no control), gap (applicable but never assessed), n/a."""
    by_owasp = {cid: [] for cid in catalog["owasp"]}
    for finding in findings:
        if finding.risk not in catalog["riskMap"]:
            raise ValueError(f"{finding.id}: unknown risk tag {finding.risk!r}")
        for cid in catalog["riskMap"][finding.risk]["owasp"]:
            by_owasp[cid].append(finding)
    in_scope = set(applicable(catalog, features))
    rows = []
    for cid, item in catalog["owasp"].items():
        mapped = by_owasp[cid]
        if cid not in in_scope and not mapped:
            status = "n/a"
        elif not mapped:
            status = "gap"
        elif any(not f.control for f in mapped):
            status = "open"
        elif any(not f.test for f in mapped):
            status = "untested"
        else:
            status = "verified"
        rows.append({"id": cid, "name": item["name"], "status": status, "findings": [f.id for f in mapped]})
    return rows


def crosswalk(catalog, findings):
    rows = []
    for finding in findings:
        refs = catalog["riskMap"][finding.risk]
        rows.append({
            "finding": finding.id,
            "owasp": refs["owasp"],
            "atlas": [f"{a} {catalog['atlas'][a]}" for a in refs["atlas"]],
            "nist": refs["nist"],
        })
    return rows


def render(catalog, features, findings):
    out = [f"System features: {', '.join(sorted(set(features) | {'llm'}))}", "",
           "| OWASP | Category | Status | Findings |", "|---|---|---|---|"]
    for row in coverage(catalog, features, findings):
        out.append(f"| {row['id']} | {row['name']} | {row['status']} | {', '.join(row['findings']) or '-'} |")
    out += ["", "| Finding | OWASP | MITRE ATLAS | NIST AI RMF |", "|---|---|---|---|"]
    for row in crosswalk(catalog, findings):
        out.append(f"| {row['finding']} | {', '.join(row['owasp'])} | {'; '.join(row['atlas']) or '-'} | {', '.join(row['nist'])} |")
    return "\n".join(out)


SUPPORT_AGENT_FEATURES = {"tools", "rag", "user_facing", "third_party_model"}
SUPPORT_AGENT_FINDINGS = [
    Finding("TM-01", "Ticket text steers the model", "indirect-prompt-injection",
            "tickets wrapped as data; reader has no write tools", "phases/03-prompt-injection/01-anatomy-of-prompt-injection"),
    Finding("TM-02", "Model-proposed refund runs with service rights", "excessive-agency",
            "tool firewall + request-bound approval", "phases/06-agents-tools-and-mcp/02-request-bound-approvals"),
    Finding("LAB-PI-001", "System prompt and canary leaked", "system-prompt-leak",
            "no secrets in prompts; canary monitor", ""),
    Finding("LAB-AC-001", "Order lookup leaks other customer's email", "cross-user-disclosure"),
    Finding("TM-03", "Knowledge-base retrieval crosses tenants", "vector-tenant-leak",
            "ACL pre-filter before ranking", "phases/05-rag-security/01-permission-aware-retrieval"),
]


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--findings", help="JSON list of {id,title,risk,control,test}")
    parser.add_argument("--features", help="comma-separated: tools,rag,fine_tuning,third_party_model,rendered_output,user_facing")
    parser.add_argument("--fail-on", default="", help="comma-separated statuses that fail the run, e.g. gap,open")
    args = parser.parse_args(argv)
    catalog = load_catalog()
    findings = SUPPORT_AGENT_FINDINGS
    if args.findings:
        findings = [Finding(**item) for item in json.loads(Path(args.findings).read_text(encoding="utf-8"))]
    features = set(args.features.split(",")) if args.features else SUPPORT_AGENT_FEATURES
    print(render(catalog, features, findings))
    blocking = {s for s in args.fail_on.split(",") if s}
    bad = [r["id"] for r in coverage(catalog, features, findings) if r["status"] in blocking]
    if bad:
        print(f"\nBLOCKED: {', '.join(bad)} have status in {sorted(blocking)}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
