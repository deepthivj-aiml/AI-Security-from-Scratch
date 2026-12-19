# Skill: Artifact Integrity Check

- [ ] Never trust a hash delivered over the same channel as the file.
- [ ] Pin hashes in version control or sign a manifest (HMAC internally, Sigstore/GPG publicly).
- [ ] Compare digests with a constant-time function.
- [ ] Canonicalize anything you sign (sorted keys, fixed separators).
- [ ] Verify before load, fail closed, and log the result.
- [ ] Keep signing keys in a secret manager and rotate them.
