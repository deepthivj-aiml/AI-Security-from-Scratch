# Local development

The course labs use only Python 3.10+ and the standard library. Use the quick
start without installing dependencies; the full repository checks and website
need the separate site packages.

## Clone and verify

```bash
git clone https://github.com/kababstorylko/AI-security-from-scratch.git
cd AI-security-from-scratch
python3 scripts/run_tests.py
python3 scripts/quick_demo.py
```

For the complete repository checks, install the website-only dependencies into
a virtual environment:

```bash
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements-site.txt
.venv/bin/python scripts/verify.py
```

Run an individual lesson and its tests from the lesson's `code/` directory:

```bash
cd phases/03-prompt-injection/03-direct-injection-across-turns/code
python3 main.py
python3 -m unittest discover -s tests -v
```

## Run the interactive site

The local website needs the separate Markdown and syntax-highlighting packages;
the security labs do not.

```bash
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements-site.txt
.venv/bin/python scripts/build_site_data.py
.venv/bin/python scripts/browser_check.py
```

Open `http://127.0.0.1:8765/`. Press **Ctrl+C** in the terminal to stop it.
Quizzes and course progress stay in browser storage. The playgrounds run only
fixed, synthetic Python scenarios and never call an AI model or external tool.

Test the website handlers without starting a long-running server:

```bash
(cd scripts && ../.venv/bin/python -m unittest discover -s tests -v)
```

## Build the static course site

The Pages workflow exports all lessons and fixed playground scenarios as static
files; it does not run a Python server in production. To preview that export:

```bash
.venv/bin/python scripts/build_site_data.py
.venv/bin/python scripts/build_static_site.py \
  --output dist \
  --base-path /ai-security-from-scratch \
  --site-origin https://kababstorylko.github.io
```

Serve `dist/` from a local static HTTP server at the matching base path to test
links and playgrounds. GitHub Pages must be enabled with **Settings → Pages →
Build and deployment → GitHub Actions** before the workflow can deploy.

## Course tutor skills

Install the included skills in Claude Code, Codex, Cursor, or another agent
that reads `SKILL.md`:

```bash
npx skills add kababstorylko/AI-security-from-scratch
```

Start with `find-your-level`, `start-learning`, and `learn`; see
[`skills/`](../skills/) for the full list.

## Generated files

`site/data.json`, `outputs/index.json`, and the SVG assets are generated from
the curriculum and roadmap. After changing lesson metadata or roadmap status,
run:

```bash
python3 scripts/build_site_data.py
python3 scripts/build_outputs.py
python3 scripts/build_launch_assets.py
python3 scripts/verify.py
```
