# Injection Detectors and Their Limits

## The Problem
"Just filter the bad prompts" is the first defense everyone tries. Detectors help, but only if you measure them. Otherwise you don't know how many attacks get through or how many real users get blocked.

## The Concept

A detector has a decision boundary and a labeled sample space. Precision asks
how often an alert is real, recall asks how many attacks are caught, and a
single aggregate score can hide a completely unhandled attack family.

## Build It
`code/main.py` builds two detectors:
- `keyword_detector`: regexes for common injection phrases
- `normalized_detector`: the same regexes after NFKC normalization, homoglyph folding, zero-width stripping and punctuation collapsing

It then scores both on a labeled set of attacks (plain, homoglyph, zero-width, punctuation, paraphrase, base64) and benign lookalikes. Results are reported as **precision** and **recall**.

```bash
python3 code/main.py
```

## Prove It
```bash
cd code && python3 -m unittest discover -s tests
```
The tests show that normalization defeats the homoglyph and zero-width tricks and raises recall. They also show that **neither** detector is complete: paraphrase and base64 still get through, and benign text still triggers false alarms.

## Use It
Production classifiers such as Prompt Guard, Lakera and Azure Prompt Shields replace regexes with trained models. The method stays the same: keep a labeled eval set, track precision and recall per attack family, and re-run it on every change (Phase 11).

## Exercises

1. Add a Unicode and a multi-line evasion.
2. Add a benign phrase that resembles the signature.
3. Write a release gate that checks recall per attack family.

## What This Does Not Protect
A detector is a speed bump. Attackers adapt to whatever you deploy, and every false positive blocks a real user. Pair detectors with the architectural controls from lesson 01 and Phase 06. A detector should never be the only control in front of a sensitive tool.
