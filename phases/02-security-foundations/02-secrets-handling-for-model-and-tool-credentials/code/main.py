"""Demonstrate workload-scoped credential access without logging values."""
from collections.abc import Mapping
import json
import os

ACCESS_POLICY = {
    "model-gateway": frozenset({"MODEL_API_KEY"}),
    "ticketing-tool": frozenset({"TICKETING_API_KEY"}),
}
AUDIT_OUTCOMES = frozenset({"available", "access_denied", "unavailable"})


class CredentialAccessDenied(Exception):
    """The workload is not authorized to request this credential."""


class CredentialUnavailable(Exception):
    """The authorized credential is missing or blank."""


def load_credential(workload: str, name: str, source: Mapping[str, str]) -> str:
    allowed = ACCESS_POLICY.get(workload)
    if allowed is None or name not in allowed:
        raise CredentialAccessDenied("credential access denied")

    value = source.get(name)
    if value is None or not value.strip():
        raise CredentialUnavailable("required credential unavailable")
    return value


def audit_event(workload: str, name: str, outcome: str) -> dict:
    if outcome not in AUDIT_OUTCOMES:
        raise ValueError("invalid audit outcome")
    return {
        "event": "credential_lookup",
        "workload": workload,
        "credential": name,
        "outcome": outcome,
    }


def demo(source: Mapping[str, str]) -> list[dict]:
    requests = (
        ("model-gateway", "MODEL_API_KEY"),
        ("ticketing-tool", "MODEL_API_KEY"),
        ("ticketing-tool", "TICKETING_API_KEY"),
    )
    events = []
    for workload, name in requests:
        try:
            load_credential(workload, name, source)
        except CredentialAccessDenied:
            outcome = "access_denied"
        except CredentialUnavailable:
            outcome = "unavailable"
        else:
            outcome = "available"
        events.append(audit_event(workload, name, outcome))
    return events


if __name__ == "__main__":
    print(json.dumps(demo(os.environ), indent=2))
