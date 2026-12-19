# Skill: Agent Tool Execution Sandbox

- [ ] Construct argv; never pass model output to a shell.
- [ ] Canonicalize the workspace and reject traversal and symlink escapes.
- [ ] Use an explicit environment instead of inheriting secrets.
- [ ] Bound time, arguments, memory, output, processes, and file writes.
- [ ] Deny network by default and allow exact destinations when needed.
- [ ] Keep the authorization check before the sandbox and the sandbox before execution.
