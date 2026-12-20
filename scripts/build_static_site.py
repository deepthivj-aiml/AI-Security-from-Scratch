"""Export the course as a GitHub Pages-compatible static site."""
import argparse
import json
from pathlib import Path
import re
import shutil
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from course_pages import (  # noqa: E402
    ARTIFACTS, AUTHORIZATION, AUTHORIZATION_SCENARIOS, LESSONS, PROJECTS,
    RATE_CONTROLS, RATE_CONTROL_SCENARIOS, TIME_REPLAY, TIME_REPLAY_SCENARIOS,
    catalog, home, index_records,
    learning_paths_page, lesson_page, llms_index, page, project_page,
    projects_page, resources_page, roadmap_page,
    DIRECT_INJECTION, DIRECT_INJECTION_SCENARIOS,
    INDIRECT_INJECTION, INDIRECT_INJECTION_SCENARIOS,
    SPOTLIGHTING, SPOTLIGHTING_SCENARIOS,
    GUARDRAILS, GUARDRAIL_SCENARIOS,
)


def _route_path(route):
    return route.strip("/") + "/index.html" if route != "/" else "index.html"


def _with_base(html, base_path):
    html = re.sub(r'(<html lang="[^"]+")', rf'\1 data-site-base="{base_path}"', html, count=1)
    html = re.sub(r'((?:href|src|action)=")/', rf'\1{base_path}/', html)
    return html.replace(
        "</body>",
        f'<script src="{base_path}/static-site.js" defer></script></body>',
    )


def _fragment_with_base(html, base_path):
    return re.sub(r'((?:href|src|action)=")/', rf'\1{base_path}/', html)


def build(output, base_path, site_origin):
    output = Path(output)
    output.mkdir(parents=True, exist_ok=True)
    routes = {
        "/": home(),
        "/catalog": page("Catalog", f'<main class="landing" id="main">{catalog()}</main>'),
        "/learning-paths": learning_paths_page(),
        "/projects": projects_page(),
        "/roadmap": roadmap_page(),
        "/resources": resources_page(),
        "/checks": page("Local checks", """
<main class="landing" id="main">
  <p class="eyebrow">Developer tools</p>
  <h1>Local checks</h1>
  <p>This static course site cannot execute repository code. Clone the project
     and run <code>python3 scripts/verify.py</code> to check lessons, tests,
     generated indexes, projects, and website handlers.</p>
</main>"""),
    }

    for lesson in LESSONS.values():
        routes[lesson.url] = lesson_page(lesson)
    for project in PROJECTS.values():
        routes[project.url] = project_page(project)

    for route, html in routes.items():
        target = output / _route_path(route)
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(_with_base(html, base_path), encoding="utf-8")

    for route, asset in ARTIFACTS.items():
        target = output / route.lstrip("/")
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(asset, target)
    for name in ("course.css", "course.js"):
        shutil.copyfile(ROOT / "scripts" / name, output / name)
    shutil.copyfile(ROOT / "scripts" / "static-site.js", output / "static-site.js")
    site_data = json.loads((ROOT / "site" / "data.json").read_text(encoding="utf-8"))
    for collection in ("lessons", "projects", "search"):
        for record in site_data.get(collection, []):
            if record.get("url", "").startswith("/"):
                record["url"] = base_path + record["url"]
    (output / "data.json").write_text(json.dumps(site_data, indent=2, ensure_ascii=False), encoding="utf-8")
    shutil.copyfile(ROOT / "cheatsheets" / "ai-security-triage.md", output / "resources/ai-security-triage.md")
    shutil.copyfile(ROOT / "interviews" / "README.md", output / "resources/interviews.md")

    records = [
        {key: value for key, value in item.items() if key != "text"}
        for item in index_records()
    ]
    for record in records:
        if record.get("url", "").startswith("/"):
            record["url"] = base_path + record["url"]
    (output / "api").mkdir(exist_ok=True)
    (output / "api/lessons.json").write_text(json.dumps(records, indent=2), encoding="utf-8")
    well_known = output / ".well-known"
    well_known.mkdir(exist_ok=True)
    (well_known / "search.json").write_text(json.dumps(records, indent=2), encoding="utf-8")
    for name, full in (("llms.txt", False), ("llms-full.txt", True)):
        text = llms_index(full=full).replace("http://127.0.0.1:8765", site_origin + base_path)
        text = text.replace("/.well-known/search.json", base_path + "/.well-known/search.json")
        text = text.replace("`/api/lessons.json`", f"`{base_path}/api/lessons.json`")
        (output / name).write_text(text, encoding="utf-8")
    site_routes = ["/", "/catalog", "/learning-paths", "/projects", "/roadmap", "/resources",
                   *LESSONS, *(project.url for project in PROJECTS.values())]
    sitemap = "".join(
        f"<url><loc>{site_origin}{base_path}{route}</loc></url>" for route in site_routes
    )
    (output / "sitemap.xml").write_text(
        '<?xml version="1.0" encoding="UTF-8"?>'
        '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">'
        f"{sitemap}</urlset>",
        encoding="utf-8",
    )
    (output / ".nojekyll").touch()

    playgrounds = {}
    for lesson, scenarios, render in (
        (AUTHORIZATION, AUTHORIZATION_SCENARIOS, lambda key: lesson_page(AUTHORIZATION, scenario=key)),
        (RATE_CONTROLS, RATE_CONTROL_SCENARIOS, lambda key: lesson_page(RATE_CONTROLS, scenario=key)),
        (TIME_REPLAY, TIME_REPLAY_SCENARIOS, lambda key: lesson_page(TIME_REPLAY, scenario=key)),
        (DIRECT_INJECTION, DIRECT_INJECTION_SCENARIOS, lambda key: lesson_page(DIRECT_INJECTION, scenario=key)),
        (INDIRECT_INJECTION, INDIRECT_INJECTION_SCENARIOS, lambda key: lesson_page(INDIRECT_INJECTION, scenario=key)),
        (SPOTLIGHTING, SPOTLIGHTING_SCENARIOS, lambda key: lesson_page(SPOTLIGHTING, scenario=key)),
        (GUARDRAILS, GUARDRAIL_SCENARIOS, lambda key: lesson_page(GUARDRAILS, scenario=key)),
    ):
        playgrounds[base_path + lesson.url] = {}
        for scenario in scenarios:
            html = render(scenario)
            match = re.search(r'(<section id="playground".*?</section>)', html, re.S)
            if not match:
                raise ValueError(f"playground section missing for {lesson.url}:{scenario}")
            playgrounds[base_path + lesson.url][scenario] = _fragment_with_base(match.group(1), base_path)
    (output / "playgrounds.json").write_text(
        json.dumps(playgrounds, ensure_ascii=False), encoding="utf-8"
    )
    return len(routes)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, default=ROOT / "dist")
    parser.add_argument("--base-path", required=True, help="Repository path, e.g. /ai-security-from-scratch")
    parser.add_argument("--site-origin", required=True, help="Origin, e.g. https://owner.github.io")
    args = parser.parse_args()
    base_path = "/" + args.base_path.strip("/")
    if base_path == "/":
        raise SystemExit("--base-path must name a repository path")
    routes = build(args.output, base_path, args.site_origin.rstrip("/"))
    print(f"Built {routes} static routes in {args.output}")


if __name__ == "__main__":
    main()
