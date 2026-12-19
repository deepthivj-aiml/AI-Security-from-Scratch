# ADR-0002: Apply document ACLs before vector ranking

- Status: Accepted
- Date: 2026-10-14
- Deciders: search-platform, appsec
- Threats: TM-03
- Controls: ACL pre-filter in retrieval query; tenant partition key
- Verification: phases/05-rag-security/01-permission-aware-retrieval/code/tests/test_main.py::test_filters_never_return_forbidden_docs
- Review-By: 2027-10-14

## Context
The knowledge base mixes documents from several teams and tenants. Post-filtering ranked results leaked titles in logs and starved result sets.

## Decision
Every retrieval query includes the caller's tenant and group filter, evaluated by the index before ranking.

## Consequences
Restricted documents never reach the model context. Index must store ACL metadata and be re-indexed when ACLs change.

## Alternatives Considered
- Post-filter after ranking: rejected; starves results and still processes forbidden text.
- One index per tenant: kept as an option for very large tenants.
