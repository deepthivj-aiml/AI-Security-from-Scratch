# Sandboxed Tool Execution

## The Problem

Even an authorized command can escape its intended workspace. A shell string
enables metacharacter parsing, a symbolic link can point outside the approved
directory, and inherited environment variables can expose secrets to a child
process.

## The Concept

Build an explicit execution plan before creating a process. The plan has an
argv list, canonical working directory, bounded timeout, a fresh environment,
and no network by default. An operating-system sandbox enforces those plans.

## Build It

`code/main.py` returns an `ExecutionPlan` and never calls the shell. It checks
the program allowlist, argument count and bytes, NUL characters, timeout,
workspace containment, and symbolic links. Environment values come only from
the explicit mapping.

```bash
python3 code/main.py
```

## Prove It

```bash
cd code && python3 -m unittest discover -s tests
```

The tests deny shells, programs outside the allowlist, path traversal, symlink
escape, oversized arguments, NULs, and excessive timeouts. They also prove that
host environment variables are not inherited by the plan.

## Use It

In production, pass the plan to a sandbox runtime or container with a read-only
filesystem, an isolated working copy, resource and process limits, dropped
Linux capabilities, and network denial by default. The plan and sandbox are
separate controls.

## Exercises

1. Add a read-only path allowlist for arguments representing files.
2. Add CPU, memory, output-byte, and child-process limits.
3. Explain why a shell-free argv list does not prevent a harmful allowed program.

## What This Does Not Protect

This plan builder is not an operating-system sandbox. It does not execute the
plan, revoke privileges, block kernel exploits, isolate one user from
another, or prevent a permitted program from doing harm through its own
semantics.
