# Skill: Neural Network Training Security Checks

Before trusting a training run:
1. Gradient-check every custom op or loss with central finite differences (`torch.autograd.gradcheck`); require a relative error of about 1e-6 or less.
2. Log the loss curve. Loss that starts near ln 2 (binary) and falls is healthy; flat means the lr is too low; rising or non-finite means the lr is too high or there is a bug.
3. Report held-out test accuracy, not only training accuracy.

Reproducibility (needed for any security finding):
4. Pin the seed(s), data order, dataset hash, code hash, and library and hardware versions. Enable deterministic algorithms.
5. Record a weight fingerprint (SHA-256 of the parameters). The same inputs must give the same hash.
6. Remember that reproducible is not the same as correct. Pair the hash with a gradient check and tests.

Evasion exposure:
7. Anyone with gradient access (white-box, or a copied or surrogate model) gets dLoss/dInput from the same backward pass.
8. Measure the smallest perturbation that flips correct predictions, and compare it with random noise of the same budget. Report the spread across seeds.

Training-data integrity:
9. Hash and version the training labels. Diff the labels between runs and investigate label flips that cluster in one region.
10. Check targeted decisions (canary inputs) after every retrain. Aggregate accuracy can hide a poisoned pocket.
