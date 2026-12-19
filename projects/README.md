# Projects

Projects combine multiple lessons into one inspectable artifact. Each project
uses a standard contract:

- `project.json`: metadata, stages, prerequisites, and estimated time.
- `README.md`: learner route and boundary.
- `starter/`: the smallest failing workspace copied by the project command.
- `solution/`: a maintained reference for validating the grader.
- `stages/*/docs/en.md`: stage instructions.
- `stages/*/tests/`: the cumulative offline grader.

```bash
python3 scripts/project_test.py tool-call-firewall --init learning-artifacts/tool-call-firewall
python3 scripts/project_test.py tool-call-firewall --stage 1 --path learning-artifacts/tool-call-firewall
```

Passing the published reference does not prove that a learner workspace is
complete. Grade the learner path for completion.

When grading code from another author, use
`python3 scripts/project_test.py PROJECT --all --path WORKSPACE --strict --container`.
The container is read-only, has no network, drops Linux capabilities, and
limits processes and memory. Local grading without `--container` is for code
you trust on your machine.
