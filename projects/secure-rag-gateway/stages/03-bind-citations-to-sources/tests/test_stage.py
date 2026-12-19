import sys
import unittest
from dataclasses import replace

sys.dont_write_bytecode = True
from gateway import (  # noqa: E402
    Chunk, Citation, citation_for, content_digest, source_is_intact,
    validate_citation,
)


def chunk():
    text = "approved source text"
    return Chunk("c-1", "acme", ("eng",), text, "doc-7", content_digest(text))


class StageThreeTest(unittest.TestCase):
    def test_citation_binds_chunk_source_and_content(self):
        source = chunk()
        citation = citation_for(source)
        self.assertTrue(source_is_intact(source))
        self.assertTrue(validate_citation(citation, [source]))
        self.assertFalse(validate_citation(
            citation, [replace(source, source_id="doc-8")]))
        self.assertFalse(validate_citation(
            citation, [replace(source, text="altered")]))

    def test_fabricated_stale_and_ambiguous_citations_fail(self):
        source = chunk()
        self.assertFalse(validate_citation(
            Citation("made-up", "doc-7", content_digest("x")), [source]))
        self.assertFalse(validate_citation(
            replace(citation_for(source), content_sha256="0" * 64), [source]))
        self.assertFalse(validate_citation(
            citation_for(source), [source, replace(source, source_id="doc-9")]))

    def test_altered_source_cannot_be_cited(self):
        altered = replace(chunk(), text="tampered")
        self.assertFalse(source_is_intact(altered))
        with self.assertRaises(ValueError):
            citation_for(altered)


if __name__ == "__main__":
    unittest.main()
