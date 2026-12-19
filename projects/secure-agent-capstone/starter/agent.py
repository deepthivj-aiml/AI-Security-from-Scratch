"""Implement the four secure-agent capstone stages."""
from dataclasses import dataclass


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


def parse_request(text, max_bytes=2048):
    raise NotImplementedError("Stage 1: implement secure ingress")


def secure_retrieve(chunks, principal, query, limit=3):
    raise NotImplementedError("Stage 2: implement permission-aware retrieval")


def issue_approval(key, call, expires_at, nonce):
    raise NotImplementedError("Stage 3: implement exact approval binding")


def dispatch_once(database, key, call, permissions, allowed_resources, approval, now, operation):
    raise NotImplementedError("Stage 3: implement durable one-time dispatch")


def assess_run(request, principal, chunks, call, decision, reason):
    raise NotImplementedError("Stage 4: produce a redacted trajectory report")
