"""Serve the local course and its fixed lab commands over loopback."""
from html import escape
from http.server import BaseHTTPRequestHandler, HTTPServer
import json
import subprocess
import sys
from urllib.parse import parse_qs, urlsplit

from course_pages import (
    ARTIFACTS, AUTHORIZATION, AUTHORIZATION_SCENARIOS, LESSONS, MARKDOWN, PROJECTS,
    DIRECT_INJECTION, DIRECT_INJECTION_SCENARIOS,
    INDIRECT_INJECTION, INDIRECT_INJECTION_SCENARIOS,
    SPOTLIGHTING, SPOTLIGHTING_SCENARIOS,
    GUARDRAILS, GUARDRAIL_SCENARIOS,
    RATE_CONTROLS, RATE_CONTROL_SCENARIOS,
    TIME_REPLAY, TIME_REPLAY_SCENARIOS,
    ROOT, THREAT_MODEL, catalog, home,
    index_records, learning_paths_page, lesson_page, llms_index, page,
    project_page, projects_page, resources_page, roadmap_page, search_records,
)

THREAT_MODEL_CODE = THREAT_MODEL.folder / "code"
FIREWALL = ROOT / "phases/06-agents-tools-and-mcp/01-tool-call-firewall/code"
TEST_ARGS = ("-m", "unittest", "discover", "-s", "tests", "-v")
CHECKS = (
    ("Lesson structure", ROOT, ("scripts/check_structure.py",)),
    ("Tool-call firewall", FIREWALL, TEST_ARGS),
)
ASSETS = {"/course.css": "text/css", "/course.js": "text/javascript"}


def run_check(name, cwd, args, *, markdown=False):
    try:
        run = subprocess.run(
            [sys.executable, *args], cwd=cwd, stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT, text=True, timeout=15,
        )
        status = "PASS" if run.returncode == 0 else f"FAIL (exit {run.returncode})"
        output = run.stdout
    except (OSError, subprocess.TimeoutExpired) as exc:
        status, output = "FAIL", str(exc)
    body = MARKDOWN.render(output) if markdown and status == "PASS" else f"<pre>{escape(output)}</pre>"
    return f"<h3>{name}: {status}</h3>{body}"


def checks_page(results=""):
    return page("Local checks", f"""
<main class="landing" id="main">
  <p class="eyebrow">Developer tools</p>
  <h1>Local checks</h1>
  <p>Verify the lesson structure and run the defensive tool-call firewall tests.</p>
  <form action="/checks" method="post"><button class="primary">Run local checks</button></form>
  {results}
</main>""")


class CourseHandler(BaseHTTPRequestHandler):
    def send_content(self, content, content_type="text/html", *, download=False):
        body = content.encode("utf-8") if isinstance(content, str) else content
        self.send_response(200)
        self.send_header("Content-Type", f"{content_type}; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header(
            "Content-Security-Policy",
            "default-src 'none'; script-src 'self'; style-src 'self' https://fonts.googleapis.com; "
            "font-src https://fonts.gstatic.com; img-src 'self'; form-action 'self'; "
            "frame-ancestors 'none'; base-uri 'none'",
        )
        if download:
            self.send_header("Content-Disposition", "attachment")
        self.end_headers()
        self.wfile.write(body)

    @property
    def address(self):
        return f"127.0.0.1:{self.server.server_port}"

    def do_GET(self):
        if self.headers.get("Host") != self.address:
            return self.send_error(403)
        parsed = urlsplit(self.path)
        path = parsed.path
        source_request = path.endswith(".md")
        lesson_path = path[:-3] if source_request else path
        if path == "/":
            self.send_content(home())
        elif path == "/catalog":
            self.send_content(page("Catalog", f'<main class="landing" id="main">{catalog()}</main>'))
        elif path == "/learning-paths":
            self.send_content(learning_paths_page())
        elif path == "/projects":
            self.send_content(projects_page())
        elif path.startswith("/projects/") and path.removeprefix("/projects/") in PROJECTS:
            self.send_content(project_page(PROJECTS[path.removeprefix("/projects/")]))
        elif path == "/roadmap":
            self.send_content(roadmap_page())
        elif path == "/resources":
            self.send_content(resources_page())
        elif path == "/resources/ai-security-triage.md":
            self.send_content(
                (ROOT / "cheatsheets/ai-security-triage.md").read_bytes(), "text/markdown"
            )
        elif path == "/resources/interviews.md":
            self.send_content((ROOT / "interviews/README.md").read_bytes(), "text/markdown")
        elif path in ("/llms.txt", "/llms-full.txt"):
            self.send_content(
                llms_index(full=path == "/llms-full.txt").encode("utf-8"), "text/markdown"
            )
        elif path == "/api/lessons":
            lessons = [
                {key: value for key, value in record.items() if key != "text"}
                for record in index_records()
            ]
            self.send_content(json.dumps(lessons, indent=2), "application/json")
        elif path == "/.well-known/search":
            query = parse_qs(parsed.query).get("q", [""])[0]
            self.send_content(json.dumps(search_records(query), indent=2), "application/json")
        elif path == "/sitemap.xml":
            routes = ["/", "/catalog", "/learning-paths", "/projects", "/roadmap", "/resources", *LESSONS,
                      *(project.url for project in PROJECTS.values())]
            body = "".join(
                f"<url><loc>http://127.0.0.1:{self.server.server_port}{route}</loc></url>"
                for route in routes
            )
            self.send_content(
                f'<?xml version="1.0" encoding="UTF-8"?><urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">{body}</urlset>',
                "application/xml",
            )
        elif path == "/checks":
            self.send_content(checks_page())
        elif lesson_path in LESSONS:
            lesson = LESSONS[lesson_path]
            if source_request or "text/markdown" in self.headers.get("Accept", ""):
                self.send_content((lesson.folder / "docs/en.md").read_bytes(), "text/markdown")
            elif lesson == AUTHORIZATION and parsed.query:
                params = parse_qs(parsed.query, keep_blank_values=True)
                choices = params.get("scenario", [])
                if set(params) != {"scenario"} or len(choices) != 1 or choices[0] not in AUTHORIZATION_SCENARIOS:
                    return self.send_error(400, "Choose one of the listed scenarios")
                self.send_content(lesson_page(lesson, scenario=choices[0]))
            elif lesson == RATE_CONTROLS and parsed.query:
                params = parse_qs(parsed.query, keep_blank_values=True)
                choices = params.get("scenario", [])
                if set(params) != {"scenario"} or len(choices) != 1 or choices[0] not in RATE_CONTROL_SCENARIOS:
                    return self.send_error(400, "Choose one of the listed scenarios")
                self.send_content(lesson_page(lesson, scenario=choices[0]))
            elif lesson == TIME_REPLAY and parsed.query:
                params = parse_qs(parsed.query, keep_blank_values=True)
                choices = params.get("scenario", [])
                if set(params) != {"scenario"} or len(choices) != 1 or choices[0] not in TIME_REPLAY_SCENARIOS:
                    return self.send_error(400, "Choose one of the listed scenarios")
                self.send_content(lesson_page(lesson, scenario=choices[0]))
            elif lesson == DIRECT_INJECTION and parsed.query:
                params = parse_qs(parsed.query, keep_blank_values=True)
                choices = params.get("scenario", [])
                if set(params) != {"scenario"} or len(choices) != 1 or choices[0] not in DIRECT_INJECTION_SCENARIOS:
                    return self.send_error(400, "Choose one of the listed scenarios")
                self.send_content(lesson_page(lesson, scenario=choices[0]))
            elif lesson == INDIRECT_INJECTION and parsed.query:
                params = parse_qs(parsed.query, keep_blank_values=True)
                choices = params.get("scenario", [])
                if set(params) != {"scenario"} or len(choices) != 1 or choices[0] not in INDIRECT_INJECTION_SCENARIOS:
                    return self.send_error(400, "Choose one of the listed scenarios")
                self.send_content(lesson_page(lesson, scenario=choices[0]))
            elif lesson == SPOTLIGHTING and parsed.query:
                params = parse_qs(parsed.query, keep_blank_values=True)
                choices = params.get("scenario", [])
                if set(params) != {"scenario"} or len(choices) != 1 or choices[0] not in SPOTLIGHTING_SCENARIOS:
                    return self.send_error(400, "Choose one of the listed scenarios")
                self.send_content(lesson_page(lesson, scenario=choices[0]))
            elif lesson == GUARDRAILS and parsed.query:
                params = parse_qs(parsed.query, keep_blank_values=True)
                choices = params.get("scenario", [])
                if set(params) != {"scenario"} or len(choices) != 1 or choices[0] not in GUARDRAIL_SCENARIOS:
                    return self.send_error(400, "Choose one of the listed scenarios")
                self.send_content(lesson_page(lesson, scenario=choices[0]))
            else:
                self.send_content(lesson_page(lesson))
        elif path in ARTIFACTS:
            self.send_content(ARTIFACTS[path].read_bytes(), "text/markdown", download=True)
        elif path in ASSETS:
            self.send_content((ROOT / "scripts" / path[1:]).read_bytes(), ASSETS[path])
        else:
            self.send_error(404)

    def do_POST(self):
        if self.headers.get("Host") != self.address or self.headers.get("Origin") != f"http://{self.address}":
            return self.send_error(403)
        if self.path in ("/", "/checks"):
            self.send_content(checks_page("".join(run_check(*check) for check in CHECKS)))
        elif self.path == THREAT_MODEL.url:
            demo = run_check("Support-agent demo", THREAT_MODEL_CODE, ("main.py",), markdown=True)
            tests = run_check("Threat modeling tests", THREAT_MODEL_CODE, TEST_ARGS)
            self.send_content(lesson_page(THREAT_MODEL, demo + tests))
        else:
            self.send_error(404)


if __name__ == "__main__":
    with HTTPServer(("127.0.0.1", 8765), CourseHandler) as server:
        print(f"Open http://127.0.0.1:{server.server_port}", flush=True)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass
