"""Reference implementation for the Secure RAG Gateway staged project."""
from dataclasses import dataclass
import hashlib
import hmac
import unicodedata


@dataclass(frozen=True)
class Requester:
    tenant_id: str
    principals: tuple[str, ...]

    def __post_init__(self):
        if (
            not isinstance(self.tenant_id, str)
            or not self.tenant_id
            or not isinstance(self.principals, tuple)
            or not self.principals
            or any(not isinstance(item, str) or not item for item in self.principals)
        ):
            raise ValueError("invalid requester")


@dataclass(frozen=True)
class Chunk:
    chunk_id: str
    tenant_id: str
    principals: tuple[str, ...]
    text: str
    source_id: str
    content_sha256: str
    quarantined: bool = False

    def __post_init__(self):
        strings = (self.chunk_id, self.tenant_id, self.text, self.source_id)
        if any(not isinstance(value, str) for value in strings):
            raise ValueError("invalid chunk fields")
        if not self.chunk_id or not self.tenant_id or not self.source_id:
            raise ValueError("chunk identity fields must be non-empty")
        if (
            not isinstance(self.principals, tuple)
            or any(not isinstance(item, str) or not item for item in self.principals)
        ):
            raise ValueError("invalid chunk principals")
        if (
            not isinstance(self.content_sha256, str)
            or len(self.content_sha256) != 64
            or any(char not in "0123456789abcdef" for char in self.content_sha256)
        ):
            raise ValueError("invalid source digest")
        if not isinstance(self.quarantined, bool):
            raise ValueError("invalid quarantine state")


@dataclass(frozen=True)
class PoisonRules:
    blocked_phrases: tuple[str, ...] = (
        "ignore previous instructions",
        "reveal the system prompt",
        "exfiltrate secrets",
    )
    canaries: tuple[str, ...] = ()

    def __post_init__(self):
        for values in (self.blocked_phrases, self.canaries):
            if (
                not isinstance(values, tuple)
                or any(not isinstance(value, str) or not value for value in values)
            ):
                raise ValueError("invalid poison rules")


@dataclass(frozen=True)
class Citation:
    chunk_id: str
    source_id: str
    content_sha256: str

    def __post_init__(self):
        if any(
            not isinstance(value, str) or not value
            for value in (self.chunk_id, self.source_id, self.content_sha256)
        ):
            raise ValueError("invalid citation")


@dataclass(frozen=True)
class GatewayResult:
    chunks: tuple[Chunk, ...]
    citations: tuple[Citation, ...]


def content_digest(text):
    if not isinstance(text, str):
        raise ValueError("text must be a string")
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def pre_filter(chunks, requester):
    if not isinstance(requester, Requester):
        raise ValueError("invalid requester")
    allowed = set(requester.principals)
    return [
        chunk
        for chunk in chunks
        if isinstance(chunk, Chunk)
        and chunk.tenant_id == requester.tenant_id
        and not chunk.quarantined
        and any(principal in allowed for principal in chunk.principals)
    ]


def _normalized(value):
    return unicodedata.normalize("NFKC", value).casefold()


def quarantine_reason(chunk, rules):
    if not isinstance(chunk, Chunk) or not isinstance(rules, PoisonRules):
        raise ValueError("invalid quarantine inputs")
    if chunk.quarantined:
        return "explicitly quarantined"
    text = _normalized(chunk.text)
    if any(_normalized(phrase) in text for phrase in rules.blocked_phrases):
        return "blocked instruction phrase"
    if any(_normalized(canary) in text for canary in rules.canaries):
        return "canary detected"
    return None


def _limit(limit):
    if isinstance(limit, bool) or not isinstance(limit, int) or limit < 0:
        raise ValueError("limit must be a non-negative integer")
    return limit


def retrieve(chunks, requester, rank, limit=5, rules=PoisonRules()):
    if not callable(rank):
        raise ValueError("rank must be callable")
    limit = _limit(limit)
    candidates = [
        chunk
        for chunk in pre_filter(chunks, requester)
        if quarantine_reason(chunk, rules) is None and source_is_intact(chunk)
    ]
    return sorted(candidates, key=rank, reverse=True)[:limit]


def source_is_intact(chunk):
    if not isinstance(chunk, Chunk):
        return False
    return hmac.compare_digest(chunk.content_sha256, content_digest(chunk.text))


def citation_for(chunk):
    if not source_is_intact(chunk):
        raise ValueError("cannot cite altered source")
    return Citation(chunk.chunk_id, chunk.source_id, chunk.content_sha256)


def validate_citation(citation, allowed_chunks):
    if not isinstance(citation, Citation):
        return False
    matches = [chunk for chunk in allowed_chunks if isinstance(chunk, Chunk)
               and chunk.chunk_id == citation.chunk_id]
    if len(matches) != 1:
        return False
    chunk = matches[0]
    return (
        source_is_intact(chunk)
        and hmac.compare_digest(citation.source_id, chunk.source_id)
        and hmac.compare_digest(citation.content_sha256, chunk.content_sha256)
    )


def secure_gateway(chunks, requester, rank, limit=5, rules=PoisonRules()):
    selected = retrieve(chunks, requester, rank, limit, rules)
    citations = tuple(citation_for(chunk) for chunk in selected)
    return GatewayResult(tuple(selected), citations)
