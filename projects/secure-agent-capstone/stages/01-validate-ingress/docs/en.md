# Validate Untrusted Request Input

Implement `parse_request` as an exact, byte-bounded envelope containing only
`request_id` and `query`. Identity and tenant come from the authenticated
application, never from model-controlled JSON.
