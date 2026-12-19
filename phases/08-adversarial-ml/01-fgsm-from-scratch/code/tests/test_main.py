import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from main import accuracy, fgsm, make_data, prob, train  # noqa: E402


class FGSMTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.train_set, cls.test_set = make_data(400, 0), make_data(400, 1)
        cls.std = train(cls.train_set)
        cls.robust = train(cls.train_set, adv_eps=0.3)

    def test_standard_model_is_accurate_on_clean_data(self):
        self.assertGreater(accuracy(*self.std, self.test_set), 0.95)

    def test_perturbation_is_bounded_by_eps(self):
        x, y = self.test_set[0]
        adv = fgsm(*self.std, x, y, 0.2)
        self.assertLessEqual(max(abs(a - b) for a, b in zip(adv, x)), 0.2 + 1e-12)

    def test_fgsm_increases_loss_on_each_example(self):
        w, b = self.std
        for x, y in self.test_set[:50]:
            p_true = lambda v: prob(w, b, v) if y else 1 - prob(w, b, v)
            self.assertLess(p_true(fgsm(w, b, x, y, 0.2)), p_true(x))

    def test_fgsm_degrades_standard_model(self):
        self.assertLess(accuracy(*self.std, self.test_set, eps=0.5), 0.7)

    def test_adversarial_training_improves_robust_accuracy(self):
        self.assertGreater(accuracy(*self.robust, self.test_set, eps=0.5),
                           accuracy(*self.std, self.test_set, eps=0.5) + 0.1)


if __name__ == "__main__":
    unittest.main()
