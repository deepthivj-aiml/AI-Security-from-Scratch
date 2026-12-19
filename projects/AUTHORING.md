# Authoring a Project

A project should require at least three independently testable stages and
produce one security artifact a reviewer can inspect.

For each stage:

1. Write the documentation from the learner's perspective.
2. Add a failing `starter/` requirement.
3. Add tests for one allowed case, malformed input, and the security failure.
4. Update the stage to keep every earlier behavior passing.
5. State the integration boundary and what the toy model does not prove.

Use deterministic synthetic data. Project graders must not contact a network,
run a shell string supplied by content, or need a real AI model.
