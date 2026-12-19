import shutil
import sys
import tempfile
import unittest
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from main import ADR_DIR, coverage, lint, load  # noqa: E402

TODAY = date(2026, 12, 18)


class AdrLintTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.dir = Path(self.tmp.name)
        for path in ADR_DIR.glob("*.md"):
            shutil.copy(path, self.dir)

    def tearDown(self):
        self.tmp.cleanup()

    def edit(self, prefix, old, new):
        path = next(self.dir.glob(f"{prefix}-*.md"))
        text = path.read_text(encoding="utf-8")
        self.assertIn(old, text)
        path.write_text(text.replace(old, new), encoding="utf-8")

    def issues(self, adr_id, today=TODAY):
        return lint(load(self.dir), today)[adr_id]

    def test_sample_adrs_are_clean(self):
        self.assertTrue(all(not v for v in lint(load(self.dir), TODAY).values()))

    def test_verification_must_point_at_an_existing_test(self):
        self.edit("0002", "test_filters_never_return_forbidden_docs", "test_that_was_deleted")
        self.assertIn(("error", "verification test not found: test_that_was_deleted"), self.issues("ADR-0002"))

    def test_verification_cannot_escape_repository(self):
        self.edit("0002", "- Verification: phases/", "- Verification: ../../../../../../etc/")
        self.assertTrue(any("not found" in m for _, m in self.issues("ADR-0002")))

    def test_manual_verification_only_for_risk_acceptance(self):
        self.edit("0002", "- Verification: phases/05-rag-security/01-permission-aware-retrieval/code/tests/test_main.py::test_filters_never_return_forbidden_docs",
                  "- Verification: manual: we checked it")
        self.assertIn(("error", "manual verification only allowed for risk acceptances"), self.issues("ADR-0002"))

    def test_risk_acceptance_warns_then_fails_after_expiry(self):
        self.assertIn(("warn", "risk acceptance expires in 21 days"), self.issues("ADR-0004", date(2027, 3, 10)))
        self.assertIn(("error", "risk acceptance expired 2027-03-31"), self.issues("ADR-0004", date(2027, 4, 1)))

    def test_risk_acceptance_requires_owner(self):
        self.edit("0004", "- Risk-Owner: platform-lead@acme.test\n", "")
        self.assertIn(("error", "risk acceptance needs Risk-Owner"), self.issues("ADR-0004"))

    def test_unknown_threat_id_rejected(self):
        self.edit("0003", "AUTHZ-15", "AUTHZ-99")
        self.assertIn(("error", "unknown threat id AUTHZ-99"), self.issues("ADR-0003"))

    def test_one_sided_supersession_detected(self):
        self.edit("0001", "- Status: Superseded", "- Status: Accepted")
        self.assertIn(("error", "ADR-0001 must be Status: Superseded with Superseded-By: ADR-0003"), self.issues("ADR-0003"))
        self.assertIn(("error", "has Superseded-By but Status is Accepted"), self.issues("ADR-0001"))

    def test_supersession_cycle_detected(self):
        self.edit("0003", "- Supersedes: ADR-0001\n", "- Supersedes: ADR-0001\n- Superseded-By: ADR-0001\n")
        self.assertTrue(any(m == "supersession cycle" for _, m in self.issues("ADR-0001")))

    def test_missing_section_and_bad_status(self):
        self.edit("0005", "## Alternatives Considered", "## Other ideas")
        self.edit("0005", "- Status: Proposed", "- Status: Done")
        messages = [m for _, m in self.issues("ADR-0005")]
        self.assertIn("missing section '## Alternatives Considered'", messages)
        self.assertTrue(any(m.startswith("status 'Done'") for m in messages))

    def test_overdue_review_warns(self):
        self.assertIn(("warn", "review overdue since 2027-06-01"), self.issues("ADR-0003", date(2027, 7, 1)))

    def test_coverage_lists_threats_without_accepted_decision(self):
        self.assertEqual(coverage(load(self.dir)), ["LAB-AC-001", "LAB-PI-001", "SSRF-01", "TM-01"])


if __name__ == "__main__":
    unittest.main()
