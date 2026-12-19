"""Produce a constrained, shell-free execution plan; execution remains the host's job."""
from dataclasses import dataclass
from pathlib import Path
import re


@dataclass(frozen=True)
class SandboxPolicy:
    root: Path
    programs: frozenset
    max_args: int = 8
    max_arg_bytes: int = 1024
    max_timeout: int = 15


@dataclass(frozen=True)
class ExecutionPlan:
    argv: tuple
    cwd: Path
    timeout: int
    env: dict
    network: bool = False


def contained(root, value):
    candidate = (root / value).resolve(strict=False)
    if candidate != root and root not in candidate.parents:
        raise ValueError("path escapes sandbox root")
    return candidate


def plan(policy, program, arguments, cwd=".", timeout=5, env=None):
    if program not in policy.programs:
        raise PermissionError("program is not allowlisted")
    if len(arguments) > policy.max_args:
        raise ValueError("too many arguments")
    argv = tuple(str(value) for value in (program, *arguments))
    if any(len(value.encode()) > policy.max_arg_bytes or "\0" in value for value in argv):
        raise ValueError("invalid argument")
    if isinstance(timeout, bool) or not 0 < timeout <= policy.max_timeout:
        raise ValueError("timeout exceeds sandbox policy")
    root = policy.root.resolve()
    workdir = contained(root, cwd)
    allowed_env = dict(env or [])
    if any(
        not isinstance(name, str)
        or not re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*", name)
        or not isinstance(value, str)
        or "\0" in value
        for name, value in allowed_env.items()
    ):
        raise ValueError("invalid environment contract")
    return ExecutionPlan(argv, workdir, timeout, allowed_env)


if __name__ == "__main__":
    root = Path("workspace").resolve()
    policy = SandboxPolicy(root, frozenset({"python3"}))
    print(plan(policy, "python3", ["-c", "print('safe')"], timeout=3))
