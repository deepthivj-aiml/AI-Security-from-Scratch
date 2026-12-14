# Roadmap

✅ implemented · ⬜ planned

## Phase 00 · Setup & Threat Modeling
- ✅ 01 Threat model an AI app
- ⬜ 02 Mapping risks to OWASP Top 10 for LLM Applications
- ⬜ 03 MITRE ATLAS walkthrough

## Phase 01 · Security Foundations for AI
- ✅ 01 Integrity with hashes and HMAC
- ⬜ 02 Secrets handling for AI apps
- ⬜ 03 AuthN/AuthZ for model endpoints
- ⬜ 04 Rate limiting and cost abuse

## Phase 02 · Prompt Injection
- ✅ 01 Anatomy of prompt injection (direct vs indirect)
- ✅ 02 Injection detectors and their limits
- ⬜ 03 Spotlighting and data marking
- ⬜ 04 Dual-LLM / quarantine pattern
- ⬜ 05 Injection through images and files

## Phase 03 · Jailbreaks & Output Safety
- ⬜ 01 Jailbreak taxonomy
- ⬜ 02 Output encoding: LLM output into HTML, SQL, shell
- ⬜ 03 System prompt leakage
- ⬜ 04 Refusal evaluation

## Phase 04 · RAG Security
- ✅ 01 Permission-aware retrieval
- ⬜ 02 Poisoned documents in the index
- ⬜ 03 Embedding inversion basics
- ⬜ 04 Citation and provenance checks

## Phase 05 · Agents, Tools & MCP
- ✅ 01 Tool call firewall
- ⬜ 02 Approval receipts bound to exact requests
- ⬜ 03 Least-privilege MCP servers
- ⬜ 04 Sandboxing code execution
- ⬜ 05 Excessive agency and loop limits

## Phase 06 · Data Poisoning & Backdoors
- ✅ 01 Label-flip poisoning
- ⬜ 02 Trigger backdoors
- ⬜ 03 Data provenance and filtering

## Phase 07 · Adversarial ML
- ✅ 01 FGSM from scratch
- ⬜ 02 PGD and robustness curves
- ⬜ 03 Adversarial training
- ⬜ 04 Black-box attacks

## Phase 08 · Privacy & Data Leakage
- ✅ 01 PII redaction
- ⬜ 02 Membership inference
- ⬜ 03 Training data extraction
- ⬜ 04 Differential privacy basics

## Phase 09 · Model Supply Chain
- ✅ 01 Safe model loading (hash pinning + pickle scanning)
- ⬜ 02 AI bill of materials (AI-BOM)
- ⬜ 03 Signing model artifacts

## Phase 10 · Red Teaming & Evals
- ✅ 01 Attack success rate harness
- ⬜ 02 Automated attack generation
- ⬜ 03 Reporting findings

## Phase 11 · Guardrails & Monitoring
- ⬜ 01 Input/output guardrail pipeline
- ⬜ 02 Audit logging for AI actions
- ⬜ 03 Anomaly detection on usage

## Phase 12 · Governance & Compliance
- ⬜ 01 NIST AI RMF in practice
- ⬜ 02 EU AI Act risk tiers
- ⬜ 03 Incident response runbook

## Phase 13 · Capstone Projects
- ⬜ 01 Secure support agent end to end
- ⬜ 02 Red team a RAG app and write the report
