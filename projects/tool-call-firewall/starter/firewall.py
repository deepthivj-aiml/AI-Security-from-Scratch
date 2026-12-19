"""Implement the four project stages, then run the project grader."""
from dataclasses import dataclass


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
    raise NotImplementedError("Stage 1: implement call validation")


def authorize(call, permissions, tools, approval, consumed, key, now):
    raise NotImplementedError("Stage 2: implement policy and approval checks")


def issue_approval(key, call, expires_at, nonce):
    raise NotImplementedError("Stage 3: bind an approval receipt")


def audit(call, allowed, reason):
    raise NotImplementedError("Stage 4: record bounded evidence")
