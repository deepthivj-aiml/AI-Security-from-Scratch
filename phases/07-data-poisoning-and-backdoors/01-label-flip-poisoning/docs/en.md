# Label-Flip Poisoning

## The Problem
Models learn from data you didn't fully write: scraped pages, user feedback, crowdsourced labels, fine-tuning sets from partners. An attacker who controls a slice of that data controls part of the model.

## The Concept

The mean follows every contributing outlier, while a coordinate-wise median is
stable while poison remains a minority. Its robustness is statistical, not
unlimited: once poison crosses the breakdown point, the estimator follows the
attacker's distribution.

## Build It
`code/main.py` sets up:
- a 2-class dataset and a **nearest-centroid** classifier
- an attacker who injects points deep inside class 1 but **labeled 0**, which drags the class-0 centroid across the boundary
- a defense that swaps the mean for the **coordinate-wise median**, a robust statistic that ignores a minority of outliers

```bash
python3 code/main.py
```
Example output:
```
poison= 60  clean/mean=0.98  poisoned/mean=0.90  poisoned/median=0.95
poison=150  clean/mean=0.98  poisoned/mean=0.77  poisoned/median=0.41
```

## Prove It
```bash
cd code && python3 -m unittest discover -s tests
```
The tests show that poison degrades the mean model and that the median resists minority poison. They also show that the median **collapses** once poison outnumbers genuine data, past its 50% breakdown point.

## Use It
Real pipelines defend in layers. **Provenance**: know where each sample came from. **Filtering**: dedupe, outlier and label-consistency checks. **Robust training**: trimmed losses, robust aggregation in federated learning. **Evaluation**: a trusted held-out set that the attacker can't touch.

## Exercises

1. Plot accuracy against poison share.
2. Add a contributor cap and trusted held-out set.
3. Construct a clean-label poison case that the median may not catch.

## What This Does Not Protect
Robust statistics only help when the attacker controls less than about half the data. Clean-label and backdoor attacks (lesson 06/02) use correctly labeled points that pass outlier checks. Accuracy on your test set can look fine while one targeted input is still flipped.
