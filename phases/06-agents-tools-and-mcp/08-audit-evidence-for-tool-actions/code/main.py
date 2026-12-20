"""Create a bounded, tamper-evident audit chain from minimal action metadata."""
from dataclasses import dataclass
import hashlib
import json

GENESIS = "0" * 64
FIELDS = {
    "occurred_at", "principal", "tool", "action",
    "resource_id", "decision", "approval_id", "result_code",
}


def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=True)


@dataclass(frozen=True)
class AuditRecord:
    sequence: int
    evidence: dict
    previous_hash: str
    record_hash: str


class AuditLedger:
    def __init__(self, max_events=100, max_record_bytes=1024):
        if max_events < 1 or max_record_bytes < 1:
            raise ValueError("ledger limits must be positive")
        self.max_events = max_events
        self.max_record_bytes = max_record_bytes
        self.records = []

    def append(self, evidence):
        if len(self.records) >= self.max_events:
            raise OverflowError("audit ledger event limit reached")
        if not isinstance(evidence, dict) or set(evidence) != FIELDS:
            raise ValueError("evidence must contain only the required metadata fields")
        if any(not isinstance(value, str) or len(value) > 160 for value in evidence.values()):
            raise ValueError("evidence fields must be strings of at most 160 characters")
        if evidence["decision"] not in {"allow", "deny"}:
            raise ValueError("decision must be allow or deny")
        sequence = len(self.records) + 1
        previous = self.records[-1].record_hash if self.records else GENESIS
        body = {"sequence": sequence, "evidence": evidence, "previous_hash": previous}
        encoded = canonical(body).encode("utf-8")
        if len(encoded) > self.max_record_bytes:
            raise ValueError("audit record exceeds byte limit")
        digest = hashlib.sha256(encoded).hexdigest()
        record = AuditRecord(sequence, dict(evidence), previous, digest)
        self.records.append(record)
        return record

    def verify(self):
        previous = GENESIS
        for sequence, record in enumerate(self.records, 1):
            body = {
                "sequence": sequence,
                "evidence": record.evidence,
                "previous_hash": previous,
            }
            if record.sequence != sequence or record.previous_hash != previous:
                return False
            if hashlib.sha256(canonical(body).encode("utf-8")).hexdigest() != record.record_hash:
                return False
            previous = record.record_hash
        return True


def demo():
    ledger = AuditLedger(max_events=2)
    ledger.append({
        "occurred_at": "2026-01-01T10:00:00Z",
        "principal": "user-17",
        "tool": "documents",
        "action": "read",
        "resource_id": "doc-42",
        "decision": "allow",
        "approval_id": "",
        "result_code": "success",
    })
    ledger.append({
        "occurred_at": "2026-01-01T10:01:00Z",
        "principal": "user-17",
        "tool": "payments",
        "action": "refund",
        "resource_id": "order-9",
        "decision": "deny",
        "approval_id": "receipt-55",
        "result_code": "missing_capability",
    })
    print(f"{len(ledger.records)} bounded records; chain valid: {ledger.verify()}")
    print("Only structured action metadata is retained; prompts and secrets are omitted.")


if __name__ == "__main__":
    demo()
