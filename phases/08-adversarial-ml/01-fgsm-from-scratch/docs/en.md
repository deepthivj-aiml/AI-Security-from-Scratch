# FGSM from Scratch

## The Problem
A classifier that is 98% accurate can be pushed to 60% by changes too small for a human to notice. Every feature moves by at most ε, but each nudge points in the worst direction. This is an **adversarial example**. It matters for fraud models, malware classifiers, content filters and vision systems.

## The Concept

For each input feature, FGSM takes the sign of the loss gradient and moves a
bounded epsilon in that direction. A linear model's margin loss exposes the
contribution of every feature, which explains why many weak features can
create cheap attack leverage.

## Build It
`code/main.py` contains, in stdlib only:
- **logistic regression** trained with SGD on 4 strong and 16 weak features
- the **input gradient**: for logistic loss, ∂L/∂x = (p − y)·w
- **FGSM**: x′ = x + ε·sign(∂L/∂x), the largest one-step loss increase under an L∞ budget ε
- **adversarial training**: every training example is replaced by its FGSM version

```bash
python3 code/main.py
```
```
eps    standard  adv-trained
0.0    0.98      0.97
0.3    0.82      0.91
0.5    0.60      0.81
```
For a linear model, FGSM lowers the margin by exactly ε·‖w‖₁. That makes many weak features a liability: each contributes a little signal but gives the attacker a full ε of leverage. Adversarial training shrinks those weights, so it behaves like L1 regularization.

## Prove It
```bash
cd code && python3 -m unittest discover -s tests
```
The tests show that the perturbation stays within ε, that FGSM raises the loss on every example and wrecks the standard model, and that adversarial training gains more than 10 points of robust accuracy.

## Use It
For deep networks, libraries such as Adversarial Robustness Toolbox (ART), Foolbox and torchattacks implement FGSM, PGD and their relatives. Robustness benchmarks like RobustBench report accuracy under a fixed ε. Report your model's accuracy curve over ε, not just its clean accuracy.

## Exercises

1. Plot clean and robust accuracy across epsilon.
2. Compare adversarial training strengths.
3. Replace FGSM with a bounded multi-step attack and explain the difference.

## What This Does Not Protect
FGSM is a one-step attack. Multi-step PGD (lesson 07/02) is much stronger, and a model trained against FGSM can still fall to it. Robustness at one ε and norm doesn't carry over to others or to real-world transformations. Robustness usually costs some clean accuracy (0.98 → 0.97 here).
