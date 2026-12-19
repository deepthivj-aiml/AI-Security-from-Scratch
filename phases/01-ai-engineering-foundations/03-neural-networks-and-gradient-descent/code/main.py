"""Neural networks and gradient descent from scratch, then three security consequences.

A scalar reverse-mode autograd engine (`Value`), a 2-layer MLP built on it, and
full-batch gradient descent on a toy "suspicious login" dataset. The same
machinery then shows that: (1) the backward pass also gives the gradient with
respect to the INPUT, which an attacker uses to flip a prediction; (2) a few
flipped training labels change what the model decides; (3) a fixed seed makes
the whole run reproducible, which security evidence needs.

Standard library only. Everything is deterministic.
"""
import argparse
import hashlib
import math
import random
import sys

N_TRAIN = 60
N_TEST = 40
DATA_SEED = 1
DEFAULTS = {"lr": 2.0, "epochs": 40, "seed": 7, "hidden": 6}


class Value:
    """One scalar in a computation graph. It remembers its parents and how to
    push its gradient back to them (the local chain-rule step)."""

    __slots__ = ("data", "grad", "parents", "op", "_backward")

    def __init__(self, data, parents=(), op=""):
        self.data = float(data)
        self.grad = 0.0
        self.parents = parents
        self.op = op
        self._backward = None

    def __repr__(self):
        return f"Value({self.data:.4f}, grad={self.grad:.4f})"

    def __add__(self, other):
        other = other if isinstance(other, Value) else Value(other)
        out = Value(self.data + other.data, (self, other), "+")

        def backward():
            self.grad += out.grad
            other.grad += out.grad

        out._backward = backward
        return out

    def __mul__(self, other):
        other = other if isinstance(other, Value) else Value(other)
        out = Value(self.data * other.data, (self, other), "*")

        def backward():
            self.grad += other.data * out.grad
            other.grad += self.data * out.grad

        out._backward = backward
        return out

    __radd__ = __add__
    __rmul__ = __mul__

    def __neg__(self):
        return self * -1.0

    def __sub__(self, other):
        return self + (-other if isinstance(other, Value) else Value(-other))

    def tanh(self):
        t = math.tanh(self.data)
        out = Value(t, (self,), "tanh")

        def backward():
            self.grad += (1.0 - t * t) * out.grad

        out._backward = backward
        return out

    def sigmoid(self):
        x = self.data
        s = 1.0 / (1.0 + math.exp(-x)) if x >= 0 else math.exp(x) / (1.0 + math.exp(x))
        out = Value(s, (self,), "sigmoid")

        def backward():
            self.grad += s * (1.0 - s) * out.grad

        out._backward = backward
        return out

    def log(self):
        x = max(self.data, 1e-12)
        out = Value(math.log(x), (self,), "log")

        def backward():
            self.grad += out.grad / x

        out._backward = backward
        return out

    def backward(self):
        """Reverse-mode autodiff: visit nodes in reverse topological order so each
        node's gradient is complete before it is pushed to its parents."""
        order, seen, stack = [], set(), [(self, False)]
        while stack:
            node, expanded = stack.pop()
            if expanded:
                order.append(node)
            elif node not in seen:
                seen.add(node)
                stack.append((node, True))
                stack.extend((p, False) for p in node.parents if p not in seen)
        self.grad = 1.0
        for node in reversed(order):
            if node._backward:
                node._backward()


class MLP:
    """2 inputs -> `hidden` tanh units -> 1 logit. P(suspicious) = sigmoid(logit)."""

    def __init__(self, n_in=2, hidden=8, seed=7):
        rng = random.Random(seed)
        self.w1 = [[Value(rng.uniform(-1, 1)) for _ in range(n_in)] for _ in range(hidden)]
        self.b1 = [Value(0.0) for _ in range(hidden)]
        self.w2 = [Value(rng.uniform(-1, 1) / math.sqrt(hidden)) for _ in range(hidden)]
        self.b2 = Value(0.0)

    def parameters(self):
        return [w for row in self.w1 for w in row] + self.b1 + self.w2 + [self.b2]

    def logit(self, x):
        hidden = [sum((w * xi for w, xi in zip(row, x)), b).tanh() for row, b in zip(self.w1, self.b1)]
        return sum((w * h for w, h in zip(self.w2, hidden)), self.b2)

    def prob(self, x):
        return self.logit(x).sigmoid().data

    def predict(self, x):
        return 1 if self.logit(x).data > 0 else 0


def example_loss(model, x, y):
    """Binary cross-entropy: -log P(correct label)."""
    z = model.logit(x)
    return -(z.sigmoid().log() if y == 1 else (-z).sigmoid().log())


def mean_loss(model, data):
    total = sum((example_loss(model, x, y) for x, y in data), Value(0.0))
    return total * (1.0 / len(data))


def make_logins(n, seed=DATA_SEED):
    """Toy login telemetry. x0 = deviation of login hour from the user's habit,
    x1 = deviation of location/travel speed. Normal logins (0) sit near the
    user's profile at the origin; suspicious logins (1) lie on a ring around it,
    so no straight line separates the classes and a hidden layer is needed."""
    rng = random.Random(seed)
    data = []
    for i in range(n):
        label = i % 2
        radius = rng.uniform(0.0, 0.55) if label == 0 else rng.uniform(0.85, 1.3)
        angle = rng.uniform(0, 2 * math.pi)
        data.append(((radius * math.cos(angle), radius * math.sin(angle)), label))
    rng.shuffle(data)
    return data


def split(seed=DATA_SEED):
    data = make_logins(N_TRAIN + N_TEST, seed)
    return data[:N_TRAIN], data[N_TRAIN:]


def accuracy(model, data):
    return sum(model.predict(x) == y for x, y in data) / len(data)


def train(model, data, lr, epochs):
    """Full-batch gradient descent. Returns the loss history (stops early if it explodes)."""
    params = model.parameters()
    history = []
    for _ in range(epochs):
        loss = mean_loss(model, data)
        history.append(loss.data)
        if not math.isfinite(loss.data) or loss.data > 50:
            break
        for p in params:
            p.grad = 0.0
        loss.backward()
        for p in params:
            p.data -= lr * p.grad
    return history


def train_model(lr=DEFAULTS["lr"], epochs=DEFAULTS["epochs"], seed=DEFAULTS["seed"],
                hidden=DEFAULTS["hidden"], data=None):
    model = MLP(hidden=hidden, seed=seed)
    history = train(model, data if data is not None else split()[0], lr, epochs)
    return model, history


def fingerprint(model):
    """SHA-256 of the weights: two runs are 'the same model' iff these match."""
    text = ",".join(f"{p.data:.12e}" for p in model.parameters())
    return hashlib.sha256(text.encode()).hexdigest()


def gradient_check(model, data, h=1e-5):
    """Compare backprop gradients with central finite differences
    (L(w+h) - L(w-h)) / 2h for every parameter. Returns the worst relative error."""
    params = model.parameters()
    for p in params:
        p.grad = 0.0
    mean_loss(model, data).backward()
    worst = 0.0
    for p in params:
        analytic, original = p.grad, p.data
        p.data = original + h
        up = mean_loss(model, data).data
        p.data = original - h
        down = mean_loss(model, data).data
        p.data = original
        numeric = (up - down) / (2 * h)
        worst = max(worst, abs(analytic - numeric) / max(1e-8, abs(analytic) + abs(numeric)))
    return worst


def input_gradient(model, x, y):
    """The same backward pass, but read the gradient on the INPUT nodes: how the
    loss changes if the attacker nudges each feature."""
    xs = [Value(v) for v in x]
    example_loss(model, xs, y).backward()
    return [v.grad for v in xs]


def sign(v):
    return (v > 0) - (v < 0)


def minimal_fgsm(model, x, y, step=0.01, max_eps=1.0):
    """FGSM direction x + eps*sign(dL/dx); scan eps upward until the prediction flips.
    Returns (eps, adversarial_x) or (None, None) if the budget is not enough."""
    direction = [sign(g) for g in input_gradient(model, x, y)]
    for k in range(1, int(round(max_eps / step)) + 1):
        eps = round(k * step, 6)
        adv = [xi + eps * d for xi, d in zip(x, direction)]
        if model.predict(adv) != y:
            return eps, adv
    return None, None


def random_flip_rate(model, x, y, eps, trials=50, seed=0):
    """Same L-infinity budget, random sign directions: how often does noise flip it?"""
    rng = random.Random(seed)
    flips = 0
    for _ in range(trials):
        adv = [xi + eps * rng.choice((-1, 1)) for xi in x]
        flips += model.predict(adv) != y
    return flips / trials


def pick_attack_target(model, test):
    """Default victim: the first test login that is truly suspicious and correctly flagged."""
    for i, (x, y) in enumerate(test):
        if y == 1 and model.predict(x) == 1:
            return i
    raise ValueError("no correctly classified suspicious login in the test set")


POISON_TARGET = (1.0, 0.25)


def poison_labels(data, flips, target=POISON_TARGET):
    """Targeted label flip: relabel the `flips` suspicious training logins nearest
    to `target` as normal. Returns (poisoned_data, flipped_indices)."""
    suspicious = [i for i, (_, y) in enumerate(data) if y == 1]
    suspicious.sort(key=lambda i: math.dist(data[i][0], target))
    chosen = set(suspicious[:flips])
    poisoned = [(x, 0 if i in chosen else y) for i, (x, y) in enumerate(data)]
    return poisoned, sorted(chosen)


def fmt(x):
    return "(" + ", ".join(f"{v:+.3f}" for v in x) + ")"


def report_training(model, history, train_set, test_set, every=10):
    for epoch in range(0, len(history), every):
        print(f"epoch {epoch:3d}  loss {history[epoch]:.4f}")
    print(f"final     loss {history[-1]:.4f}  (epochs run: {len(history)})")
    print(f"train acc {accuracy(model, train_set):.2f}  test acc {accuracy(model, test_set):.2f}")
    print(f"weights sha256 {fingerprint(model)[:16]}")


def cmd_train(args):
    train_set, test_set = split()
    model, history = train_model(args.lr, args.epochs, args.seed, args.hidden, train_set)
    report_training(model, history, train_set, test_set, every=max(1, args.epochs // 8))


def cmd_sweep(args):
    train_set, test_set = split()
    print("lr      first-loss  last-loss  test-acc  verdict")
    for lr in args.lrs:
        model, history = train_model(lr, args.epochs, args.seed, args.hidden, train_set)
        last = history[-1]
        if not math.isfinite(last) or last > history[0]:
            verdict = "DIVERGED"
        elif last > 0.9 * history[0]:
            verdict = "too slow"
        else:
            verdict = "learning"
        print(f"{lr:<7g} {history[0]:<11.4f} {last:<10.4f} {accuracy(model, test_set):<9.2f} {verdict}")


def cmd_gradcheck(args):
    train_set, _ = split()
    model = MLP(hidden=args.hidden, seed=args.seed)
    worst = gradient_check(model, train_set[:10])
    print(f"max relative error, backprop vs finite differences: {worst:.2e}")
    ok = worst < 1e-6
    print("OK: backprop matches" if ok else "FAIL: backprop is wrong")
    return 0 if ok else 1


def cmd_attack(args):
    train_set, test_set = split()
    model, _ = train_model(args.lr, args.epochs, args.seed, args.hidden, train_set)
    index = pick_attack_target(model, test_set) if args.index is None else args.index
    x, y = test_set[index]
    grad = input_gradient(model, x, y)
    print(f"victim test[{index}] x={fmt(x)} label={y} pred={model.predict(x)} P(suspicious)={model.prob(x):.3f}")
    print(f"dLoss/dInput = {fmt(grad)}  -> direction {[sign(g) for g in grad]}")
    eps, adv = minimal_fgsm(model, x, y)
    if eps is None:
        print("no flip within eps <= 1.0")
        return 1
    print(f"smallest FGSM eps that flips it: {eps}")
    print(f"adversarial x={fmt(adv)} pred={model.predict(adv)} P(suspicious)={model.prob(adv):.3f}")
    print(f"random-sign noise at the same eps flips it in {random_flip_rate(model, x, y, eps):.0%} of 50 tries")
    return 0


def cmd_poison(args):
    train_set, test_set = split()
    clean, _ = train_model(args.lr, args.epochs, args.seed, args.hidden, train_set)
    poisoned_set, flipped = poison_labels(train_set, args.flips)
    dirty, _ = train_model(args.lr, args.epochs, args.seed, args.hidden, poisoned_set)
    t = POISON_TARGET
    print(f"flipped {len(flipped)} of {len(train_set)} training labels (suspicious -> normal): {flipped}")
    print(f"target login {fmt(t)}: clean P(suspicious)={clean.prob(t):.3f} pred={clean.predict(t)}"
          f" | poisoned P(suspicious)={dirty.prob(t):.3f} pred={dirty.predict(t)}")
    print(f"test acc: clean {accuracy(clean, test_set):.2f} | poisoned {accuracy(dirty, test_set):.2f}")


def demo():
    train_set, test_set = split()
    print(f"== 1. Train a 2-{DEFAULTS['hidden']}-1 MLP on {len(train_set)} logins (lr={DEFAULTS['lr']}) ==")
    model, history = train_model(data=train_set)
    report_training(model, history, train_set, test_set, every=20)
    print("\n== 2. Gradient check: backprop vs finite differences ==")
    print(f"max relative error {gradient_check(MLP(seed=DEFAULTS['seed']), train_set[:10]):.2e}")
    print("\n== 3. Input gradient -> evasion (FGSM preview, Phase 08) ==")
    index = pick_attack_target(model, test_set)
    x, y = test_set[index]
    eps, adv = minimal_fgsm(model, x, y)
    print(f"suspicious login {fmt(x)} P={model.prob(x):.3f} -> {fmt(adv)} P={model.prob(adv):.3f} at eps={eps}")
    print("\n== 4. Training data controls behaviour (poisoning preview, Phase 07) ==")
    poisoned_set, flipped = poison_labels(train_set, 6)
    dirty, _ = train_model(data=poisoned_set)
    print(f"{len(flipped)} labels flipped; target {fmt(POISON_TARGET)} pred clean={model.predict(POISON_TARGET)}"
          f" poisoned={dirty.predict(POISON_TARGET)}")
    print("\n== 5. Determinism ==")
    again, _ = train_model(data=train_set)
    print(f"seed 7 twice: {fingerprint(model)[:16]} == {fingerprint(again)[:16]}")
    print("\nTry: python3 code/main.py --help")


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = parser.add_subparsers(dest="command")

    def add(name, help_text):
        p = sub.add_parser(name, help=help_text)
        for key in ("lr", "epochs", "seed", "hidden"):
            p.add_argument(f"--{key}", type=type(DEFAULTS[key]), default=DEFAULTS[key])
        return p

    add("train", "train and report loss / accuracy / weight hash")
    add("sweep", "compare learning rates").add_argument("--lrs", type=float, nargs="+", default=[0.05, 0.5, 2.0, 20.0])
    add("gradcheck", "verify backprop with finite differences")
    add("attack", "flip a correct prediction with the input gradient").add_argument("--index", type=int)
    add("poison", "flip training labels and retrain").add_argument("--flips", type=int, default=6)
    args = parser.parse_args(argv)
    handlers = {"train": cmd_train, "sweep": cmd_sweep, "gradcheck": cmd_gradcheck,
                "attack": cmd_attack, "poison": cmd_poison}
    if args.command is None:
        demo()
        return 0
    return handlers[args.command](args) or 0


if __name__ == "__main__":
    sys.exit(main())
