"""Lint security Architecture Decision Records (ADRs) so every decision is
traceable to a threat, verified by a test that exists, and never silently stale."""
import argparse
import re
import sys
from dataclasses import dataclass, field
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
ADR_DIR = Path(__file__).resolve().parent / "adrs"
STATUSES = {"Proposed", "Accepted", "Deprecated", "Superseded"}
REQUIRED_FIELDS = ["Status", "Date", "Deciders", "Threats", "Controls", "Verification"]
REQUIRED_SECTIONS = ["Context", "Decision", "Consequences", "Alternatives Considered"]
# Threat register from lessons 01-05: threat-model rows, lab findings, requirement IDs.
THREAT_REGISTER = {"TM-01", "TM-02", "TM-03", "LAB-PI-001", "LAB-AC-001", "COST-01",
                   "AUTHZ-14", "AUTHZ-15", "SSRF-01"}
EXPIRY_WARNING_DAYS = 30


@dataclass
class Adr:
    path: Path
    id: str
    title: str
    fields: dict
    sections: set
    issues: list = field(default_factory=list)


def parse(path):
    text = path.read_text(encoding="utf-8")
    heading = re.match(r"# (ADR-\d{4}): (.+)", text)
    adr_id, title = (heading.group(1), heading.group(2).strip()) if heading else ("?", path.stem)
    fields = {k: v.strip() for k, v in re.findall(r"^- ([A-Za-z-]+): (.+)$", text, re.M)}
    sections = set(re.findall(r"^## (.+?)\s*$", text, re.M))
    return Adr(path, adr_id, title, fields, sections)


def ids(value):
    return [v.strip() for v in value.split(",") if v.strip()]


def check_verification(value, root):
    """'path/to/test.py::test_name' must exist; 'manual: …' is allowed only for risk acceptances."""
    if value.startswith("manual:"):
        return "manual"
    file_part, _, test_name = value.partition("::")
    target = (root / file_part).resolve()
    if root.resolve() not in target.parents or not target.is_file():
        return f"verification file not found: {file_part}"
    if test_name and not re.search(rf"^\s*def {re.escape(test_name)}\(", target.read_text(encoding="utf-8"), re.M):
        return f"verification test not found: {test_name}"
    return None


def lint(adrs, today, register=THREAT_REGISTER, root=ROOT):
    """Return {adr_id: [(level, message)]}; level is 'error' or 'warn'."""
    by_id = {}
    for adr in adrs:
        if adr.id in by_id:
            adr.issues.append(("error", f"duplicate id also used by {by_id[adr.id].path.name}"))
        by_id.setdefault(adr.id, adr)
    for adr in adrs:
        f, add = adr.fields, adr.issues.append
        if adr.id == "?":
            add(("error", "first line must be '# ADR-NNNN: Title'"))
        elif not adr.path.name.startswith(adr.id[4:] + "-"):
            add(("error", f"file name should start with {adr.id[4:]}-"))
        for name in REQUIRED_FIELDS:
            if not f.get(name):
                add(("error", f"missing field {name}"))
        for name in REQUIRED_SECTIONS:
            if name not in adr.sections:
                add(("error", f"missing section '## {name}'"))
        status = f.get("Status", "")
        if status and status not in STATUSES:
            add(("error", f"status {status!r} not in {sorted(STATUSES)}"))
        for threat in ids(f.get("Threats", "")):
            if threat not in register:
                add(("error", f"unknown threat id {threat}"))
        risk_acceptance = f.get("Type") == "risk-acceptance"
        verification = f.get("Verification")
        if verification:
            problem = check_verification(verification, root)
            if problem == "manual" and not risk_acceptance:
                add(("error", "manual verification only allowed for risk acceptances"))
            elif problem and problem != "manual":
                add(("error", problem))
        if risk_acceptance:
            if not f.get("Risk-Owner"):
                add(("error", "risk acceptance needs Risk-Owner"))
            expires = f.get("Expires")
            if not expires:
                add(("error", "risk acceptance needs Expires"))
            else:
                days = (date.fromisoformat(expires) - today).days
                if days < 0:
                    add(("error", f"risk acceptance expired {expires}"))
                elif days <= EXPIRY_WARNING_DAYS:
                    add(("warn", f"risk acceptance expires in {days} days"))
        review = f.get("Review-By")
        if review and date.fromisoformat(review) < today and status == "Accepted":
            add(("warn", f"review overdue since {review}"))
        for target in ids(f.get("Supersedes", "")):
            old = by_id.get(target)
            if not old:
                add(("error", f"supersedes unknown {target}"))
            elif old.fields.get("Status") != "Superseded" or old.fields.get("Superseded-By") != adr.id:
                add(("error", f"{target} must be Status: Superseded with Superseded-By: {adr.id}"))
        if status == "Superseded":
            successor = by_id.get(f.get("Superseded-By", ""))
            if not successor:
                add(("error", "Superseded ADR needs Superseded-By pointing at an existing ADR"))
            elif adr.id not in ids(successor.fields.get("Supersedes", "")):
                add(("error", f"{successor.id} does not list Supersedes: {adr.id}"))
        elif f.get("Superseded-By"):
            add(("error", f"has Superseded-By but Status is {status or 'missing'}"))
    for adr in adrs:
        seen, current = set(), adr
        while current and current.fields.get("Superseded-By"):
            if current.id in seen:
                adr.issues.append(("error", "supersession cycle"))
                break
            seen.add(current.id)
            current = by_id.get(current.fields["Superseded-By"])
    return {adr.id: adr.issues for adr in adrs}


def coverage(adrs, register=THREAT_REGISTER):
    """Threats with no Accepted ADR, i.e. risks with no recorded decision."""
    decided = {t for a in adrs if a.fields.get("Status") == "Accepted" for t in ids(a.fields.get("Threats", ""))}
    return sorted(register - decided)


def load(directory=ADR_DIR):
    return [parse(p) for p in sorted(Path(directory).glob("*.md"))]


def render(adrs, today):
    lines = ["| ADR | Title | Status | Threats | Issues |", "|---|---|---|---|---|"]
    for adr in adrs:
        issues = "; ".join(f"{lvl.upper()}: {msg}" for lvl, msg in adr.issues) or "ok"
        lines.append(f"| {adr.id} | {adr.title} | {adr.fields.get('Status', '?')} | {adr.fields.get('Threats', '')} | {issues} |")
    lines.append(f"\nThreats with no accepted decision: {', '.join(coverage(adrs)) or 'none'}")
    return "\n".join(lines)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--dir", default=str(ADR_DIR))
    parser.add_argument("--today", default=date.today().isoformat())
    parser.add_argument("--strict", action="store_true", help="warnings also fail")
    args = parser.parse_args(argv)
    today = date.fromisoformat(args.today)
    adrs = load(args.dir)
    results = lint(adrs, today)
    print(f"Linted {len(adrs)} ADRs as of {today}\n")
    print(render(adrs, today))
    levels = {lvl for issues in results.values() for lvl, _ in issues}
    failed = "error" in levels or (args.strict and "warn" in levels)
    print("\nRESULT:", "FAIL" if failed else "PASS")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
