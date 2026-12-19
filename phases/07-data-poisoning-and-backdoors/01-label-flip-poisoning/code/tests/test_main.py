import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from main import experiment  # noqa: E402


class PoisoningTest(unittest.TestCase):
    def test_clean_model_is_accurate(self):
        self.assertGreater(experiment(0)["clean/mean"], 0.95)

    def test_poison_degrades_mean_model(self):
        r = experiment(60)
        self.assertLess(r["poisoned/mean"], r["clean/mean"] - 0.05)

    def test_median_resists_minority_poison(self):
        r = experiment(60)
        self.assertGreater(r["poisoned/median"], r["poisoned/mean"])

    def test_median_preserves_clean_accuracy(self):
        self.assertGreater(experiment(0)["poisoned/median"], 0.95)

    def test_median_breaks_when_poison_is_majority(self):
        r = experiment(150)  # 150 poison vs 100 genuine class-0 points
        self.assertLess(r["poisoned/median"], 0.6)


if __name__ == "__main__":
    unittest.main()
