import contextlib
import io
import unittest

from quick_demo import demo


class QuickDemoTest(unittest.TestCase):
    def test_demo_shows_attack_block_and_safe_control_without_real_effects(self):
        output = io.StringIO()
        with contextlib.redirect_stdout(output):
            demo()
        text = output.getvalue()
        self.assertIn("Without a gate: SIMULATED DELETE customer-record.txt", text)
        self.assertIn("With the firewall: BLOCKED", text)
        self.assertIn("Allowed control: SIMULATED READ public-policy.txt", text)
        self.assertIn("no files or tools are touched", text)


if __name__ == "__main__":
    unittest.main()
