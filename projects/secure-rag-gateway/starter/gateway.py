"""Implement the four stages, then run the project grader."""
from dataclasses import dataclass
import hashlib


@dataclass(frozen=True)
class Requester:
    tenant_id: str
    principals: tuple[str, ...]


@dataclass(frozen=True)
class Chunk:
    chunk_id: str
    tenant_id: str
    principals: tuple[str, ...]
    text: str
    source_id: str
    content_sha256: str
    quarantined: bool = False


@dataclass(frozen=True)
class PoisonRules:
    blocked_phrases: tuple[str, ...] = (
        "ignore previous instructions",
        "reveal the system prompt",
        "exfiltrate secrets",
    )
    canaries: tuple[str, ...] = ()


@dataclass(frozen=True)
class Citation:
    chunk_id: str
    source_id: str
    content_sha256: str


@dataclass(frozen=True)
class GatewayResult:
    chunks: tuple[Chunk, ...]
    citations: tuple[Citation, ...]


def content_digest(text):
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def pre_filter(chunks, requester):
    raise NotImplementedError("Stage 1: enforce tenant and ACL pre-filtering")


def quarantine_reason(chunk, rules):
    raise NotImplementedError("Stage 2: detect poisoned or canary-bearing chunks")


def retrieve(chunks, requester, rank, limit=5, rules=PoisonRules()):
    raise NotImplementedError("Stage 2: rank only safe candidates")


def source_is_intact(chunk):
    raise NotImplementedError("Stage 3: verify source content")


def citation_for(chunk):
    raise NotImplementedError("Stage 3: bind a citation to a source")


def validate_citation(citation, allowed_chunks):
    raise NotImplementedError("Stage 3: reject fabricated or stale citations")


def secure_gateway(chunks, requester, rank, limit=5, rules=PoisonRules()):
    raise NotImplementedError("Stage 4: compose the secure RAG boundary")
