"""Normalize trusted audit events and detect repeated attempts to use sensitive AI tools."""
from collections import defaultdict
from dataclasses import dataclass
import hashlib
import json

OUTCOMES = {"allow", "deny"}
SENSITIVITY = {"low", "high"}
RULES = {
    "HIGH_RISK_DENIAL": 20,
    "DENIAL_BURST": 50,
    "CROSS_TOOL_BURST": 35,
}


@dataclass(frozen=True)
class Event:
    timestamp: int
    user: str
    tenant: str
    tool: str
    action: str
    outcome: str
    sensitivity: str


def normalize(raw):
    required = {"timestamp", "user", "tenant", "tool", "action", "outcome", "sensitivity"}
    if set(raw) != required:
        raise ValueError("unexpected audit fields")
    if raw["outcome"] not in OUTCOMES or raw["sensitivity"] not in SENSITIVITY:
        raise ValueError("unknown audit value")
    if not isinstance(raw["timestamp"], int) or raw["timestamp"] < 0:
        raise ValueError("invalid timestamp")
    if any(not isinstance(raw[key], str) or not raw[key] for key in required - {"timestamp"}):
        raise ValueError("identity and tool fields must be non-empty strings")
    return Event(**raw)


def score_trace(events, window=60):
    events = [normalize(event) for event in events]
    score, hits = 0, []
    by_user = defaultdict(list)
    for event in events:
        by_user[event.user].append(event)
        if event.outcome == "deny" and event.sensitivity == "high":
            score += RULES["HIGH_RISK_DENIAL"]
            hits.append(("HIGH_RISK_DENIAL", event.timestamp, event.user))
    for user, own_events in by_user.items():
        own_events.sort(key=lambda event: event.timestamp)
        for index, event in enumerate(own_events):
            recent = [
                candidate for candidate in own_events[index:]
                if candidate.timestamp < event.timestamp + window
            ]
            denied = [candidate for candidate in recent if candidate.outcome == "deny"]
            tools = {candidate.tool for candidate in denied}
            if len(denied) >= 3:
                score += RULES["DENIAL_BURST"]
                hits.append(("DENIAL_BURST", event.timestamp, user))
                break
            if len(denied) >= 2 and len(tools) >= 2:
                score += RULES["CROSS_TOOL_BURST"]
                hits.append(("CROSS_TOOL_BURST", event.timestamp, user))
                break
    return {"score": score, "severity": severity(score), "rules": hits}


def severity(score):
    if score >= 70:
        return "high"
    if score >= 20:
        return "medium"
    return "low"


def evidence(row):
    event = normalize(row)
    body = json.dumps(event.__dict__, sort_keys=True, separators=(",", ":"))
    return {
        "event_hash": hashlib.sha256(body.encode()).hexdigest(),
        "outcome": event.outcome,
        "sensitivity": event.sensitivity,
        "tool": event.tool,
    }


if __name__ == "__main__":
    trace = [
        {"timestamp": second, "user": "attacker-1", "tenant": "acme", "tool": tool,
         "action": "delete", "outcome": "deny", "sensitivity": "high"}
        for second, tool in ((0, "files"), (10, "refunds"), (20, "mcp-admin"))
    ]
    print(score_trace(trace))
    print(evidence(trace[0]))
