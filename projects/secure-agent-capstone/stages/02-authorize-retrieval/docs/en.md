# Authorize and Sanitize Retrieval

Implement `secure_retrieve`. Filter by tenant and principal group before
ranking; reject quarantined, poisoned, and hash-mismatched chunks. Return a
stable top-k result.
