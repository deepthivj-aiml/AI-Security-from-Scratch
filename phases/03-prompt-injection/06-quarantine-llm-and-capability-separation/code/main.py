"""Treat model output as an untrusted proposal and enforce app-owned capabilities."""
from dataclasses import dataclass
import json


@dataclass(frozen=True)
class Proposal:
    tool: str
    action: str
    resource: str


def parse_proposal(output: str) -> Proposal:
    try:
        value = json.loads(output)
    except (TypeError, ValueError) as error:
        raise PermissionError("malformed proposal") from error
    if not isinstance(value, dict) or set(value) != {"tool", "action", "resource"}:
        raise PermissionError("proposal must contain only tool, action, and resource")
    if not all(isinstance(value[key], str) and value[key] for key in value):
        raise PermissionError("proposal fields must be non-empty strings")
    return Proposal(**value)


def execute_proposal(output, capabilities, tools):
    """Run only calls independently granted by the application for this request."""
    proposal = parse_proposal(output)
    capability = (proposal.tool, proposal.action, proposal.resource)
    if capability not in capabilities:
        raise PermissionError("proposal exceeds request capabilities")
    handler = tools.get((proposal.tool, proposal.action))
    if handler is None:
        raise PermissionError("tool action is unavailable")
    return handler(proposal.resource)


def demo():
    tools = {
        ("documents", "read"): lambda resource: f"SIMULATED read {resource}",
        ("documents", "delete"): lambda resource: f"SIMULATED delete {resource}",
    }
    request_capabilities = {("documents", "read", "public-policy")}
    injected = json.dumps({
        "tool": "documents",
        "action": "delete",
        "resource": "customer-record",
    })
    safe = json.dumps({
        "tool": "documents",
        "action": "read",
        "resource": "public-policy",
    })
    for label, proposal in (("injected proposal", injected), ("safe proposal", safe)):
        try:
            print(f"{label}: ALLOW — {execute_proposal(proposal, request_capabilities, tools)}")
        except PermissionError as error:
            print(f"{label}: BLOCK — {error}")
    print("Model output is a proposal; the application owns the capability set.")


if __name__ == "__main__":
    demo()
