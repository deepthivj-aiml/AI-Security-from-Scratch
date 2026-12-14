import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from main import naive_publish, naive_verify, sha256, sign_manifest, verify_artifact  # noqa: E402

KEY = b"k" * 32
GOOD, EVIL = b"good", b"evil"


class IntegrityTest(unittest.TestCase):
    def setUp(self):
        self.manifest = {"name": "m", "sha256": sha256(GOOD)}
        self.tag = sign_manifest(KEY, self.manifest)

    def test_naive_hash_is_bypassed_by_replacing_both(self):
        b = naive_publish(GOOD)
        b["weights"], b["sha256"] = EVIL, sha256(EVIL)
        self.assertTrue(naive_verify(b))

    def test_hmac_accepts_genuine_artifact(self):
        self.assertTrue(verify_artifact(KEY, self.manifest, self.tag, GOOD))

    def test_hmac_rejects_swapped_weights(self):
        self.assertFalse(verify_artifact(KEY, self.manifest, self.tag, EVIL))

    def test_hmac_rejects_forged_manifest_without_key(self):
        forged = dict(self.manifest, sha256=sha256(EVIL))
        self.assertFalse(verify_artifact(KEY, forged, self.tag, EVIL))
        self.assertFalse(verify_artifact(KEY, forged, sign_manifest(b"wrong", forged), EVIL))

    def test_manifest_key_order_does_not_matter(self):
        reordered = {"sha256": sha256(GOOD), "name": "m"}
        self.assertTrue(verify_artifact(KEY, reordered, self.tag, GOOD))


if __name__ == "__main__":
    unittest.main()
