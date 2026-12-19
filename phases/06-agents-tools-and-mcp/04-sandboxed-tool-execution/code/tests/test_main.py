import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from main import SandboxPolicy, plan  # noqa: E402


class SandboxPlanTest(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name).resolve()
        self.policy = SandboxPolicy(self.root, frozenset({"python3", "git"}))

    def tearDown(self):
        self.temp.cleanup()

    def test_exact_plan_is_bounded_and_shell_free(self):
        result = plan(self.policy, "python3", ["-c", "print('x')"], timeout=3)
        self.assertEqual(result.argv[0], "python3")
        self.assertEqual(result.timeout, 3)
        self.assertFalse(result.network)

    def test_shell_and_unallowlisted_program_denied(self):
        for program in ("sh", "bash", "rm"):
            with self.subTest(program=program), self.assertRaises(PermissionError):
                plan(self.policy, program, [])

    def test_path_traversal_and_absolute_escape_denied(self):
        for cwd in ("../outside", Path("/tmp")):
            with self.subTest(cwd=cwd), self.assertRaisesRegex(ValueError, "escapes"):
                plan(self.policy, "git", ["status"], cwd=cwd)

    def test_symlink_escape_denied(self):
        outside = self.root.parent / "outside-sandbox"
        link = self.root / "link"
        try:
            link.symlink_to(outside, target_is_directory=True)
            with self.assertRaisesRegex(ValueError, "escapes"):
                plan(self.policy, "git", ["status"], cwd="link")
        finally:
            if link.is_symlink():
                link.unlink()

    def test_limits_and_nul_rejected(self):
        with self.assertRaises(ValueError):
            plan(self.policy, "git", ["x"] * 9)
        with self.assertRaises(ValueError):
            plan(self.policy, "git", ["x" * 1025])
        with self.assertRaises(ValueError):
            plan(self.policy, "git", ["x\0y"])
        with self.assertRaises(ValueError):
            plan(self.policy, "git", [], timeout=16)

    def test_environment_is_an_exact_allowlist_not_host_environment(self):
        result = plan(self.policy, "git", [], env={"CI": "1"})
        self.assertEqual(result.env, {"CI": "1"})
        with self.assertRaises(ValueError):
            plan(self.policy, "git", [], env={"TOKEN=secret": "x"})


if __name__ == "__main__":
    unittest.main()
