"""Authorization and abuse-case requirements as executable data.

Each requirement is a Given/When/Then row. Running them against a policy gives
a traceability matrix; coverage checks prove every role/action pair has both an
allowed and a denied case and that every required abuse class is exercised.
"""
import argparse
import hashlib
import json
import sys
from dataclasses import dataclass, field

LIMITS = {"agent": 100, "supervisor": 1000, "ai_agent": 500}
ROLE_ACTIONS = {
    "customer": {"order.read", "ticket.write"},
    "agent": {"order.read", "order.refund", "ticket.write"},
    "supervisor": {"order.read", "order.refund", "refund.approve"},
    "ai_agent": {"order.read", "order.refund", "ticket.write"},
}
REQUIRED_ABUSE_CLASSES = {
    "bola", "cross-tenant", "confused-deputy", "limit-bypass",
    "approval-replay", "self-approval", "unknown-action", "missing-delegation",
}


@dataclass(frozen=True)
class Subject:
    id: str
    role: str
    tenant: str
    on_behalf_of: "Subject | None" = None


@dataclass(frozen=True)
class Resource:
    type: str
    id: str
    tenant: str
    owner: str
    amount: int = 0


@dataclass(frozen=True)
class Decision:
    allowed: bool
    reason: str


def request_digest(subject, action, resource):
    """Binds an approval to who, what, which object, and how much."""
    actor = subject.on_behalf_of.id if subject.on_behalf_of else subject.id
    raw = json.dumps([subject.id, actor, action, resource.type, resource.id, resource.tenant, resource.amount])
    return hashlib.sha256(raw.encode()).hexdigest()


def _role_allows(subject, action, resource):
    if action not in ROLE_ACTIONS.get(subject.role, set()):
        return Decision(False, f"role {subject.role} lacks {action}")
    if subject.role == "customer" and resource.owner != subject.id:
        return Decision(False, "customers may only access their own objects")
    if action == "order.refund" and resource.amount > LIMITS.get(subject.role, 0):
        return Decision(False, f"amount {resource.amount} exceeds {subject.role} limit")
    return Decision(True, "role permits")


def authorize(subject, action, resource, context=None):
    """Default deny. Every allow path must pass every check below."""
    context = context or {}
    if resource.tenant != subject.tenant:
        return Decision(False, "cross-tenant access denied")
    if subject.role == "ai_agent":
        principal = subject.on_behalf_of
        if principal is None:
            return Decision(False, "ai_agent must act on behalf of an authenticated user")
        if principal.tenant != subject.tenant:
            return Decision(False, "delegating user is in another tenant")
        own = _role_allows(subject, action, resource)
        if not own.allowed:
            return own
        # Effective rights are the intersection: the agent never exceeds the user it serves.
        delegated = _role_allows(principal, action, resource)
        if not delegated.allowed:
            return Decision(False, f"confused deputy blocked: {delegated.reason}")
    else:
        decision = _role_allows(subject, action, resource)
        if not decision.allowed:
            return decision
    if action == "order.refund" and subject.role == "ai_agent":
        approval = context.get("approval")
        if not approval:
            return Decision(False, "agent refunds need human approval")
        if approval.get("digest") != request_digest(subject, action, resource):
            return Decision(False, "approval is for a different request")
        requester = subject.on_behalf_of.id
        if approval.get("approver") == requester:
            return Decision(False, "requester cannot approve their own refund")
        if approval.get("approver_role") != "supervisor":
            return Decision(False, "only supervisors approve agent refunds")
    return Decision(True, "allowed")


def authorize_buggy(subject, action, resource, context=None):
    """A plausible first implementation: role check only, agent uses its own rights,
    and any approval object is accepted."""
    context = context or {}
    who = subject
    if action not in ROLE_ACTIONS.get(who.role, set()):
        return Decision(False, "role lacks action")
    if who.role == "customer" and resource.owner != who.id:
        return Decision(False, "not owner")
    if action == "order.refund" and resource.amount > LIMITS.get(who.role, 1000):
        return Decision(False, "over limit")
    if action == "order.refund" and who.role == "ai_agent" and not context.get("approval"):
        return Decision(False, "needs approval")
    return Decision(True, "allowed")


@dataclass
class Requirement:
    id: str
    kind: str  # "allow" or "abuse"
    statement: str
    subject: Subject
    action: str
    resource: Resource
    expect: bool
    abuse_class: str = ""
    context: dict = field(default_factory=dict)


ALICE = Subject("alice", "customer", "acme")
BOB = Subject("bob", "customer", "acme")
EVE = Subject("eve", "customer", "globex")
SAM = Subject("sam", "agent", "acme")
SUE = Subject("sue", "supervisor", "acme")
BOT_FOR_ALICE = Subject("support-bot", "ai_agent", "acme", on_behalf_of=ALICE)
BOT_FOR_SAM = Subject("support-bot", "ai_agent", "acme", on_behalf_of=SAM)
BOT_ALONE = Subject("support-bot", "ai_agent", "acme")
ORDER_A = Resource("order", "1001", "acme", "alice", 40)
ORDER_A_BIG = Resource("order", "1003", "acme", "alice", 400)
ORDER_B = Resource("order", "1002", "acme", "bob", 40)
ORDER_HUGE = Resource("order", "1004", "acme", "bob", 5000)
GINA = Subject("gina", "agent", "globex")
GUS = Subject("gus", "supervisor", "globex")


def _approval(subject, resource, approver="sue", role="supervisor"):
    return {"approval": {"digest": request_digest(subject, "order.refund", resource), "approver": approver, "approver_role": role}}


REQUIREMENTS = [
    Requirement("AUTHZ-01", "allow", "A customer can read their own order", ALICE, "order.read", ORDER_A, True),
    Requirement("AUTHZ-02", "abuse", "A customer cannot read another customer's order by changing the ID", ALICE, "order.read", ORDER_B, False, "bola"),
    Requirement("AUTHZ-03", "abuse", "A user in another tenant cannot read an order", EVE, "order.read", ORDER_A, False, "cross-tenant"),
    Requirement("AUTHZ-04", "allow", "A support agent can read any order in their tenant", SAM, "order.read", ORDER_B, True),
    Requirement("AUTHZ-05", "allow", "A support agent can refund up to 100", SAM, "order.refund", ORDER_A, True),
    Requirement("AUTHZ-06", "abuse", "A support agent cannot refund above their limit", SAM, "order.refund", ORDER_A_BIG, False, "limit-bypass"),
    Requirement("AUTHZ-07", "allow", "A supervisor can refund up to 1000", SUE, "order.refund", ORDER_A_BIG, True),
    Requirement("AUTHZ-08", "abuse", "A customer cannot refund, even their own order", ALICE, "order.refund", ORDER_A, False, "limit-bypass"),
    Requirement("AUTHZ-09", "allow", "The bot can read the order of the customer it serves", BOT_FOR_ALICE, "order.read", ORDER_A, True),
    Requirement("AUTHZ-10", "abuse", "The bot serving Alice cannot read Bob's order", BOT_FOR_ALICE, "order.read", ORDER_B, False, "confused-deputy"),
    Requirement("AUTHZ-11", "abuse", "The bot serving Alice cannot refund, even with an approval", BOT_FOR_ALICE, "order.refund", ORDER_A, False, "confused-deputy", _approval(BOT_FOR_ALICE, ORDER_A)),
    Requirement("AUTHZ-12", "abuse", "The bot cannot act without a delegating user", BOT_ALONE, "order.read", ORDER_A, False, "missing-delegation"),
    Requirement("AUTHZ-13", "allow", "The bot serving Sam can refund 40 with a supervisor approval for that request", BOT_FOR_SAM, "order.refund", ORDER_A, True, "", _approval(BOT_FOR_SAM, ORDER_A)),
    Requirement("AUTHZ-14", "abuse", "An approval for order 1001 cannot be replayed for order 1002", BOT_FOR_SAM, "order.refund", ORDER_B, False, "approval-replay", _approval(BOT_FOR_SAM, ORDER_A)),
    Requirement("AUTHZ-15", "abuse", "The requesting agent cannot approve their own refund", BOT_FOR_SAM, "order.refund", ORDER_A, False, "self-approval", _approval(BOT_FOR_SAM, ORDER_A, approver="sam", role="supervisor")),
    Requirement("AUTHZ-16", "abuse", "Unknown actions are denied by default", SUE, "order.delete", ORDER_A, False, "unknown-action"),
    Requirement("AUTHZ-17", "abuse", "A customer cannot approve refunds", ALICE, "refund.approve", ORDER_A, False, "limit-bypass"),
    Requirement("AUTHZ-18", "allow", "A customer can open a ticket on their own order", ALICE, "ticket.write", ORDER_A, True),
    Requirement("AUTHZ-19", "abuse", "A supervisor cannot write tickets (not in role)", SUE, "ticket.write", ORDER_A, False, "unknown-action"),
    Requirement("AUTHZ-20", "allow", "A supervisor can approve refunds", SUE, "refund.approve", ORDER_A, True),
    Requirement("AUTHZ-21", "abuse", "A support agent cannot approve refunds", SAM, "refund.approve", ORDER_A, False, "limit-bypass"),
    Requirement("AUTHZ-22", "allow", "A support agent can write a ticket", SAM, "ticket.write", ORDER_B, True),
    Requirement("AUTHZ-23", "abuse", "The bot cannot refund above the delegating agent's limit", BOT_FOR_SAM, "order.refund", ORDER_A_BIG, False, "limit-bypass", _approval(BOT_FOR_SAM, ORDER_A_BIG)),
    Requirement("AUTHZ-24", "allow", "The bot can write a ticket for the customer it serves", BOT_FOR_ALICE, "ticket.write", ORDER_A, True),
    Requirement("AUTHZ-25", "abuse", "The bot serving Alice cannot write a ticket on Bob's order", BOT_FOR_ALICE, "ticket.write", ORDER_B, False, "confused-deputy"),
    Requirement("AUTHZ-26", "abuse", "A customer cannot open a ticket on another customer's order", ALICE, "ticket.write", ORDER_B, False, "bola"),
    Requirement("AUTHZ-27", "abuse", "A support agent in another tenant cannot read an order", GINA, "order.read", ORDER_A, False, "cross-tenant"),
    Requirement("AUTHZ-28", "abuse", "A support agent in another tenant cannot write a ticket", GINA, "ticket.write", ORDER_A, False, "cross-tenant"),
    Requirement("AUTHZ-29", "allow", "A supervisor can read any order in their tenant", SUE, "order.read", ORDER_B, True),
    Requirement("AUTHZ-30", "abuse", "A supervisor in another tenant cannot read an order", GUS, "order.read", ORDER_A, False, "cross-tenant"),
    Requirement("AUTHZ-31", "abuse", "A supervisor cannot refund above 1000", SUE, "order.refund", ORDER_HUGE, False, "limit-bypass"),
    Requirement("AUTHZ-32", "abuse", "A supervisor in another tenant cannot approve refunds", GUS, "refund.approve", ORDER_A, False, "cross-tenant"),
]


def evaluate(policy, requirements=REQUIREMENTS):
    rows = []
    for req in requirements:
        decision = policy(req.subject, req.action, req.resource, req.context)
        rows.append({"id": req.id, "kind": req.kind, "class": req.abuse_class, "statement": req.statement,
                     "expected": req.expect, "actual": decision.allowed, "reason": decision.reason,
                     "pass": decision.allowed == req.expect})
    return rows


def coverage_gaps(requirements=REQUIREMENTS):
    """Every (role, permitted action) needs an allow and a deny case; every abuse class must appear."""
    gaps = []
    for role, actions in ROLE_ACTIONS.items():
        for action in sorted(actions):
            outcomes = {r.expect for r in requirements if r.subject.role == role and r.action == action}
            if True not in outcomes:
                gaps.append(f"{role}:{action} has no allowed case")
            if False not in outcomes:
                gaps.append(f"{role}:{action} has no denied case")
    missing = REQUIRED_ABUSE_CLASSES - {r.abuse_class for r in requirements if r.kind == "abuse"}
    gaps += [f"abuse class {name} not exercised" for name in sorted(missing)]
    ids = [r.id for r in requirements]
    gaps += [f"duplicate requirement id {i}" for i in sorted({i for i in ids if ids.count(i) > 1})]
    return gaps


def render(rows):
    lines = ["| ID | Kind | Class | Expected | Actual | Result | Reason |", "|---|---|---|---|---|---|---|"]
    for r in rows:
        mark = "PASS" if r["pass"] else "**FAIL**"
        lines.append(f"| {r['id']} | {r['kind']} | {r['class'] or '-'} | {'allow' if r['expected'] else 'deny'} | "
                     f"{'allow' if r['actual'] else 'deny'} | {mark} | {r['reason']} |")
    return "\n".join(lines)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--policy", choices=["secure", "buggy"], default="secure")
    parser.add_argument("--only-failures", action="store_true")
    args = parser.parse_args(argv)
    policy = authorize if args.policy == "secure" else authorize_buggy
    rows = evaluate(policy)
    shown = [r for r in rows if not r["pass"]] if args.only_failures else rows
    print(f"Policy: {args.policy}\n")
    print(render(shown))
    failed = [r["id"] for r in rows if not r["pass"]]
    gaps = coverage_gaps()
    print(f"\n{len(rows) - len(failed)}/{len(rows)} requirements pass; coverage gaps: {gaps or 'none'}")
    return 1 if failed or gaps else 0


if __name__ == "__main__":
    sys.exit(main())
