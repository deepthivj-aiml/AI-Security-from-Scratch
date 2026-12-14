# Skill: AI App Threat Model

When reviewing an AI feature:
1. List components: users, LLMs, tools, datastores, external content.
2. Assign trust: untrusted / partial / trusted. Model output is never more than *partial*.
3. Draw every flow; mark flows that change trust level.
4. For each crossing apply STRIDE; at minimum check:
   - untrusted → LLM: prompt injection
   - LLM → tool: privilege escalation, missing approval, missing audit
   - datastore → user: data disclosure across tenants
5. Name a control and an owner for every row. A row with no control is an accepted risk; write that down.
