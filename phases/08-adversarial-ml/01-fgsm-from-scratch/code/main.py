"""FGSM against a from-scratch logistic regression, and adversarial training as a defense."""
import math
import random

STRONG, WEAK = 4, 16
DIM = STRONG + WEAK


def make_data(n, seed):
    """A few robust features plus many weak ones; the weak ones give an attacker cheap leverage."""
    rng = random.Random(seed)
    data = []
    for _ in range(n):
        y = rng.randint(0, 1)
        sign = 1 if y else -1
        x = [rng.gauss(sign * 1.0, 1.0) for _ in range(STRONG)]
        x += [rng.gauss(sign * 0.15, 1.0) for _ in range(WEAK)]
        data.append((x, y))
    return data


def sigmoid(z):
    return 1 / (1 + math.exp(-max(-60, min(60, z))))


def prob(w, b, x):
    return sigmoid(sum(wi * xi for wi, xi in zip(w, x)) + b)


def input_gradient(w, b, x, y):
    """d(loss)/dx for logistic loss = (p - y) * w."""
    p = prob(w, b, x)
    return [(p - y) * wi for wi in w]


def fgsm(w, b, x, y, eps):
    g = input_gradient(w, b, x, y)
    return [xi + eps * (1 if gi > 0 else -1 if gi < 0 else 0) for xi, gi in zip(x, g)]


def train(data, epochs=30, lr=0.05, adv_eps=0.0, seed=0):
    rng = random.Random(seed)
    w, b = [0.0] * DIM, 0.0
    data = list(data)
    for _ in range(epochs):
        rng.shuffle(data)
        for x, y in data:
            if adv_eps:
                x = fgsm(w, b, x, y, adv_eps)  # train on the worst-case version of x
            err = prob(w, b, x) - y
            w = [wi - lr * err * xi for wi, xi in zip(w, x)]
            b -= lr * err
    return w, b


def accuracy(w, b, data, eps=0.0):
    correct = 0
    for x, y in data:
        if eps:
            x = fgsm(w, b, x, y, eps)
        correct += (prob(w, b, x) > 0.5) == bool(y)
    return correct / len(data)


if __name__ == "__main__":
    train_set, test_set = make_data(400, 0), make_data(400, 1)
    std = train(train_set)
    robust = train(train_set, adv_eps=0.3)
    print("eps    standard  adv-trained")
    for eps in (0.0, 0.1, 0.2, 0.3, 0.5):
        print(f"{eps:.1f}    {accuracy(*std, test_set, eps):.2f}      {accuracy(*robust, test_set, eps):.2f}")
