# Neural Networks and Gradient Descent

## Learning Objectives

- Build a scalar reverse-mode autograd engine and a 2-layer MLP. Train the MLP with gradient descent.
- Prove that backprop is correct with a finite-difference gradient check.
- Use the same backward pass to get the gradient with respect to the input, then flip a correct prediction with it.
- Show that a few flipped training labels change a decision, and that a fixed seed gives identical weights.

## The Problem

Every model you will attack or defend in this course was produced by one loop:
run the model forward, measure the loss, use backpropagation to find each
parameter's gradient, and take a small step downhill. If that loop is a black
box to you, three later findings will look like magic:

1. **Evasion (Phase 08).** An attacker who can query or copy a model asks
   "which way should I nudge this input to change the answer?" Backprop
   answers that question for parameters, and it answers it for inputs too.
2. **Poisoning (Phase 07).** The model never sees a rule such as "logins on
   this ring are suspicious". It only sees labelled examples. Whoever controls
   a few labels controls part of the decision boundary.
3. **Reproducibility (Phase 00).** "The model flagged it on my machine" is
   not evidence. You need the same data, seed, and code to give the same
   weights, bit for bit, so a reviewer can rerun your finding.

This lesson builds the loop from scratch in a few hundred lines of standard-library
Python. Then it turns each of those three consequences into a runnable demo.

## The Concept

**A neural network is a function made of small differentiable pieces.** Our
model reads a login with two features: `x0`, how far the login hour is from
the user's habit, and `x1`, how far the location or travel speed is from
normal. It outputs P(suspicious):

```text
x0 ─┐   h_j = tanh(w1[j]·x + b1[j])   (6 hidden units)
    ├──► h_1..h_6 ──► z = w2·h + b2 ──► p = sigmoid(z)
x1 ─┘
loss = -log p           if the login is suspicious (y = 1)
loss = -log (1 - p)     if it is normal (y = 0)      (binary cross-entropy)
```

Normal logins cluster near the user's profile (the origin). Suspicious logins
form a ring around them, so no straight line separates the classes. The
tanh hidden layer is what lets the model learn a closed boundary.

**Gradient descent.** For every parameter `w`, take a step against the slope:
`w ← w − lr · ∂loss/∂w`. The learning rate `lr` sets the step size. If it is
too small, training crawls. If it is too large, each step overshoots the
valley, the loss climbs, and training diverges.

**Reverse-mode autodiff (backprop).** Each operation records its inputs and
its local derivative. The chain rule multiplies those local derivatives along
every path from the loss back to a node, and sums over the paths:

| Op | Forward | Local gradient pushed to inputs |
| --- | --- | --- |
| `a + b` | `a + b` | `a.grad += out.grad`, `b.grad += out.grad` |
| `a * b` | `a · b` | `a.grad += b · out.grad`, `b.grad += a · out.grad` |
| `tanh(a)` | `t` | `a.grad += (1 − t²) · out.grad` |
| `sigmoid(a)` | `s` | `a.grad += s(1 − s) · out.grad` |
| `log(a)` | `ln a` | `a.grad += out.grad / a` |

The `+=` matters. When a node feeds two consumers, its gradient is the sum
of both contributions. The nodes are visited in **reverse topological order**,
which guarantees that a node's gradient is complete before it is passed on to
that node's parents.

**Gradient check.** Calculus gives an independent answer that needs no
backprop: `(L(w+h) − L(w−h)) / 2h`. If backprop and the finite difference
agree to about 1e-8 for every parameter, the chain-rule code is right. This is
the unit test for every autograd engine.

**The input is just another leaf.** Backprop does not care whether a leaf is
a weight or a feature. Mark the input as a `Value`, call `backward()`, and
`x.grad` tells you which way each feature should move to increase the loss.
FGSM moves every feature by `ε` in the direction `sign(∂loss/∂x)`.

## Build It

All of the code is in `code/main.py`.

**1. `Value`: one scalar node.** Every operator returns a new node, stores its
parents, and attaches a closure with the local chain-rule step:

```python
def tanh(self):
    t = math.tanh(self.data)
    out = Value(t, (self,), "tanh")

    def backward():
        self.grad += (1.0 - t * t) * out.grad

    out._backward = backward
    return out
```

**2. `Value.backward()`.** An iterative depth-first search builds a
topological order. The root's gradient is seeded with 1, and the closures run
in reverse order:

```python
self.grad = 1.0
for node in reversed(order):
    if node._backward:
        node._backward()
```

**3. `MLP`.** The weights are created from `random.Random(seed)`, so the
initialization is deterministic. The forward pass is plain arithmetic on
`Value`s:

```python
hidden = [sum((w * xi for w, xi in zip(row, x)), b).tanh() for row, b in zip(self.w1, self.b1)]
return sum((w * h for w, h in zip(self.w2, hidden)), self.b2)
```

**4. `train()`.** Full-batch gradient descent. Each epoch zeroes the
gradients, calls `backward()`, and runs `p.data -= lr * p.grad`. It also
stops early if the loss explodes.

**5. `gradient_check()`.** Compares every parameter's backprop gradient with a
central finite difference and returns the worst relative error.

**6. `input_gradient()` and `minimal_fgsm()`.** These wrap the input in
`Value`s and read `x.grad`. Then they scan `ε` upward along `sign(grad)` until
the prediction flips. `random_flip_rate()` applies the same budget in random
sign directions, as a baseline.

**7. `poison_labels()`.** Relabels the `k` suspicious training logins closest
to a target login as "normal". The test then retrains with the same seed.

**8. `fingerprint()`.** The SHA-256 of every weight, printed to 12 significant
digits. Two runs produced the same model if and only if their hashes match.

```bash
python3 code/main.py          # guided demo, under 1 second
python3 code/main.py --help   # train / sweep / gradcheck / attack / poison
```

## Hands-On Lab

**Scenario.** Your team is replacing a rule-based login alert with a small
learned model. Before it ships, you must show that training works and that
the gradients are correct. You must also show the reviewers how an attacker
with model access could evade the model and how a few bad labels could
silence it. Every claim must be reproducible from a seed.

Run all commands from the lesson folder
`phases/01-ai-engineering-foundations/03-neural-networks-and-gradient-descent`.

**Step 1: Train and watch the loss fall.**

```bash
python3 code/main.py train --lr 2.0 --epochs 40 --seed 7
```

```text
epoch   0  loss 0.7163
epoch   5  loss 0.6606
epoch  10  loss 0.6353
epoch  15  loss 0.5922
epoch  20  loss 0.5259
epoch  25  loss 0.4432
epoch  30  loss 0.3604
epoch  35  loss 0.2907
final     loss 0.2460  (epochs run: 40)
train acc 1.00  test acc 1.00
weights sha256 dd0e1a9dd690b041
```

Notice that the starting loss is about `ln 2 ≈ 0.693`, which is a coin flip.
The test accuracy is measured on 40 logins the model never trained on.

**Step 2: Find out what the learning rate does.**

```bash
python3 code/main.py sweep --lrs 0.05 0.5 2 20
```

```text
lr      first-loss  last-loss  test-acc  verdict
0.05    0.7163      0.6925     0.28      too slow
0.5     0.7163      0.6342     0.75      learning
2       0.7163      0.2460     1.00      learning
20      0.7163      14.7365    0.55      DIVERGED
```

Every row starts from the same seed and the same first loss. At `lr=20` the
steps overshoot and the final loss is about 20 times worse than random
guessing.

**Step 3: Prove backprop is right.**

```bash
python3 code/main.py gradcheck
```

```text
max relative error, backprop vs finite differences: 5.67e-09
OK: backprop matches
```

**Step 4: Use the input gradient to evade the model.**

```bash
python3 code/main.py attack
```

```text
victim test[0] x=(+0.115, +0.948) label=1 pred=1 P(suspicious)=0.745
dLoss/dInput = (-0.269, -0.080)  -> direction [-1, -1]
smallest FGSM eps that flips it: 0.45
adversarial x=(-0.335, +0.498) pred=0 P(suspicious)=0.492
random-sign noise at the same eps flips it in 20% of 50 tries
```

The gradient points toward the "normal" region at the centre. A random
corner of the ε-box lands on the attack direction about 1 time in 4 because
there are only 2 features. With `d` features, the chance is `2^-d`. That is
why gradient-guided attacks dominate random noise on images and other
high-dimensional inputs (Phase 08, lesson 01: FGSM).

**Step 5: Poison a few labels.**

```bash
python3 code/main.py poison --flips 2
python3 code/main.py poison --flips 6
```

```text
flipped 2 of 60 training labels (suspicious -> normal): [23, 52]
target login (+1.000, +0.250): clean P(suspicious)=0.942 pred=1 | poisoned P(suspicious)=0.726 pred=1
test acc: clean 1.00 | poisoned 0.95
flipped 6 of 60 training labels (suspicious -> normal): [5, 23, 28, 44, 52, 56]
target login (+1.000, +0.250): clean P(suspicious)=0.942 pred=1 | poisoned P(suspicious)=0.161 pred=0
test acc: clean 1.00 | poisoned 0.90
```

Six labels (10% of the training set) clustered near one target are enough to
whitelist that login pattern. Test accuracy still looks healthy at 0.90, so
an aggregate metric would not raise an alarm. Phase 07 covers this attack in
depth.

**Step 6: Reproduce, then change one thing.**

```bash
python3 code/main.py train --seed 7 | tail -1
python3 code/main.py train --seed 7 | tail -1
python3 code/main.py train --seed 8 | tail -1
```

```text
weights sha256 dd0e1a9dd690b041
weights sha256 dd0e1a9dd690b041
weights sha256 0ffea531aaaf9e4b
```

The same seed, data, and code give identical weights. Changing the seed gives
a different model that also reaches 100% accuracy. Record the seed in every
finding.

**Step 7: Break the chain rule and see the gradient check catch it.** Drop
the `t²` from tanh's derivative:

```bash
sed -i.bak 's/(1.0 - t \* t) \* out.grad/(1.0 - t) * out.grad/' code/main.py
python3 code/main.py gradcheck
python3 -m unittest discover -s code/tests 2>&1 | grep -E "^(FAIL|Ran)"
mv code/main.py.bak code/main.py
```

```text
max relative error, backprop vs finite differences: 1.00e+00
FAIL: backprop is wrong
FAIL: test_backprop_matches_finite_differences (test_main.NeuralNetTest.test_backprop_matches_finite_differences)
FAIL: test_backward_accumulates_when_a_node_is_reused (test_main.NeuralNetTest.test_backward_accumulates_when_a_node_is_reused)
FAIL: test_few_flipped_labels_change_target_decision_stealthily (test_main.NeuralNetTest.test_few_flipped_labels_change_target_decision_stealthily)
FAIL: test_gradient_descent_lowers_loss_and_generalizes (test_main.NeuralNetTest.test_gradient_descent_lowers_loss_and_generalizes)
FAIL: test_input_gradient_flips_correct_prediction_better_than_noise (test_main.NeuralNetTest.test_input_gradient_flips_correct_prediction_better_than_noise)
FAIL: test_input_gradient_matches_finite_differences (test_main.NeuralNetTest.test_input_gradient_matches_finite_differences)
Ran 8 tests in 1.714s
```

The gradient check fails right away and points at the cause. One subtle
derivative bug quietly broke training, the attack, and the poisoning demo.
The determinism test still passes: a broken model is just as reproducible as
a correct one. Reproducibility is not correctness.

**Deliverable.** Submit the following:

- the Step 1 training log with its seed and weight hash;
- the learning-rate table with one sentence explaining the divergence;
- the gradient-check error;
- the attack output, with the smallest ε and the random-noise baseline;
- the poisoning result, with the number of flipped labels and the test accuracy before and after.

## Prove It

```bash
python3 -m unittest discover -s code/tests
```

The 8 tests prove the following:

- Gradients accumulate correctly when a node is reused.
- Backprop matches finite differences for every parameter and for the inputs.
- Training lowers the loss and generalizes to at least 90% test accuracy.
- Too high a learning rate diverges, and too low a rate stalls.
- The input gradient flips a correctly flagged suspicious login within ε ≤ 0.5, and does so more reliably than random noise.
- Six targeted label flips change the target decision while test accuracy stays at 85% or higher.
- The same seed reproduces the exact weights, and a different seed does not.

## Use It

- **PyTorch / JAX / TensorFlow** do exactly this with tensors instead of
  scalars. `loss.backward()` is `Value.backward()`, and `torch.optim.SGD`
  is the `p.data -= lr * p.grad` line. `x.requires_grad_(True)` followed by
  `x.grad` is `input_gradient()`, which is the whole basis of FGSM and PGD in
  libraries such as IBM ART, Foolbox, and TextAttack.
- **`torch.autograd.gradcheck`** is `gradient_check()`. Use it whenever you
  write a custom op or a custom loss. A wrong gradient trains silently into a
  worse model.
- **Frameworks hide the following:** vectorized and GPU kernels, minibatching,
  optimizers such as Adam that adapt the step size per parameter, mixed
  precision, and weight initialization schemes. None of them changes the
  security consequences shown here.
- **Determinism in production** takes more than a seed. You need
  `torch.manual_seed`, `torch.use_deterministic_algorithms(True)`, pinned
  library and CUDA versions, a fixed data order, and recorded dataset hashes.
  GPU reductions can be nondeterministic unless you configure them otherwise.
- **LLMs** are the same idea at scale: an MLP-heavy network trained by
  gradient descent on next-token loss. The evasion and poisoning ideas carry
  over directly to prompts, embeddings, and fine-tuning data.

## Exercises

1. Add a `relu` op to `Value` with its local gradient. Extend the gradient
   check to cover it, then compare its training curve with tanh.
2. Turn the one-step attack into PGD: take 10 small sign-gradient steps and
   clip to the ε-box after each one. Compare the smallest ε that flips the
   victim with FGSM's 0.45.
3. Add L2 weight decay (`loss + λ·Σw²`). Measure how it changes the FGSM ε
   needed and the number of label flips needed to silence the target.
4. Write a `--data-sha256` check that refuses to train if the training set
   hash differs from a recorded value. Show that it catches `poison --flips 6`.
5. Train with 5 different seeds. Report the spread of the minimal attack ε,
   showing why one seed's result is an anecdote and not a measurement.

## What This Does Not Protect

This is a teaching engine. It is scalar, slow, and runs on 100 toy points. It
has no minibatches, no regularization, and no defences. The attack is
white-box: it assumes access to the gradient. Phase 08 covers black-box
transfer and query attacks, robust training, and why ε in a feature space
rarely equals "imperceptible". The poisoning demo flips labels with full
knowledge of where the target sits. Phase 07 covers realistic poisoning and
backdoors, plus data provenance. Seed-level determinism does not prove that
the training data, dependencies, or model file are authentic. That is
model supply chain security (Phase 10). Nothing here monitors a deployed
model for drift or abuse (Phases 12 and 16).
