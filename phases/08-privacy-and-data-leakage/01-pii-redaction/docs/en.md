# PII Redaction

## The Problem
Users paste emails, card numbers and SSNs into chatbots. That text goes to a model provider, lands in logs and traces, and may end up in fine-tuning data. Once it leaves your boundary you can't pull it back.

## Build It
`code/main.py` builds a `Redactor` that:
- detects EMAIL, CARD, SSN, PHONE and IP with regexes
- **validates** matches to cut false positives: the **Luhn checksum** for cards and SSA rules for SSNs, so an order number isn't redacted as a card
- replaces each value with a **stable placeholder** (`[EMAIL_1]`), so the same value always maps to the same token and the LLM can still reason about the text
- keeps a per-conversation **vault** so the app can `restore` placeholders in the model's reply

```bash
python3 code/main.py
```

## Prove It
```bash
cd code && python3 -m unittest discover -s tests
```
The tests show that every PII type is removed, that placeholders are stable and the round-trip is exact, and that invalid cards and SSNs are left alone. They also cover a **known gap**: names are not detected.

## Use It
Microsoft Presidio, AWS Comprehend PII, Google Cloud DLP and LLM gateways do the same job. They add NER models for names and addresses and support many locales. Redact before logging and tracing too, not just before the model call.

## What This Does Not Protect
Regexes miss names, addresses, free-text health details and PII in other languages or formats. Quasi-identifiers (ZIP + birthdate + gender) can re-identify people even when nothing on its own looks like PII. Keep the vault scoped to one conversation and user. A shared vault would let one user restore another user's placeholders.
