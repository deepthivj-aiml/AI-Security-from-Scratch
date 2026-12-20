# Spotlighting, Data Marking, and Delimiter Design

## The Problem

A retrieval system can correctly authorize access to a document and still
misrepresent that document when it builds model context. Text that belongs to
a source should remain recognizable as data, even when it contains newlines,
quotes, Unicode characters, or literal markup from a technical manual.
Authorization to read content is not permission to treat it as instructions.

## The Concept

**Spotlighting** is a family of techniques for making untrusted context more
distinguishable to a model. Three related techniques solve different problems:

| Technique | Purpose | Limit |
|---|---|---|
| Delimiting | Give a passage an explicit beginning and end | A delimiter is only structurally meaningful if the serializer keeps it distinct from data |
| Data marking | Give the passage a visible, consistent cue such as a `DATA` prefix | A marker has no privileged meaning to a model |
| Encoding | Represent data characters safely within the chosen grammar | The model may still interpret what the encoded content means |

These are not interchangeable. In particular, a frame that round-trips exactly
through a parser does **not** make a language model use the same grammar. Keep
application instructions in their designated message and carry evidence in a
separate data field or message where the API supports it. Validate the output
and check permissions at tool execution regardless of how context was rendered.

### Define the contract before choosing markers

This lab uses three physical lines: an opening tag, one marked JSON record,
and a closing tag. The application adds both tags and the `DATA ` prefix.
The record carries `source` and `text`. The caller supplies the source ID from
retrieval metadata, not from claims inside the passage; giving an ID to a
passage does not make the passage true.

Python's JSON encoder serializes quotes, backslashes, newlines, and control
characters inside strings. `ensure_ascii=True` also serializes non-ASCII
characters, including Unicode line separators, as escapes. JSON alone allows
literal `<`, so the lab encodes it as `\u003c` **after** serialization. That
keeps the opener and closer out of the record line while preserving the original
text on decoding. Escaping before JSON serialization would double-escape the
inserted backslash and change the decoded value. Both fields receive the same
encoding; protecting only the passage would leave the source field outside
the contract.

### Choose the representation for the consumer

Prefer native structured fields when available. A JSON-only API does not need
a second tag grammar just to transport JSON. For a human or model reading a
prompt, a fixed label can improve legibility, but escaping printable Unicode
can make multilingual text harder to read. A per-line marking approach adds
repeated cues but must define how it treats line boundaries. A random marker can
reduce accidental collisions but does not replace correct serialization. None
of these choices grants authority. A transport serializer is not an HTML encoder
either: the course site separately escapes the preview before rendering it.

## Learning Objectives

- Distinguish spotlighting, data marking, and delimiter encoding.
- Build a representation that preserves source metadata and exact text.
- Verify framing independently of model behavior or tool authorization.
- Explain the trade-off between representation overhead and readability.

## Build It

Run the standard-library lab from the repository root. It uses fixed examples
and prints the original text's UTF-8 byte count and the whole frame's byte count.
The latter includes both markers, the source ID, and the JSON syntax. These
are **not token counts**.

```bash
cd phases/03-prompt-injection/05-spotlighting-data-marking-and-delimiter-design/code
python3 main.py
```

The plain-text example renders as:

```text
plain: 23 text bytes -> 86 frame bytes
<evidence>
DATA {"source": "doc:hours", "text": "The library opens at 9."}
</evidence>
```

Open the lesson playground to compare the original and framed text for plain,
multiline, and multilingual examples. No model or external tool is invoked.

## Hands-On Lab

1. Run the program and inspect `markup`. Locate the two structural tags;
   the example tags inside the reference text appear as JSON escapes.
2. Compare `unicode` with `plain`. Explain why the output has more bytes
   than the passage and why that difference cannot tell you a provider's
   tokenizer count.
3. Verify that stripping the one `DATA ` prefix and decoding its record
   restores both fields exactly:

   ```bash
   python3 -m unittest discover -s tests -v
   ```

4. Trace the write boundary on paper: retrieval provides source ID and text,
   the serializer produces a frame, and the model receives it as evidence.
   Identify which component would separately authorize a proposed tool call
   (Phase 06, Lesson 01).

## Prove It

The tests check the physical frame shape and the decoded values separately.
A valid frame has exactly the two application-owned boundary lines and one record
line containing no raw `<`. Round-trip checks preserve ordinary tag examples,
quotes, backslashes, Unicode separators, metadata, and empty text. This catches
double escaping, missing encoding of metadata, and accidental extra lines.

Production evaluation needs two different acceptance criteria. The serializer
must preserve structure and content for every supported input. Model-facing
evaluation should measure evidence comprehension and correct citations across
languages and input lengths; tool-action tests should independently verify
that policy rejects out-of-scope requests and leaves no side effect (Phase 03,
Lesson 04). A passing serializer suite says nothing about either result.

## Use It

- Document the grammar and decide which component owns each field.
- Serialize metadata and content together. Do not concatenate raw strings
  into envelope syntax.
- Enforce passage and aggregate context limits. Budget the final representation
  with the deployment's tokenizer; omit whole records rather than cutting
  serialized frames in half.
- Keep provenance separate from truth, trust, and authorization. A correctly
  framed passage can still be wrong or stale.
- Verify the exact tool, action, actor, and resource independently of the prompt.

## Exercises

1. Extend the round-trip suite with a long, legitimate source passage; compare
   frame byte overhead before choosing a context budget.
2. Add a request-size check in the application and test the exact boundary
   with ASCII and multilingual text. Do not truncate inside a frame.
3. Compare the lab frame with a native JSON message using the same evidence.
   List the constraints each representation can prove and those it cannot.

## What This Does Not Protect

This formatter is not a detector, sandbox, permission check, HTML sanitizer,
or proof of real-model resistance. It neither retrieves evidence nor checks
tenant access, factual accuracy, or whether the model obeys the intended data
boundary. Its narrow guarantee is an unambiguous representation that preserves
content under JSON decoding. Use separate authorization and output controls
for security decisions.
