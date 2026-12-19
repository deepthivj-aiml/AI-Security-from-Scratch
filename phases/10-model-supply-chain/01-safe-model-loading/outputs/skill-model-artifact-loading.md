# Skill: Model Artifact Loading Review

- [ ] Use non-executable formats (safetensors) wherever possible.
- [ ] `torch.load(weights_only=True)`; never plain `pickle.load` on downloaded files.
- [ ] Pin model revisions by commit/hash; verify before load.
- [ ] Scan pickles statically with an allowlist; fail closed on unknown or unresolvable imports.
- [ ] Load untrusted models in a sandbox with no network/secrets.
- [ ] Record every model artifact in your AI-BOM with source and hash.
