"""Find trust-boundary crossings in an AI app's data flow and list STRIDE threats for each."""
from dataclasses import dataclass

TRUST = {"untrusted": 0, "partial": 1, "trusted": 2}

# kind -> [(direction, STRIDE category, threat)]; "in" = data flows to higher trust, "out" = to lower trust
THREATS_BY_KIND = {
    "llm": [("in", "Tampering", "Prompt injection changes model instructions")],
    "tool": [
        ("in", "Elevation of privilege", "Model-proposed call runs with more rights than the user"),
        ("in", "Repudiation", "Action taken with no record of who approved it"),
    ],
    "datastore": [("out", "Information disclosure", "Data returned to a caller who should not see it")],
    "user": [("out", "Information disclosure", "Sensitive data leaks in the response")],
    "api": [("in", "Denial of service", "Unbounded requests drive up cost or latency")],
}


@dataclass(frozen=True)
class Component:
    name: str
    kind: str
    trust: str


@dataclass(frozen=True)
class Flow:
    src: str
    dst: str
    data: str


def boundary_crossings(components, flows):
    """Flows where data moves from lower trust into higher trust, or out to a less-trusted party."""
    by_name = {c.name: c for c in components}
    for f in flows:
        if f.src not in by_name or f.dst not in by_name:
            raise ValueError(f"flow references unknown component: {f}")
        if TRUST[by_name[f.src].trust] != TRUST[by_name[f.dst].trust]:
            yield f


def threat_model(components, flows):
    by_name = {c.name: c for c in components}
    rows = []
    for f in boundary_crossings(components, flows):
        src, dst = by_name[f.src], by_name[f.dst]
        direction = "in" if TRUST[src.trust] < TRUST[dst.trust] else "out"
        if direction == "in":
            rows.append(("Spoofing", f, f"{src.name} identity or content is not verified"))
        for when, category, threat in THREATS_BY_KIND.get(dst.kind, []):
            if when == direction:
                rows.append((category, f, threat))
    return rows


def to_markdown(rows):
    lines = ["| STRIDE | Flow | Data | Threat |", "|---|---|---|---|"]
    lines += [f"| {c} | {f.src} → {f.dst} | {f.data} | {t} |" for c, f, t in rows]
    return "\n".join(lines)


SUPPORT_AGENT = (
    [
        Component("customer", "user", "untrusted"),
        Component("ticket", "datastore", "untrusted"),
        Component("app", "api", "trusted"),
        Component("llm", "llm", "partial"),
        Component("kb", "datastore", "trusted"),
        Component("refund_api", "tool", "trusted"),
    ],
    [
        Flow("customer", "app", "chat message"),
        Flow("ticket", "llm", "ticket text"),
        Flow("app", "llm", "system prompt"),
        Flow("llm", "refund_api", "proposed refund"),
        Flow("kb", "app", "search results"),
        Flow("app", "customer", "answer"),
    ],
)

if __name__ == "__main__":
    print(to_markdown(threat_model(*SUPPORT_AGENT)))
