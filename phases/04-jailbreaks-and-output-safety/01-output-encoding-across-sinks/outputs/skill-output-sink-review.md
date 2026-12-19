# Skill: Model Output Sink Review

- [ ] Trace every model-generated value to its eventual sink.
- [ ] Use contextual output APIs: parameterized SQL, argv, typed JSON, URL/HTML encoders.
- [ ] Never concatenate model text into a command or query.
- [ ] Apply authorization and semantic validation after syntax-safe transport.
- [ ] Test a quote, tag, path separator, SQL comment, and shell metacharacter.
- [ ] Do not claim that one generic sanitizer is safe for all contexts.
