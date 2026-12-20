# Roadmap

This is the technical curriculum plan. Every checkmarked lesson has runnable
code, passing tests, a quiz, and a reusable output artifact.

**Legend:** ✅ Complete · 🚧 In progress · ⬜ Planned

## Phase 00 · Setup & Threat Modeling
- ✅ 01 Threat model an AI app
- ✅ 02 Local security lab and evidence workflow
- ✅ 03 Map AI risks to OWASP, NIST, and MITRE ATLAS
- ✅ 04 Write authorization and abuse-case requirements
- ✅ 05 Ethical testing, scope, and rules of engagement
- ✅ 06 Architecture decision records for security controls

## Phase 01 · AI Engineering Foundations
- ✅ 01 Tokens and tokenizers
- ✅ 02 Embeddings and vector search
- ✅ 03 Neural networks and gradient descent
- ✅ 04 Attention and next-token sampling
- ✅ 05 A RAG pipeline from scratch
- ✅ 06 The agent loop and tool calling

## Phase 02 · Security Foundations for AI
- ✅ 01 Integrity with hashes and HMAC
- ✅ 02 Secrets handling for model and tool credentials
- ✅ 03 Identity, authentication, and session boundaries
- ✅ 04 Authorization models for AI workflows
- ✅ 05 Rate limits, quotas, and cost-abuse controls
- ✅ 06 Time, replay, ordering, and idempotency

## Phase 03 · Prompt Injection
- ✅ 01 Anatomy of prompt injection
- ✅ 02 Injection detectors and their limits
- ✅ 03 Direct injection across turns
- ✅ 04 Indirect injection through documents and tool results
- ✅ 05 Spotlighting, data marking, and delimiter design
- ✅ 06 Quarantine LLM and capability separation
- ✅ 07 Prompt-injection red-team corpus

## Phase 04 · Jailbreaks & Output Safety
- ✅ 01 Output encoding for HTML, SQL, shell, and JSON
- ⬜ 02 Jailbreak taxonomy and policy bypass patterns
- ⬜ 03 System-prompt and configuration leakage
- ⬜ 04 Schema-constrained output
- ⬜ 05 Refusal behavior and policy evaluation
- ⬜ 06 Multimodal and document-based bypasses
- ⬜ 07 Safety-versus-utility tradeoffs

## Phase 05 · RAG Security
- ✅ 01 Permission-aware retrieval
- ⬜ 02 Poisoned documents and retrieval-time canaries
- ⬜ 03 Citation integrity and provenance
- ⬜ 04 Tenant isolation for vector indexes
- ⬜ 05 Embedding leakage and reconstruction risks
- ⬜ 06 Delete, retention, and stale-context guarantees
- ⬜ 07 RAG abuse-case evaluation

## Phase 06 · Agentic AI Security: Agents, Tools & MCP
- ✅ 01 Tool call firewall
- ✅ 02 Approval receipts bound to exact requests
- ✅ 03 MCP capability and least-privilege boundaries
- ✅ 04 Sandboxing code and file tools
- ✅ 05 Cross-agent authorization and delegation
- ✅ 06 Agent loop budgets and idempotency
- ✅ 07 Agent memory trust and poisoning resistance
- ✅ 08 Audit evidence for tool actions

## Phase 07 · Data Poisoning & Backdoors
- ✅ 01 Label-flip poisoning
- ⬜ 02 Trigger backdoors in classifiers
- ⬜ 03 Clean-label poisoning
- ⬜ 04 Data provenance and contributor trust
- ⬜ 05 Training-set integrity gates
- ⬜ 06 Federated-learning poisoning
- ⬜ 07 Fine-tuning data review

## Phase 08 · Adversarial ML
- ✅ 01 FGSM from scratch
- ⬜ 02 PGD and robustness curves
- ⬜ 03 Adversarial training
- ⬜ 04 Black-box transfer attacks
- ⬜ 05 Evasion in text and tabular systems
- ⬜ 06 Certified and approximate robustness
- ⬜ 07 Robustness regressions in CI

## Phase 09 · Privacy & Data Leakage
- ✅ 01 PII redaction
- ⬜ 02 Membership inference
- ⬜ 03 Training-data extraction
- ⬜ 04 Differential privacy basics
- ⬜ 05 Prompt and trace data retention
- ⬜ 06 Tenant and cache isolation
- ⬜ 07 Privacy threat modeling

## Phase 10 · Model Supply Chain
- ✅ 01 Safe model loading
- ⬜ 02 Model signing and verification
- ⬜ 03 AI bill of materials
- ⬜ 04 Dependency and plugin provenance
- ⬜ 05 Training pipeline integrity
- ⬜ 06 Model hub trust and pinning
- ⬜ 07 Artifact malware triage

## Phase 11 · Red Teaming & Evals
- ✅ 01 Attack success rate harness
- ⬜ 02 Attack families and coverage maps
- ⬜ 03 Adaptive test generation
- ⬜ 04 LLM-as-judge validation
- ⬜ 05 Trajectory and multi-step evaluations
- ⬜ 06 False-positive and false-negative review
- ⬜ 07 Reproducible security reports

## Phase 12 · Guardrails & Monitoring
- ✅ 01 Input and output guardrail pipelines
- ⬜ 02 Bounded audit logging
- ⬜ 03 Detection rules for agent actions
- ⬜ 04 Anomaly detection on usage and cost
- ⬜ 05 Human review queues and evidence
- ⬜ 06 Safety telemetry without leaking data
- ⬜ 07 Alerting, triage, and response ownership

## Phase 13 · Governance & Compliance
- ⬜ 01 AI system inventory and risk tiers
- ⬜ 02 NIST AI RMF in engineering workflows
- ⬜ 03 EU AI Act control mapping
- ⬜ 04 Security cases and evidence bundles
- ⬜ 05 Model cards, limitations, and change control
- ⬜ 06 Vendor and third-party model review
- ⬜ 07 Policy exceptions and compensating controls

## Phase 14 · Identity, APIs & Service Security
- ⬜ 01 Threat modeling AI API boundaries
- ⬜ 02 OAuth and delegated identity for agents
- ⬜ 03 Per-resource authorization at retrieval and tool time
- ⬜ 04 Workload identity and short-lived credentials
- ⬜ 05 Webhook, MCP, and callback verification
- ⬜ 06 Abuse prevention and request budgets

## Phase 15 · Secure AI Infrastructure
- ⬜ 01 Containers and sandboxes for AI workloads
- ⬜ 02 Network egress and domain controls
- ⬜ 03 GPU serving isolation and multi-tenancy
- ⬜ 04 Kubernetes and cloud IAM boundaries
- ⬜ 05 Safe plugin and connector installation
- ⬜ 06 Backup, recovery, and model rollback
- ⬜ 07 Supply-chain policies for build and deployment

## Phase 16 · Detection Engineering
- ✅ 01 Detect suspicious AI tool traces
- ⬜ 02 Build rules for prompt and RAG abuse
- ⬜ 03 Behavioral baselines for agent systems
- ⬜ 04 Detection testing with labeled fixtures
- ⬜ 05 SIEM and audit-event normalization
- ⬜ 06 Purple-team detection exercises
- ⬜ 07 Detection quality and alert budgets

## Phase 17 · Incident Response & Forensics
- ⬜ 01 AI incident taxonomy
- ⬜ 02 Evidence collection from prompts, tools, and model gateways
- ⬜ 03 Containment without destroying evidence
- ⬜ 04 Reconstruct multi-agent timelines
- ⬜ 05 Preserve privacy during investigations
- ⬜ 06 Root-cause analysis for model and control failures
- ⬜ 07 Incident communication and postmortems

## Phase 18 · Secure Delivery & Assurance
- ⬜ 01 Security acceptance criteria for AI features
- ⬜ 02 Security tests in CI
- ⬜ 03 Release gates and rollback plans
- ⬜ 04 Threat-model drift detection
- ⬜ 05 Red-team findings and remediation evidence
- ⬜ 06 Production readiness reviews
- ⬜ 07 Continuous assurance and control ownership

## Phase 19 · Capstone Projects
- ⬜ 01 Secure support agent end to end
- ⬜ 02 Red-team and report on a RAG app
- ⬜ 03 Build a model supply-chain gate
- ⬜ 04 Build an agent audit and approval system
- ⬜ 05 Build a privacy-preserving model gateway
- ⬜ 06 Conduct a tabletop AI incident exercise
- ⬜ 07 Secure an AI coding agent workspace
- ⬜ 08 Build a multi-tenant RAG security gateway
- ⬜ 09 Red-team a multimodal assistant
- ⬜ 10 Investigate a poisoned model incident
- ⬜ 11 Detect and contain an abused agent
- ⬜ 12 Publish an AI security assurance case
