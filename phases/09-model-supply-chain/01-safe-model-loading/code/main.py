"""Scan pickle-based model files for code execution without loading them, and pin hashes."""
import hashlib
import pickle
import pickletools

# Imports a pickle may legitimately need for plain model data.
SAFE_GLOBALS = {
    ("collections", "OrderedDict"),
    ("builtins", "list"), ("builtins", "dict"), ("builtins", "tuple"), ("builtins", "set"),
}


STRING_OPS = {"SHORT_BINUNICODE", "BINUNICODE", "UNICODE", "BINUNICODE8"}
MEMO_WRITES = {"MEMOIZE", "PUT", "BINPUT", "LONG_BINPUT"}


def find_imports(data: bytes):
    """Statically list (module, name) pairs the pickle would import. Never calls pickle.loads.

    STACK_GLOBAL reads its arguments from the stack. We only trust them when the two
    preceding ops (ignoring memo writes) are literal string pushes; anything else, such
    as strings fetched from the memo, is unresolvable and reported as unsafe.
    """
    imports, recent = [], []  # recent: last non-memo-write ops as (name, arg)
    for op, arg, _ in pickletools.genops(data):
        if op.name in ("GLOBAL", "INST"):
            module, name = arg.split(" ", 1)
            imports.append((module, name))
        elif op.name == "STACK_GLOBAL":
            last2 = recent[-2:]
            if len(last2) == 2 and all(n in STRING_OPS for n, _ in last2):
                imports.append((last2[0][1], last2[1][1]))
            else:
                imports.append(("<unresolved>", "STACK_GLOBAL"))
        if op.name not in MEMO_WRITES:
            recent.append((op.name, arg))
    return imports


def scan(data: bytes):
    try:
        imports = find_imports(data)
    except Exception as e:  # truncated or malformed stream
        return False, [f"unparseable pickle: {e}"]
    bad = [f"{m}.{n}" for m, n in imports if (m, n) not in SAFE_GLOBALS]
    return not bad, bad


def safe_load(data: bytes, pinned_sha256: str):
    if hashlib.sha256(data).hexdigest() != pinned_sha256:
        raise ValueError("hash mismatch: artifact is not the one you pinned")
    ok, bad = scan(data)
    if not ok:
        raise ValueError(f"unsafe pickle imports: {bad}")
    return pickle.loads(data)


class Malicious:
    """What an attacker uploads: unpickling calls os.system."""
    def __reduce__(self):
        import os
        return (os.system, ("echo pwned",))


if __name__ == "__main__":
    good = pickle.dumps({"weights": [0.1, 0.2], "bias": 0.0})
    evil = pickle.dumps(Malicious())
    print("good:", scan(good))
    print("evil:", scan(evil))
    print("loaded:", safe_load(good, hashlib.sha256(good).hexdigest()))
    try:
        safe_load(evil, hashlib.sha256(evil).hexdigest())
    except ValueError as e:
        print("blocked:", e)
