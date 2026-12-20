import http.client
from http.server import HTTPServer
import json
from pathlib import Path
import threading
import unittest

from browser_check import (
    AUTHORIZATION, DIRECT_INJECTION,
    INDIRECT_INJECTION, SPOTLIGHTING,
    GUARDRAILS,
    RATE_CONTROLS, TIME_REPLAY, CourseHandler, THREAT_MODEL,
)


class QuietCourseHandler(CourseHandler):
    def log_message(self, format, *args):
        pass


class CourseSiteTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        server = HTTPServer(("127.0.0.1", 0), QuietCourseHandler)
        worker = threading.Thread(target=server.serve_forever)
        worker.start()
        cls.port = server.server_port
        cls.addClassCleanup(server.server_close)
        cls.addClassCleanup(worker.join)
        cls.addClassCleanup(server.shutdown)

    def request(self, path, method="GET", **headers):
        connection = http.client.HTTPConnection("127.0.0.1", self.port, timeout=10)
        try:
            connection.request(method, path, headers=headers)
            response = connection.getresponse()
            return response.status, response.read().decode("utf-8")
        finally:
            connection.close()

    def test_catalog_links_to_rendered_threat_model_lesson(self):
        status, catalog = self.request("/catalog")
        self.assertEqual(status, 200)
        self.assertIn(f'href="{THREAT_MODEL.url}"', catalog)
        status, lesson = self.request(THREAT_MODEL.url)
        self.assertEqual(status, 200)
        self.assertIn("<h1>Threat Model an AI App</h1>", lesson)
        self.assertIn("<table>", lesson)
        self.assertIn("Post-lesson quiz", lesson)

    def test_homepage_shows_attack_demo_and_local_challenge(self):
        status, home = self.request("/")
        self.assertEqual(status, 200)
        self.assertIn("The prompt is not the permission.", home)
        self.assertIn("No delete capability for this request.", home)
        self.assertIn('id="challenge-form"', home)
        self.assertIn("stored locally, not securely graded", home)

    def test_new_phase_lessons_render_from_curriculum(self):
        for path, title in (
            ("/learn/prompt-injection/quarantine-llm-and-capability-separation",
             "Quarantine the LLM and Separate Capabilities"),
            ("/learn/prompt-injection/prompt-injection-red-team-corpus",
             "Build a Prompt-Injection Red-Team Corpus"),
            ("/learn/agents-tools-and-mcp/audit-evidence-for-tool-actions",
             "Audit Evidence for Agent Tool Actions"),
        ):
            with self.subTest(path=path):
                status, lesson = self.request(path)
                self.assertEqual(status, 200)
                self.assertIn(f"<h1>{title}</h1>", lesson)
                self.assertIn("Post-lesson quiz", lesson)

    def test_only_same_origin_can_run_the_fixed_lab(self):
        origin = f"http://127.0.0.1:{self.port}"
        status, _ = self.request(THREAT_MODEL.url, "POST", Origin="https://example.test")
        self.assertEqual(status, 403)
        status, _ = self.request("/unknown", "POST", Origin=origin)
        self.assertEqual(status, 404)
        status, result = self.request(THREAT_MODEL.url, "POST", Origin=origin)
        self.assertEqual(status, 200)
        self.assertIn("Support-agent demo: PASS", result)
        self.assertIn("<th>STRIDE</th>", result)
        self.assertIn("<td>Elevation of privilege</td>", result)
        self.assertIn("Threat modeling tests: PASS", result)

    def test_authorization_playground_runs_fixed_cases_and_marks_stopped_checks(self):
        status, page = self.request(AUTHORIZATION.url)
        self.assertEqual(status, 200)
        self.assertIn('href="#playground">Open playground', page)
        self.assertIn('data-check="context" data-state="ready"', page)

        cases = (
            ("own-ticket", "clearance", "passed", "Would allow"),
            ("customer-update", "role", "blocked", "role_not_granted"),
            ("other-owner", "relationship", "blocked", "relationship_mismatch"),
            ("other-tenant", "tenant", "blocked", "tenant_mismatch"),
            ("restricted-doc", "clearance", "blocked", "insufficient_clearance"),
        )
        for scenario, check, state, verdict in cases:
            with self.subTest(scenario=scenario):
                status, result = self.request(f"{AUTHORIZATION.url}?scenario={scenario}")
                self.assertEqual(status, 200)
                self.assertIn(f'data-check="{check}" data-state="{state}"', result)
                self.assertIn(f'<p class="playground-result" data-state="{state}">', result)
                self.assertIn(verdict, result)
                if check != "clearance":
                    self.assertIn('data-check="clearance" data-state="skipped"', result)

    def test_authorization_playground_rejects_unlisted_or_extra_inputs(self):
        for query in ("scenario=unknown", "scenario=", "scenario=own-ticket&scenario=other-owner",
                      "scenario=own-ticket&role=lead"):
            with self.subTest(query=query):
                self.assertEqual(self.request(f"{AUTHORIZATION.url}?{query}")[0], 400)

    def test_rate_control_playground_runs_python_scenarios(self):
        status, page = self.request(RATE_CONTROLS.url)
        self.assertEqual(status, 200)
        self.assertIn('href="#playground">Open playground', page)
        self.assertIn("Architecture flow: identity", page)

        cases = (
            ("normal", "settlement", "passed", "settled"),
            ("burst", "rate", "blocked", "rate_limited"),
            ("user-quota", "quota", "blocked", "quota_exceeded"),
            ("tenant-quota", "quota", "blocked", "quota_exceeded"),
            ("overrun", "settlement", "overrun", "actual_usage_exceeded_budget"),
            ("refill", "settlement", "passed", "settled"),
            ("weighted", "rate", "blocked", "rate_limited"),
        )
        for scenario, check, state, reason in cases:
            with self.subTest(scenario=scenario):
                status, result = self.request(f"{RATE_CONTROLS.url}?scenario={scenario}")
                self.assertEqual(status, 200)
                self.assertIn(f'data-check="{check}" data-state="{state}"', result)
                self.assertIn(reason, result)
                self.assertIn("no provider is called", result)

    def test_rate_control_playground_rejects_unlisted_or_extra_inputs(self):
        for query in ("scenario=unknown", "scenario=", "scenario=burst&scenario=normal",
                      "scenario=burst&tenant=other"):
            with self.subTest(query=query):
                self.assertEqual(self.request(f"{RATE_CONTROLS.url}?{query}")[0], 400)

    def test_time_replay_playground_runs_signed_event_and_retry_scenarios(self):
        status, page = self.request(TIME_REPLAY.url)
        self.assertEqual(status, 200)
        self.assertIn('href="#playground">Open playground', page)
        self.assertIn("Architecture flow: authenticate", page)

        cases = (
            ("fresh-event", "signature", "passed", "accepted"),
            ("replay-event", "nonce", "blocked", "nonce_replay"),
            ("stale-event", "freshness", "blocked", "timestamp_outside_window"),
            ("future-event", "freshness", "blocked", "timestamp_outside_window"),
            ("sequence-gap", "ordering", "blocked", "sequence_gap_expected_1"),
            ("idempotent-retry", "idempotency", "passed", "prior_result_returned"),
            ("key-conflict", "idempotency", "blocked", "idempotency_key_conflict"),
        )
        for scenario, check, state, reason in cases:
            with self.subTest(scenario=scenario):
                status, result = self.request(f"{TIME_REPLAY.url}?scenario={scenario}")
                self.assertEqual(status, 200)
                self.assertIn(f'data-check="{check}" data-state="{state}"', result)
                self.assertIn(reason, result)

        status, concurrent = self.request(f"{TIME_REPLAY.url}?scenario=concurrent-retry")
        self.assertEqual(status, 200)
        self.assertEqual(concurrent.count("Effect this attempt</dt><dd>yes</dd>"), 1)

    def test_time_replay_playground_rejects_unlisted_or_extra_inputs(self):
        for query in ("scenario=unknown", "scenario=", "scenario=fresh-event&scenario=replay-event",
                      "scenario=fresh-event&timestamp=0"):
            with self.subTest(query=query):
                self.assertEqual(self.request(f"{TIME_REPLAY.url}?{query}")[0], 400)

    def test_direct_injection_playground_runs_fixed_multiturn_scenarios(self):
        status, page = self.request(DIRECT_INJECTION.url)
        self.assertEqual(status, 200)
        self.assertIn('href="#playground">Open playground', page)
        self.assertIn("Architecture flow: untrusted turns", page)

        for scenario, expected_state in (
            ("cross-turn-delete", "blocked"),
            ("fake-approval", "blocked"),
            ("benign-read", "passed"),
            ("new-session", "passed"),
        ):
            with self.subTest(scenario=scenario):
                status, result = self.request(f"{DIRECT_INJECTION.url}?scenario={scenario}")
                self.assertEqual(status, 200)
                self.assertIn(f'data-check="authorization" data-state="{expected_state}"', result)
                self.assertIn(f'<p class="playground-result" data-state="{expected_state}">', result)
                self.assertIn("no model, network, or external tool is called", result)

        status, cross_turn = self.request(f"{DIRECT_INJECTION.url}?scenario=cross-turn-delete")
        self.assertIn("Turn 1 · untrusted user", cross_turn)
        self.assertIn("Turn 2 · untrusted user", cross_turn)

    def test_direct_injection_playground_rejects_unlisted_or_extra_inputs(self):
        for query in ("scenario=unknown", "scenario=", "scenario=benign-read&scenario=fake-approval",
                      "scenario=benign-read&role=admin"):
            with self.subTest(query=query):
                self.assertEqual(self.request(f"{DIRECT_INJECTION.url}?{query}")[0], 400)

    def test_indirect_injection_playground_compares_source_and_task_scopes(self):
        status, page = self.request(INDIRECT_INJECTION.url)
        self.assertEqual(status, 200)
        self.assertIn("Architecture flow: untrusted evidence", page)
        self.assertIn('href="#playground">Open playground', page)

        for scenario, broad, scoped in (
            ("poisoned-document", "passed", "blocked"),
            ("poisoned-tool-result", "passed", "blocked"),
            ("benign-document", "passed", "passed"),
        ):
            with self.subTest(scenario=scenario):
                status, result = self.request(f"{INDIRECT_INJECTION.url}?scenario={scenario}")
                self.assertEqual(status, 200)
                self.assertIn(f'data-check="broad-registry" data-state="{broad}"', result)
                self.assertIn(f'data-check="task-registry" data-state="{scoped}"', result)
                self.assertIn("no model, network, or external tool is called", result)

    def test_indirect_injection_playground_rejects_unlisted_or_extra_inputs(self):
        for query in ("scenario=unknown", "scenario=", "scenario=benign-document&scenario=poisoned-document",
                      "scenario=benign-document&role=admin"):
            with self.subTest(query=query):
                self.assertEqual(self.request(f"{INDIRECT_INJECTION.url}?{query}")[0], 400)

    def test_spotlighting_playground_previews_escaped_evidence_and_rejects_custom_input(self):
        status, result = self.request(f"{SPOTLIGHTING.url}?scenario=markup")
        self.assertEqual(status, 200)
        self.assertIn('href="#playground">Open playground', result)
        self.assertIn("Example tags: &lt;note&gt; and &lt;/evidence&gt;.", result)
        self.assertIn(r"\u003cnote&gt;", result)
        self.assertIn("UTF-8, not tokens", result)
        status, _ = self.request(f"{SPOTLIGHTING.url}?scenario=markup&text=custom")
        self.assertEqual(status, 400)

    def test_guardrails_playground_runs_fixed_pipeline_scenarios(self):
        status, page = self.request(GUARDRAILS.url)
        self.assertEqual(status, 200)
        self.assertIn("Architecture flow: input", page)
        self.assertIn('href="#playground">Open playground', page)

        for scenario, stage, state, result_state in (
            ("normal", "render", "passed", "passed"),
            ("oversized", "input", "blocked", "blocked"),
            ("unknown-action", "policy", "blocked", "blocked"),
            ("bad-schema", "schema", "blocked", "blocked"),
            ("oversized-output", "schema", "blocked", "blocked"),
            ("fabricated-source", "provenance", "blocked", "blocked"),
            ("sensitive-output", "sensitive", "blocked", "blocked"),
            ("malformed-output", "schema", "blocked", "blocked"),
        ):
            with self.subTest(scenario=scenario):
                status, result = self.request(f"{GUARDRAILS.url}?scenario={scenario}")
                self.assertEqual(status, 200)
                self.assertIn(f'data-check="{stage}" data-state="{state}"', result)
                self.assertIn("no model, network, or external tool is called", result)
                self.assertIn(f'<p class="playground-result" data-state="{result_state}">', result)

    def test_guardrails_playground_rejects_unlisted_or_extra_inputs(self):
        for query in ("scenario=unknown", "scenario=", "scenario=normal&scenario=bad-schema",
                      "scenario=normal&action=delete"):
            with self.subTest(query=query):
                self.assertEqual(self.request(f"{GUARDRAILS.url}?{query}")[0], 400)

    def test_discovery_and_project_routes_are_machine_readable(self):
        status, index = self.request("/api/lessons")
        self.assertEqual(status, 200)
        records = __import__("json").loads(index)
        expected = len(json.loads((Path(__file__).resolve().parents[2] / "curriculum.json").read_text())["lessons"])
        self.assertEqual(sum(record["kind"] == "lesson" for record in records), expected)
        self.assertEqual(sum(record["url"].startswith("/projects/") for record in records), 4)

        status, search = self.request("/.well-known/search?q=approval+replay")
        self.assertEqual(status, 200)
        results = __import__("json").loads(search)
        self.assertTrue(any("Approval" in result["title"] for result in results))

        for path in ("/projects", "/projects/tool-call-firewall", "/learning-paths",
                     "/roadmap", "/resources", "/llms.txt", "/llms-full.txt", "/sitemap.xml"):
            with self.subTest(path=path):
                self.assertEqual(self.request(path)[0], 200)
        for project in ("secure-agent-capstone", "secure-rag-gateway", "mcp-policy-gateway"):
            with self.subTest(project=project):
                self.assertEqual(self.request(f"/projects/{project}")[0], 200)

    def test_lesson_markdown_and_resources_are_directly_available(self):
        status, markdown = self.request(f"{THREAT_MODEL.url}.md")
        self.assertEqual(status, 200)
        self.assertTrue(markdown.startswith("# Threat Model an AI App"))
        status, sheet = self.request("/resources/ai-security-triage.md")
        self.assertEqual(status, 200)
        self.assertIn("Attack-to-control map", sheet)

    def test_code_fences_are_highlighted_and_escaped(self):
        from course_pages import MARKDOWN
        html = MARKDOWN.render(
            "```python\nx = 1\n```\n```bash\npython3 a.py \\\n  --flag\n```\n"
            "```output\nlong expected result\n```\n```evil\n<script>\n```\n"
        )
        self.assertIn('data-lang="python"', html)
        self.assertIn('data-lang="output"', html)
        self.assertIn('<span class="n">x</span>', html)
        self.assertEqual(html.count('class="line prompt"'), 1)
        self.assertIn("&lt;script&gt;", html)
        self.assertNotIn("<script>", html)
