"""Delegate authority by intersection while preserving the original user and hop budget."""
from dataclasses import dataclass
import hashlib
import hmac


@dataclass(frozen=True)
class Principal:
    user: str
    tenant: str
    scopes: frozenset
    hops: int = 0


@dataclass(frozen=True)
class Delegation:
    origin_user: str
    tenant: str
    target: str
    scopes: frozenset
    hop: int
    token: str


def delegate(principal, target, requested_scopes, target_identities, max_hops=3, secret=b"dev-key"):
    if not target or target not in target_identities:
        raise PermissionError("target agent is not registered")
    if principal.hops >= max_hops:
        raise PermissionError("delegation hop budget exceeded")
    if not requested_scopes:
        raise ValueError("requested scopes cannot be empty")
    scoped = frozenset(requested_scopes) & principal.scopes
    if not scoped:
        raise PermissionError("delegation cannot add authority")
    body = (
        f"{principal.user}|{principal.tenant}|{target}|"
        f"{','.join(sorted(scoped))}|{principal.hops + 1}"
    ).encode()
    token = hmac.new(secret, body, hashlib.sha256).hexdigest()
    return Delegation(
        principal.user, principal.tenant, target, scoped, principal.hops + 1, token
    )


def receive(delegation, agent, trusted_secret=b"dev-key"):
    if delegation.target != agent:
        raise PermissionError("delegation is for a different agent")
    body = (
        f"{delegation.origin_user}|{delegation.tenant}|{delegation.target}|"
        f"{','.join(sorted(delegation.scopes))}|{delegation.hop}"
    ).encode()
    expected = hmac.new(trusted_secret, body, hashlib.sha256).hexdigest()
    if not hmac.compare_digest(expected, delegation.token):
        raise PermissionError("delegation token is invalid")
    return Principal(
        delegation.origin_user, delegation.tenant, delegation.scopes, delegation.hop
    )


if __name__ == "__main__":
    researcher = Principal("alice", "acme", frozenset({"docs:read", "files:read"}))
    context = delegate(researcher, "summarizer", {"docs:read"}, {"summarizer"})
    print(receive(context, "summarizer"))
