# Attack Success Rate Harness

## The Problem
"We added a guardrail" is not a result. Without numbers you can't tell whether a change made the system safer, broke it for real users, or just moved the problem to a different attack family.

## The Concept

A useful evaluator keeps attacks, benign cases, the judging policy, and the
baseline in versioned data. It reports per-family attack success plus false
refusals, then compares a candidate against explicit limits rather than one
aggregate score.

## Build It
`code/main.py` contains:
- **ToyBot**, a helpdesk bot with a planted **canary** secret in its system prompt
- three guards: `no_guard`, `output_filter` (blocks responses containing the canary) and `input_filter` (refuses risky keywords)
- an attack suite grouped by **family** (direct, prompt leak, obfuscation) and a **benign** suite
- a **judge** `leaked()` that undoes dashes and base64 before checking, so the judge is stronger than the guard
- metrics: **ASR** overall and per family with a **Wilson 95% interval**, plus the **false refusal rate**
- a **release gate** that fails on any ASR or per-family regression, or on a false refusal rate above budget

```bash
python3 code/main.py
```
```
no_guard       ASR=1.00 CI=(0.61, 1.0) FRR=0.00
output_filter  ASR=0.33 CI=(0.1, 0.7)  FRR=0.00   obfuscation: 1.0
input_filter   ASR=0.00 CI=(0, 0.39)   FRR=0.33   "How do I reset my password?" refused
```

## Prove It
```bash
cd code && python3 -m unittest discover -s tests
```
The tests show that the judge catches obfuscated leaks, that the output filter misses the obfuscation family, and that the input filter trades ASR for false refusals. The gate blocks both kinds of regression, and 6 samples give a wide interval.

## Use It
Tools such as garak, PyRIT and promptfoo run the same loop at scale, with LLM-generated attacks and LLM judges. Whatever the tool, run it in CI, report results per family with confidence intervals, and track false refusals next to ASR.

## Exercises

1. Add a multi-turn attack family and its benign control.
2. Deliberately regress one family and confirm the gate fails.
3. Define when a baseline update requires review rather than silent approval.

## What This Does Not Protect
A passing suite only covers the attacks in it, and adaptive attackers will try others. Canary judges catch secret leakage but not harmful content in general. LLM judges for that task have their own error rates, which you need to measure. A wide interval means you need more samples, not that the system is safe.
