# Contributing

Each lesson lives in `phases/NN-phase/NN-lesson/` and must contain:

- `docs/en.md` with the sections **The Problem**, **Build It**, **Prove It**, **Use It** and **What This Does Not Protect**
- `code/main.py` that uses only the standard library and runs as a demo with `python3 code/main.py`
- `code/tests/test_main.py` covering both **blocked** and **allowed** behavior
- `outputs/skill-*.md`, a reusable checklist or skill
- `quiz.json`, a list of `{"question", "options", "answer"}` objects

Before opening a PR:

```bash
python3 scripts/check_structure.py
python3 scripts/run_tests.py
```

Rules: use synthetic data only, include no real secrets, and attack only the toy systems in this repo. Mark the lesson ✅ in `ROADMAP.md`.
