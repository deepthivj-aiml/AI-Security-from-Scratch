"""Issue and consume one-time approvals bound to the exact proposed tool call."""
from dataclasses import dataclass
import hashlib
import hmac
import json
import sqlite3
from uuid import uuid4


@dataclass(frozen=True)
class Call:
    user: str
    tenant: str
    tool: str
    action: str
    resource: str
    body: str


@dataclass(frozen=True)
class Approval:
    call_hash: str
    approver: str
    nonce: str
    expires_at: int
    signature: str


def canonical(call):
    return json.dumps(
        call.__dict__, sort_keys=True, separators=(",", ":")
    ).encode("utf-8")


def call_hash(call):
    return hashlib.sha256(canonical(call)).hexdigest()


def sign(key, call, approver, expires_at, nonce=None):
    nonce = nonce or uuid4().hex
    unsigned = (
        f"{call_hash(call)}|{approver}|{nonce}|{expires_at}"
    ).encode("utf-8")
    signature = hmac.new(key, unsigned, hashlib.sha256).hexdigest()
    return Approval(call_hash(call), approver, nonce, expires_at, signature)


def verify(key, call, approval, now, consumed):
    validate(key, call, approval, now)
    if approval.nonce in consumed:
        raise PermissionError("approval already used")
    consumed.add(approval.nonce)
    return True


def validate(key, call, approval, now):
    unsigned = (
        f"{approval.call_hash}|{approval.approver}|{approval.nonce}|{approval.expires_at}"
    ).encode("utf-8")
    expected = hmac.new(key, unsigned, hashlib.sha256).hexdigest()
    if approval.expires_at <= now:
        raise PermissionError("approval expired")
    if not hmac.compare_digest(approval.call_hash, call_hash(call)):
        raise PermissionError("approval does not match call")
    if not hmac.compare_digest(expected, approval.signature):
        raise PermissionError("invalid approval signature")


class ApprovalStore:
    def __init__(self, path):
        self.database = sqlite3.connect(path, timeout=5)
        self.database.execute(
            "CREATE TABLE IF NOT EXISTS approvals_used "
            "(nonce TEXT PRIMARY KEY, call_hash TEXT NOT NULL, expires_at INTEGER NOT NULL)"
        )
        self.database.commit()

    def consume(self, key, call, approval, now):
        validate(key, call, approval, now)
        inserted = self.database.execute(
            "INSERT OR IGNORE INTO approvals_used(nonce, call_hash, expires_at) VALUES (?, ?, ?)",
            (approval.nonce, approval.call_hash, approval.expires_at),
        )
        self.database.commit()
        if inserted.rowcount != 1:
            raise PermissionError("approval already used")
        return True

    def close(self):
        self.database.close()


if __name__ == "__main__":
    signing_key = b"demo-key-from-a-secret-store"
    proposed = Call("alice", "acme", "refunds", "create", "order-42", '{"amount":50}')
    receipt = sign(signing_key, proposed, "manager-1", expires_at=200)
    used = set()
    print("exact call:", verify(signing_key, proposed, receipt, now=100, consumed=used))
    changed = Call(**{**proposed.__dict__, "body": '{"amount":500}'})
    try:
        verify(signing_key, changed, sign(signing_key, changed, "manager-1", 200), 100, used)
    except PermissionError as error:
        print("changed approval denied:", error)
