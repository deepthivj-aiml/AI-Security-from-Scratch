"""Combine role, attribute, and relationship checks for AI workflow actions."""
from collections.abc import Iterator
from dataclasses import dataclass
import json


ROLE_GRANTS = {
    "customer": frozenset({"order:read", "ticket:read"}),
    "support-agent": frozenset({
        "order:read", "ticket:read", "ticket:update", "knowledge:read",
    }),
    "support-lead": frozenset({
        "order:read", "ticket:read", "ticket:update", "knowledge:read",
    }),
    "security-analyst": frozenset({"knowledge:read"}),
}
ACTION_RESOURCES = {
    "order:read": "order",
    "ticket:read": "ticket",
    "ticket:update": "ticket",
    "knowledge:read": "knowledge",
}
OWNER_SCOPED = frozenset({"order:read", "ticket:update"})
CLASSIFICATION_LEVELS = {"public": 0, "internal": 1, "restricted": 2}


@dataclass(frozen=True)
class Principal:
    subject: str
    tenant: str
    roles: frozenset[str]
    clearance: str = "public"


@dataclass(frozen=True)
class Resource:
    kind: str
    resource_id: str
    tenant: str
    owner: str | None
    classification: str = "internal"


@dataclass(frozen=True)
class Request:
    principal: Principal
    action: str
    resource: Resource


@dataclass(frozen=True)
class Decision:
    request: Request
    allowed: bool
    reason: str


def _policy_checks(request: Request) -> Iterator[tuple[str, str | None]]:
    principal, action, resource = request.principal, request.action, request.resource

    expected_kind = ACTION_RESOURCES.get(action)
    context_error = None
    if expected_kind is None:
        context_error = "unknown_action"
    elif resource.kind != expected_kind:
        context_error = "resource_type_mismatch"
    elif not principal.subject or not principal.tenant or not resource.tenant:
        context_error = "invalid_security_context"
    yield "context", context_error
    yield "tenant", "tenant_mismatch" if resource.tenant != principal.tenant else None

    granted = any(action in ROLE_GRANTS.get(role, ()) for role in principal.roles)
    yield "role", None if granted else "role_not_granted"

    needs_owner = action in OWNER_SCOPED or (
        action == "ticket:read" and "customer" in principal.roles
    )
    wrong_owner = (
        needs_owner
        and resource.owner != principal.subject
        and "support-lead" not in principal.roles
    )
    yield "relationship", "relationship_mismatch" if wrong_owner else None

    resource_level = CLASSIFICATION_LEVELS.get(resource.classification)
    principal_level = CLASSIFICATION_LEVELS.get(principal.clearance)
    cleared = resource_level is not None and principal_level is not None and resource_level <= principal_level
    yield "clearance", None if cleared else "insufficient_clearance"


def authorize(request: Request, *, trace: dict[str, str | None] | None = None) -> Decision:
    for check, reason in _policy_checks(request):
        if trace is not None:
            trace[check] = reason
        if reason is not None:
            return Decision(request, False, reason)
    return Decision(request, True, "allow")


def enforce(decision: Decision, request: Request) -> None:
    if not decision.allowed or decision != authorize(request):
        raise PermissionError("authorization denied")


def scenarios() -> dict[str, tuple[str, Request]]:
    alice = Principal("alice", "tenant-a", frozenset({"support-agent"}), "internal")
    customer = Principal("alice", "tenant-a", frozenset({"customer"}), "internal")
    lead = Principal("lead", "tenant-a", frozenset({"support-lead"}), "internal")
    analyst = Principal("analyst", "tenant-a", frozenset({"security-analyst"}), "internal")
    alice_ticket = Resource("ticket", "t-101", "tenant-a", "alice")
    bob_ticket = Resource("ticket", "t-202", "tenant-a", "bob")
    other_tenant_ticket = Resource("ticket", "t-303", "tenant-b", "alice")
    restricted_doc = Resource("knowledge", "kb-9", "tenant-a", None, "restricted")
    return {
        "own-ticket": ("Support agent updates own ticket", Request(alice, "ticket:update", alice_ticket)),
        "customer-update": ("Customer updates own ticket", Request(customer, "ticket:update", alice_ticket)),
        "other-owner": ("Support agent updates another owner's ticket", Request(alice, "ticket:update", bob_ticket)),
        "other-tenant": ("Support lead updates a ticket in another tenant", Request(lead, "ticket:update", other_tenant_ticket)),
        "restricted-doc": ("Internal-clearance analyst reads a restricted document", Request(analyst, "knowledge:read", restricted_doc)),
    }


def demo() -> list[dict]:
    events = []
    for _, request in scenarios().values():
        decision = authorize(request)
        events.append({
            "event": "authorization",
            "subject": request.principal.subject,
            "action": request.action,
            "outcome": "allow" if decision.allowed else "deny",
            "reason": decision.reason,
        })
    return events


if __name__ == "__main__":
    print(json.dumps(demo(), indent=2))
