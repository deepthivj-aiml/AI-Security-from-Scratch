"""Authenticate synthetic users and enforce conversation-session ownership."""
from dataclasses import dataclass, field
import hashlib
import hmac
import json
import secrets
import time
from collections.abc import Callable, Mapping


class AuthenticationError(Exception):
    """Authentication failed without disclosing which check failed."""


class SessionUnavailable(Exception):
    """The session is unknown, expired, or not owned by this principal."""


@dataclass(frozen=True)
class Principal:
    subject: str


@dataclass
class Session:
    subject: str
    expires_at: float
    messages: list[str] = field(default_factory=list)


def token_digest(token: str) -> str:
    if not isinstance(token, str) or not token:
        raise AuthenticationError("invalid credentials")
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


def authenticate(token: str, token_index: Mapping[str, str]) -> Principal:
    candidate = token_digest(token)
    subjects = [
        subject for digest, subject in token_index.items()
        if hmac.compare_digest(candidate, digest)
    ]
    if len(subjects) != 1 or not isinstance(subjects[0], str) or not subjects[0]:
        raise AuthenticationError("invalid credentials")
    return Principal(subjects[0])


class SessionStore:
    def __init__(self, ttl_seconds: float = 900, clock: Callable[[], float] = time.monotonic):
        if ttl_seconds <= 0:
            raise ValueError("session lifetime must be positive")
        self.ttl_seconds = ttl_seconds
        self.clock = clock
        self._sessions: dict[str, Session] = {}

    def create(self, principal: Principal) -> str:
        session_id = secrets.token_urlsafe(32)
        self._sessions[session_id] = Session(
            principal.subject, self.clock() + self.ttl_seconds
        )
        return session_id

    def _owned_session(self, session_id: str, principal: Principal) -> Session:
        session = self._sessions.get(session_id)
        if session is None or session.expires_at <= self.clock():
            self._sessions.pop(session_id, None)
            raise SessionUnavailable("session unavailable")
        if not hmac.compare_digest(session.subject, principal.subject):
            raise SessionUnavailable("session unavailable")
        return session

    def read_messages(self, session_id: str, principal: Principal) -> tuple[str, ...]:
        return tuple(self._owned_session(session_id, principal).messages)

    def add_message(self, session_id: str, principal: Principal, message: str) -> None:
        if not isinstance(message, str):
            raise ValueError("message must be text")
        self._owned_session(session_id, principal).messages.append(message)

    def revoke(self, session_id: str, principal: Principal) -> None:
        self._owned_session(session_id, principal)
        del self._sessions[session_id]


def demo() -> list[dict]:
    token_index = {
        token_digest("demo-alice-token"): "alice",
        token_digest("demo-bob-token"): "bob",
    }
    alice = authenticate("demo-alice-token", token_index)
    bob = authenticate("demo-bob-token", token_index)
    store = SessionStore()
    session_id = store.create(alice)
    store.add_message(session_id, alice, "Synthetic order query")

    events = [
        {"event": "authentication", "subject": alice.subject, "outcome": "accepted"},
        {
            "event": "session_read",
            "subject": alice.subject,
            "outcome": "allowed",
            "messages": len(store.read_messages(session_id, alice)),
        },
    ]
    try:
        store.read_messages(session_id, bob)
    except SessionUnavailable:
        events.append({"event": "session_read", "subject": bob.subject, "outcome": "denied"})
    try:
        authenticate("unknown-demo-token", token_index)
    except AuthenticationError:
        events.append({"event": "authentication", "subject": "unknown", "outcome": "denied"})
    return events


if __name__ == "__main__":
    print(json.dumps(demo(), indent=2))
