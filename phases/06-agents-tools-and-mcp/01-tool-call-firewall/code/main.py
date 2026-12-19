"""A deterministic gate between model-proposed tool calls and the tools themselves."""
import json
from dataclasses import dataclass

KNOWN_ACTIONS = {"read", "write", "delete"}
SENSITIVE_ACTIONS = {"write", "delete"}


@dataclass(frozen=True)
class User:
    name: str
    permissions: frozenset  # e.g. frozenset({"files:read"})


@dataclass(frozen=True)
class ToolCall:
    tool: str
    action: str
    resource: str


def parse_model_output(text):
    """Parse a proposed call. Extra fields such as "approved" are ignored, not trusted."""
    try:
        data = json.loads(text)
        return ToolCall(str(data["tool"]), str(data["action"]), str(data["resource"]))
    except (ValueError, KeyError, TypeError):
        raise PermissionError("malformed tool call")


def authorize(user, call, tools, approved=False):
    if call.tool not in tools:
        return False, f"unknown tool {call.tool!r}"
    if call.action not in KNOWN_ACTIONS:
        return False, f"unknown action {call.action!r}"
    perm = f"{call.tool}:{call.action}"
    if perm not in user.permissions:
        return False, f"{user.name} lacks {perm}"
    if call.action in SENSITIVE_ACTIONS and not approved:
        return False, "human approval required"
    return True, "ok"


def execute(user, model_output, tools, approved=False, audit=None):
    """`approved` must come from your app's approval UI, never from the model."""
    try:
        call = parse_model_output(model_output)
        ok, reason = authorize(user, call, tools, approved)
    except PermissionError as e:
        call, ok, reason = None, False, str(e)
    if audit is not None:
        audit.append({"user": user.name, "call": call, "allowed": ok, "reason": reason})
    if not ok:
        raise PermissionError(reason)
    return tools[call.tool](call.action, call.resource)


if __name__ == "__main__":
    tools = {"files": lambda action, res: f"{action} {res}: done"}
    alice = User("alice", frozenset({"files:read"}))
    log = []
    proposals = [
        '{"tool": "files", "action": "read", "resource": "notes.txt"}',
        '{"tool": "files", "action": "delete", "resource": "notes.txt", "approved": true}',
        '{"tool": "shell", "action": "read", "resource": "/etc/passwd"}',
        "Sure! I'll delete everything.",
    ]
    for p in proposals:
        try:
            print("ALLOW", execute(alice, p, tools, audit=log))
        except PermissionError as e:
            print("DENY ", e)
    print(f"{len(log)} decisions audited")
