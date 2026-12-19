# Safe Model Loading

## The Problem
`torch.load`, `joblib.load` and `pickle.load` can all execute code. A pickle is a small program for a stack machine, and its `GLOBAL`/`STACK_GLOBAL` + `REDUCE` opcodes can call `os.system`. Malicious models uploaded to public model hubs have used exactly this. Downloading a model and loading it is the same as running someone else's code.

## The Concept

A pickle scanner observes stack-machine opcodes but does not execute the
pickle. It allows a narrow set of globals and fails closed when an import
cannot be resolved statically. Hash pinning then binds the scanned bytes to a
known artifact.

## Build It
`code/main.py` does three things:
- **statically disassembles** the pickle with `pickletools.genops`, never calling `pickle.loads` during the scan, and lists every import the pickle would perform
- allows only a small **allowlist** of plain-data globals and **fails closed** on malformed streams
- **refuses to guess** `STACK_GLOBAL` arguments unless they are literal strings pushed immediately before it

The third point blocks a real bypass. An attacker can push decoy strings like `collections`/`OrderedDict`, then fetch `posix`/`system` from the memo. A naive scanner that reads "the last two strings" reports the decoys. The test suite builds this payload by hand.

`safe_load` first checks the **pinned SHA-256** (lesson 01/01), then scans, then loads.

```bash
python3 code/main.py
```

## Prove It
```bash
cd code && python3 -m unittest discover -s tests
```
The tests show that plain data loads and that `os.system`/`exec` payloads are caught under every pickle protocol. They also check that the memo-indirection bypass is caught, that a hash mismatch is rejected and that truncated files fail closed.

## Use It
Prefer formats that can't execute code: **safetensors** for weights and ONNX/GGUF where they fit. Use `torch.load(..., weights_only=True)`. Scanners such as picklescan and ModelScan apply this same technique to model hubs. Pin model revisions by commit hash, not by a branch name.

## Exercises

1. Add a reviewed safe global and document its gadget risk.
2. Construct a memo-based import-indirection payload.
3. Compare a safe tensor format with this pickle scan.

## What This Does Not Protect
An allowlist scanner is only as good as its allowlist. Adding a broad module like `numpy` can reopen gadget chains, so keep it minimal. Scanning doesn't detect poisoned or backdoored **weights** (Phase 07). The weights can be perfectly safe to load and still behave maliciously.
