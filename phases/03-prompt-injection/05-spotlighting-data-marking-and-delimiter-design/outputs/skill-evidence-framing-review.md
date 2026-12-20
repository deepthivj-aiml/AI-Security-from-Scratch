# Skill: Reviewing Model Evidence Framing

- [ ] Declare the envelope grammar, delimiter ownership, and field provenance.
- [ ] Use a standard serializer for all variable fields, not just passage text.
- [ ] Encode any delimiter characters the underlying serializer leaves literal.
- [ ] Verify both framing and round-trip equality with Unicode, newlines, tags,
      quotes, and backslashes.
- [ ] Budget the final representation and omit rather than split records.
- [ ] Evaluate evidence use separately from parser correctness.
- [ ] Confirm authorization is enforced outside the model and does not depend
      on a marker, delimiter, or encoding.
