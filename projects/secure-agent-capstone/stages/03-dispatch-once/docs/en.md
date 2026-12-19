# Authorize and Dispatch One Exact Tool Action

Implement `issue_approval` and `dispatch_once`. Bind the full call, verify
permission and resource, atomically consume the receipt, and persist the
idempotent result. A duplicate returns the result without a second side effect.
