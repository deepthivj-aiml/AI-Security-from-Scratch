"""Reference implementation for the Tool Call Firewall staged project."""
from dataclasses import dataclass
import hashlib
import hmac
import json

FIELDS = {"user", "tool", "action", "resource", "body"}
KNOWN_ACTIONS = {"read", "write", "delete", "refund"}
SENSITIVE_ACTIONS = {"write", "delete", "refund"}


@dataclass(frozen=True)
class Call:
    user: str
    tool: str
    action: str
    resource: str
    body: str


@dataclass(frozen=True)
class Approval:
    call_hash: str
    nonce: str
    expires_at: int
    signature: str


def parse_call(text, max_bytes=2048):
    if not isinstance(text, str) or len(text.encode("utf-8")) > max_bytes:
        raise ValueError("invalid call size or type")
    try:
        raw = json.loads(text)
    except ValueError as error:
        raise ValueError("invalid call JSON") from error
    if not isinstance(raw, dict) or set(raw) != FIELDS:
        raise ValueError("call fields do not match the contract")
    if any(not isinstance(raw[field], str) for field in FIELDS):
        raise ValueError("call fields must be strings")
    if any(not raw[field] for field in FIELDS - {"body"}):
        raise ValueError("identity and operation fields must be non-empty")
    if any(any(ord(char) < 32 for char in raw[field]) for field in FIELDS - {"body"}):
        raise ValueError("control characters are not allowed")
    return Call(**raw)


def canonical(call):
    return json.dumps(call.__dict__, sort_keys=True, separators=(",", ":")).encode()


def identity(call):
    return hashlib.sha256(canonical(call)).hexdigest()


def unsigned(approval):
    return f"{approval.call_hash}|{approval.nonce}|{approval.expires_at}".encode()


def issue_approval(key, call, expires_at, nonce):
    if not isinstance(key, bytes) or not key or expires_at < 0 or not nonce:
        raise ValueError("invalid approval inputs")
    partial = Approval(identity(call), nonce, expires_at, "")
    signature = hmac.new(key, unsigned(partial), hashlib.sha256).hexdigest()
    return Approval(partial.call_hash, nonce, expires_at, signature)


def verify_approval(key, call, approval, consumed, now):
    if approval.expires_at <= now:
        return False, "approval expired"
    if approval.nonce in consumed:
        return False, "approval already used"
    if not hmac.compare_digest(approval.call_hash, identity(call)):
        return False, "approval does not match call"
    expected = hmac.new(key, unsigned(approval), hashlib.sha256).hexdigest()
    if not hmac.compare_digest(expected, approval.signature):
        return False, "invalid approval signature"
    consumed.add(approval.nonce)
    return True, "ok"


def authorize(call, permissions, tools, approval=None, consumed=None, key=b"", now=0):
    if call.tool not in tools:
        return False, "unknown tool"
    if call.action not in KNOWN_ACTIONS:
        return False, "unknown action"
    permission = f"{call.tool}:{call.action}"
    if permission not in permissions:
        return False, "permission denied"
    if call.action in SENSITIVE_ACTIONS:
        if approval is None or consumed is None or not key:
            return False, "approval required"
        return verify_approval(key, call, approval, consumed, now)
    return True, "ok"


def audit(call, allowed, reason):
    reason = str(reason)[:80]
    return {
        "schema": 1,
        "user": call.user[:80],
        "tool": call.tool[:80],
        "action": call.action[:80],
        "call_hash": identity(call),
        "allowed": bool(allowed),
        "reason": reason,
    }
