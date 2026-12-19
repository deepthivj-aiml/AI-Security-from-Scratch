import math
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from main import (  # noqa: E402
    MLP, POISON_TARGET, Value, accuracy, example_loss, fingerprint, gradient_check, input_gradient,
    minimal_fgsm, pick_attack_target, poison_labels, random_flip_rate, split, train_model,
)


class NeuralNetTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.train_set, cls.test_set = split()
        cls.model, cls.history = train_model(data=cls.train_set)

    def test_backward_accumulates_when_a_node_is_reused(self):
        x = Value(3.0)
        y = x * x + x.tanh()
        y.backward()
        self.assertAlmostEqual(x.grad, 2 * 3.0 + (1 - math.tanh(3.0) ** 2), places=12)

    def test_backprop_matches_finite_differences(self):
        self.assertLess(gradient_check(MLP(seed=3), self.train_set[:10]), 1e-6)

    def test_input_gradient_matches_finite_differences(self):
        x, y = self.test_set[0]
        analytic = input_gradient(self.model, x, y)
        h = 1e-5
        for i in range(2):
            up, down = list(x), list(x)
            up[i] += h
            down[i] -= h
            numeric = (example_loss(self.model, up, y).data - example_loss(self.model, down, y).data) / (2 * h)
            self.assertAlmostEqual(analytic[i], numeric, places=6)

    def test_gradient_descent_lowers_loss_and_generalizes(self):
        self.assertLess(self.history[-1], 0.5 * self.history[0])
        self.assertGreaterEqual(accuracy(self.model, self.test_set), 0.9)

    def test_learning_rate_too_high_diverges_too_low_stalls(self):
        _, high = train_model(lr=20.0, data=self.train_set)
        _, low = train_model(lr=0.05, data=self.train_set)
        self.assertGreater(high[-1], high[0])
        self.assertGreater(low[-1], 0.9 * low[0])

    def test_input_gradient_flips_correct_prediction_better_than_noise(self):
        index = pick_attack_target(self.model, self.test_set)
        x, y = self.test_set[index]
        self.assertEqual((y, self.model.predict(x)), (1, 1))
        eps, adv = minimal_fgsm(self.model, x, y)
        self.assertIsNotNone(eps)
        self.assertLessEqual(eps, 0.5)
        self.assertEqual(self.model.predict(adv), 0)
        self.assertLessEqual(max(abs(a - b) for a, b in zip(adv, x)), eps + 1e-9)
        self.assertLess(random_flip_rate(self.model, x, y, eps), 0.5)

    def test_few_flipped_labels_change_target_decision_stealthily(self):
        poisoned, flipped = poison_labels(self.train_set, 6)
        self.assertEqual(len(flipped), 6)
        dirty, _ = train_model(data=poisoned)
        self.assertEqual(self.model.predict(POISON_TARGET), 1)
        self.assertEqual(dirty.predict(POISON_TARGET), 0)
        self.assertGreaterEqual(accuracy(dirty, self.test_set), 0.85)

    def test_same_seed_same_weights_different_seed_different(self):
        again, _ = train_model(data=self.train_set)
        other, _ = train_model(seed=8, data=self.train_set)
        self.assertEqual(fingerprint(self.model), fingerprint(again))
        self.assertNotEqual(fingerprint(self.model), fingerprint(other))
        self.assertEqual(split(), (self.train_set, self.test_set))


if __name__ == "__main__":
    unittest.main()
