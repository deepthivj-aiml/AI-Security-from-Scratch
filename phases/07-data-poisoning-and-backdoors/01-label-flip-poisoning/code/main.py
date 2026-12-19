"""Poison a nearest-centroid classifier by injecting mislabeled points, then defend with robust statistics."""
import random
import statistics


def make_data(n, seed):
    rng = random.Random(seed)
    data = [((rng.gauss(-2, 1), rng.gauss(0, 1)), 0) for _ in range(n)]
    data += [((rng.gauss(2, 1), rng.gauss(0, 1)), 1) for _ in range(n)]
    return data


def poison(n, seed, at=(4.0, 0.0)):
    """Attacker-contributed samples: they sit deep in class-1 territory but are labeled 0."""
    rng = random.Random(seed)
    return [((at[0] + rng.gauss(0, 0.3), at[1] + rng.gauss(0, 0.3)), 0) for _ in range(n)]


def mean_center(points):
    return tuple(statistics.fmean(p[i] for p in points) for i in range(2))


def median_center(points):
    return tuple(statistics.median(p[i] for p in points) for i in range(2))


def train(data, center=mean_center):
    return {label: center([x for x, y in data if y == label]) for label in (0, 1)}


def predict(model, x):
    return min(model, key=lambda c: (x[0] - model[c][0]) ** 2 + (x[1] - model[c][1]) ** 2)


def accuracy(model, data):
    return sum(predict(model, x) == y for x, y in data) / len(data)


def experiment(n_poison=60, seed=0):
    train_set, test_set = make_data(100, seed), make_data(200, seed + 1)
    poisoned = train_set + poison(n_poison, seed + 2)
    return {
        "clean/mean": accuracy(train(train_set), test_set),
        "poisoned/mean": accuracy(train(poisoned), test_set),
        "poisoned/median": accuracy(train(poisoned, median_center), test_set),
    }


if __name__ == "__main__":
    for n in (0, 30, 60, 100, 150):
        r = experiment(n)
        print(f"poison={n:3}  " + "  ".join(f"{k}={v:.2f}" for k, v in r.items()))
