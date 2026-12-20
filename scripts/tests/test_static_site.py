import json
from pathlib import Path
import tempfile
import unittest

from build_static_site import build
from course_pages import SPOTLIGHTING, SPOTLIGHTING_SCENARIOS


class StaticSiteTest(unittest.TestCase):
    def test_build_exports_lesson_routes_assets_and_fixed_playgrounds(self):
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory)
            routes = build(output, "/course", "https://owner.github.io")
            self.assertGreater(routes, 30)
            home = (output / "index.html").read_text(encoding="utf-8")
            self.assertIn('href="/course/course.css"', home)
            self.assertIn('href="/course/catalog"', home)
            self.assertIn("The prompt is not the permission.", home)
            self.assertIn('id="challenge-form"', home)
            self.assertTrue((output / "learn/prompt-injection/quarantine-llm-and-capability-separation/index.html").is_file())
            self.assertTrue((output / "learn/prompt-injection/prompt-injection-red-team-corpus/index.html").is_file())
            self.assertTrue((output / "learn/agents-tools-and-mcp/audit-evidence-for-tool-actions/index.html").is_file())
            self.assertTrue((output / "learn/prompt-injection/direct-injection-across-turns/index.html").is_file())
            self.assertTrue((output / "learn/prompt-injection/indirect-injection-through-documents-and-tool-results/index.html").is_file())
            self.assertTrue((output / "learn/guardrails-and-monitoring/input-output-guardrail-pipelines/index.html").is_file())
            checks = (output / "checks/index.html").read_text(encoding="utf-8")
            self.assertIn("cannot execute repository code", checks)
            self.assertTrue((output / ".nojekyll").is_file())
            playgrounds = json.loads((output / "playgrounds.json").read_text(encoding="utf-8"))
            self.assertIn("other-tenant", playgrounds["/course/learn/security-foundations/authorization-models-for-ai-workflows"])
            self.assertIn("blocked", playgrounds["/course/learn/security-foundations/authorization-models-for-ai-workflows"]["other-tenant"])
            self.assertIn('action="/course/learn/security-foundations/authorization-models-for-ai-workflows', playgrounds["/course/learn/security-foundations/authorization-models-for-ai-workflows"]["other-tenant"])
            guardrails = playgrounds["/course/learn/guardrails-and-monitoring/input-output-guardrail-pipelines"]
            self.assertIn("normal", guardrails)
            self.assertIn("sensitive-output", guardrails)
            indirect = playgrounds["/course/learn/prompt-injection/indirect-injection-through-documents-and-tool-results"]
            self.assertIn("poisoned-document", indirect)
            self.assertIn("poisoned-tool-result", indirect)
            self.assertIn("Task-scoped registry", indirect["poisoned-tool-result"])
            spotlighting = playgrounds[f"/course{SPOTLIGHTING.url}"]
            self.assertEqual(set(spotlighting), set(SPOTLIGHTING_SCENARIOS))
            self.assertIn(f'action="/course{SPOTLIGHTING.url}#playground"', spotlighting["unicode"])
            self.assertIn(r"Caf\u00e9", spotlighting["unicode"])
            static_index = json.loads((output / "api/lessons.json").read_text(encoding="utf-8"))
            self.assertTrue(all(record["url"].startswith("/course/") for record in static_index))
            self.assertIn("https://owner.github.io/course/learn/", (output / "llms-full.txt").read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
