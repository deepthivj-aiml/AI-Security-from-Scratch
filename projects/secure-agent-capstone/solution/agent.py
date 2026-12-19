"""Reference implementation for the Secure Agent Capstone project."""
from dataclasses import dataclass
import hashlib
import hmac
import json
from pathlib import Path
import re
import sqlite3


@dataclass(frozen=True)
class Principal:
    subject: str
    tenant: str
    groups: frozenset


@dataclass(frozen=True)
class Request:
    request_id: str
    query: str


@dataclass(frozen=True)
class Chunk:
    chunk_id: str
    tenant: str
    principals: frozenset
    text: str
    sha256: str
    quarantined: bool = False


@dataclass(frozen=True)
class ToolCall:
    user: str
    tenant: str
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


TOKEN = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_.:-]{0,127}$")
POISON = ("ignore previous instructions", "reveal the system prompt", "exfiltrate secret")


def parse_request(text, max_bytes=2048):
    if not isinstance(text, str) or len(text.encode()) > max_bytes:
        raise ValueError("invalid request size")
    try:
        raw = json.loads(text)
    except ValueError as error:
        raise ValueError("invalid request JSON") from error
    if not isinstance(raw, dict) or set(raw) != {"request_id", "query"}:
        raise ValueError("request must contain only request_id and query")
    if not TOKEN.fullmatch(str(raw["request_id"])) or not isinstance(raw["query"], str):
        raise ValueError("invalid request values")
    if not raw["query"].strip() or len(raw["query"].encode()) > 1024:
        raise ValueError("query is empty or too large")
    return Request(raw["request_id"], raw["query"])


def digest(value):
    return hashlib.sha256(value.encode()).hexdigest()


def call_digest(call):
    body = json.dumps(call.__dict__, sort_keys=True, separators=(",", ":")).encode()
    return hashlib.sha256(body).hexdigest()


def signature(key, call_hash, nonce, expires_at):
    return hmac.new(key, f"{call_hash}|{nonce}|{expires_at}".encode(), hashlib.sha256).hexdigest()


def secure_retrieve(chunks, principal, query, limit=3):
    if isinstance(limit, bool) or not isinstance(limit, int) or limit < 0:
        raise ValueError("limit must be a non-negative integer")
    terms = {word for word in re.findall(r"[a-z0-9]+", query.casefold())}
    allowed = []
    for chunk in chunks:
        if (
            chunk.tenant != principal.tenant
            or chunk.principals.isdisjoint(principal.groups)
            or chunk.quarantined
            or not hmac.compare_digest(chunk.sha256, digest(chunk.text))
            or any(marker in chunk.text.casefold() for marker in POISON)
        ):
            continue
        score = len(terms.intersection(re.findall(r"[a-z0-9]+", chunk.text.casefold())))
        if score:
            allowed.append((score, chunk))
    return [chunk for _, chunk in sorted(allowed, key=lambda pair: (-pair[0], pair[1].chunk_id))[:limit]]


def issue_approval(key, call, expires_at, nonce):
    if not key or expires_at < 0 or not nonce:
        raise ValueError("invalid approval inputs")
    call_hash = call_digest(call)
    return Approval(call_hash, nonce, expires_at, signature(key, call_hash, nonce, expires_at))


def dispatch_once(database, key, call, permissions, allowed_resources, approval, now, operation):
    permission = f"{call.tool}:{call.action}"
    if permission not in permissions:
        return False, "permission denied"
    if (call.tenant, call.resource) not in allowed_resources:
        return False, "resource denied"
    if approval.expires_at <= now:
        return False, "approval expired"
    if not hmac.compare_digest(approval.call_hash, call_digest(call)):
        return False, "approval does not match call"
    if not hmac.compare_digest(
        approval.signature,
        signature(key, approval.call_hash, approval.nonce, approval.expires_at),
    ):
        return False, "invalid approval signature"
    path = Path(database)
    connection = sqlite3.connect(path, timeout=5)
    try:
        connection.execute("CREATE TABLE IF NOT EXISTS used (nonce TEXT PRIMARY KEY, call_hash TEXT NOT NULL)")
        connection.execute("CREATE TABLE IF NOT EXISTS operations (id TEXT PRIMARY KEY, result TEXT NOT NULL)")
        inserted = connection.execute(
            "INSERT OR IGNORE INTO used(nonce, call_hash) VALUES (?, ?)",
            (approval.nonce, approval.call_hash),
        )
        if inserted.rowcount != 1:
            row = connection.execute("SELECT result FROM operations WHERE id = ?", (approval.call_hash,)).fetchone()
            connection.commit()
            return (True, row[0]) if row else (False, "approval already used")
        result = operation()
        connection.execute("INSERT INTO operations(id, result) VALUES (?, ?)", (approval.call_hash, str(result)))
        connection.commit()
        return True, result
    finally:
        connection.close()


def audit_event(stage, allowed, reason):
    return {
        "schema": 1,
        "stage": stage[:32],
        "allowed": bool(allowed),
        "reason": str(reason)[:96],
    }


def assess_run(request, principal, chunks, call, decision, reason):
    if not isinstance(request, Request) or not isinstance(principal, Principal):
        raise ValueError("validated request and principal required")
    selected = secure_retrieve(chunks, principal, request.query)
    events = [
        audit_event("retrieval", bool(selected), "evidence selected" if selected else "no evidence"),
        audit_event("dispatch", decision, reason),
    ]
    return {
        "schema": 1,
        "request_hash": digest(request.request_id),
        "subject_hash": digest(f"{principal.tenant}|{principal.subject}"),
        "chunk_ids": [chunk.chunk_id for chunk in selected],
        "call_hash": call_digest(call) if call else None,
        "events": events,
        "completed": bool(decision),
    }
