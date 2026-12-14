"""Why a plain hash next to a file is not integrity, and how HMAC fixes it."""
import hashlib
import hmac
import json


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


# Naive scheme: publish file + its hash side by side.
def naive_publish(weights: bytes) -> dict:
    return {"weights": weights, "sha256": sha256(weights)}


def naive_verify(bundle: dict) -> bool:
    return sha256(bundle["weights"]) == bundle["sha256"]


# Keyed scheme: the tag can only be produced by someone holding the key.
def sign_manifest(key: bytes, manifest: dict) -> str:
    body = json.dumps(manifest, sort_keys=True, separators=(",", ":")).encode()
    return hmac.new(key, body, hashlib.sha256).hexdigest()


def verify_manifest(key: bytes, manifest: dict, tag: str) -> bool:
    return hmac.compare_digest(sign_manifest(key, manifest), tag)


def verify_artifact(key: bytes, manifest: dict, tag: str, weights: bytes) -> bool:
    return verify_manifest(key, manifest, tag) and hmac.compare_digest(manifest["sha256"], sha256(weights))


if __name__ == "__main__":
    key = b"demo-key-load-from-a-secret-store"
    good = b"\x00\x01good-weights"
    evil = b"\x00\x01backdoored-weights"

    bundle = naive_publish(good)
    bundle["weights"], bundle["sha256"] = evil, sha256(evil)
    print("naive scheme accepts attacker's swap:", naive_verify(bundle))

    manifest = {"name": "classifier", "version": "1.0", "sha256": sha256(good)}
    tag = sign_manifest(key, manifest)
    forged = dict(manifest, sha256=sha256(evil))
    print("HMAC accepts original:", verify_artifact(key, manifest, tag, good))
    print("HMAC accepts swapped weights:", verify_artifact(key, manifest, tag, evil))
    print("HMAC accepts forged manifest:", verify_artifact(key, forged, tag, evil))
