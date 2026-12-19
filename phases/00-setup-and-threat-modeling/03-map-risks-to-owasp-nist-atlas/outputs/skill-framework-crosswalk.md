# Skill: Framework Coverage Crosswalk

1. Declare system features: tools, rag, fine_tuning, third_party_model, rendered_output, user_facing.
2. Derive applicable OWASP LLM 2025 categories from features; LLM01/02/07/10 apply to any LLM.
3. Tag every finding with one controlled risk tag; map tag → OWASP + ATLAS + NIST in a versioned catalog.
4. Validate the catalog: every referenced ID must exist in the pinned framework version.
5. Status per category: gap → open → untested → verified (or n/a with justification).
6. CI gate: fail on gap and open; allow open only with an owned, expiring accepted-risk record.
7. Report per audience: OWASP for developers, ATLAS for red/detection teams, NIST for governance.
