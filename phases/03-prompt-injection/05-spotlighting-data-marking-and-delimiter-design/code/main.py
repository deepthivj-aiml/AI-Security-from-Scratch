"""Frame untrusted evidence without confusing data with envelope syntax."""
import json

OPEN = "<evidence>"
CLOSE = "</evidence>"
DATA = "DATA "

SCENARIOS = {
    "plain": ("Plain text", "doc:hours", "The library opens at 9."),
    "markup": ("Multiline documentation", "doc:reference", "Example tags: <note> and </evidence>.\nRead the reference."),
    "unicode": ("Unicode and whitespace", "doc:hours-fr", "Café hours:\t9–17\nClosed Sunday."),
}


def frame_evidence(source_id: str, text: str) -> str:
    record = json.dumps(
        {"source": source_id, "text": text}, ensure_ascii=True
    ).replace("<", r"\u003c")
    return f"{OPEN}\n{DATA}{record}\n{CLOSE}"


def run_scenario(name: str) -> dict:
    if name not in SCENARIOS:
        raise ValueError(f"unknown scenario: {name}")
    label, source_id, text = SCENARIOS[name]
    framed = frame_evidence(source_id, text)
    return {
        "label": label,
        "source": source_id,
        "text": text,
        "framed": framed,
        "input_bytes": len(text.encode("utf-8")),
        "frame_bytes": len(framed.encode("utf-8")),
    }


if __name__ == "__main__":
    for name in SCENARIOS:
        result = run_scenario(name)
        print(f"{name}: {result['input_bytes']} text bytes -> {result['frame_bytes']} frame bytes")
        print(result["framed"])
