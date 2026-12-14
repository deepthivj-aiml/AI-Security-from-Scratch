# Skill: Training Data Poisoning Review

- [ ] Inventory every data source and who can write to it.
- [ ] Track provenance per sample (source, time, contributor).
- [ ] Cap any single source's share of the training set.
- [ ] Run outlier / label-consistency filters before training.
- [ ] Keep a trusted, attacker-inaccessible evaluation set; alert on drops.
- [ ] Prefer robust aggregation where contributors are untrusted (federated, feedback loops).
