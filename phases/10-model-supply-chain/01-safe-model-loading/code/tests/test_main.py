import collections
import hashlib
import pickle
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from main import Malicious, safe_load, scan  # noqa: E402


def sha(b):
    return hashlib.sha256(b).hexdigest()


class Exec:
    def __reduce__(self):
        return (exec, ("print('pwned')",))


class SafeLoadingTest(unittest.TestCase):
    def test_plain_data_passes_and_loads(self):
        data = pickle.dumps({"w": [1.0, 2.0], "layers": collections.OrderedDict(a=1)})
        self.assertEqual(scan(data), (True, []))
        self.assertEqual(safe_load(data, sha(data))["w"], [1.0, 2.0])

    def test_code_execution_payloads_detected_in_every_protocol(self):
        for obj in (Malicious(), Exec()):
            for proto in range(0, pickle.HIGHEST_PROTOCOL + 1):
                ok, bad = scan(pickle.dumps(obj, protocol=proto))
                self.assertFalse(ok, (obj, proto))
                self.assertTrue(any("system" in b or "exec" in b for b in bad))

    def test_malicious_file_is_never_executed(self):
        data = pickle.dumps(Exec())
        with self.assertRaises(ValueError):
            safe_load(data, sha(data))

    def test_hash_mismatch_rejected_before_scanning(self):
        data = pickle.dumps([1, 2])
        with self.assertRaisesRegex(ValueError, "hash mismatch"):
            safe_load(data, "0" * 64)

    def test_memo_indirection_cannot_disguise_stack_global(self):
        # Push decoy safe names, then fetch "posix"/"system" from the memo before STACK_GLOBAL.
        s = lambda txt: b"\x8c" + bytes([len(txt)]) + txt.encode()
        crafted = (b"\x80\x04" + s("posix") + b"\x94" + s("system") + b"\x94"
                   + s("collections") + s("OrderedDict") + b"0" + b"0"   # decoys, then POP POP
                   + b"h\x00h\x01\x93" + s("echo pwned") + b"\x85R.")
        ok, bad = scan(crafted)
        self.assertFalse(ok)
        self.assertNotIn("collections.OrderedDict", bad)

    def test_truncated_pickle_fails_closed(self):
        self.assertFalse(scan(pickle.dumps(Malicious())[:-3])[0])


if __name__ == "__main__":
    unittest.main()
