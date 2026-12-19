import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from main import (  # noqa: E402
    AuthenticationError,
    Principal,
    SessionStore,
    SessionUnavailable,
    authenticate,
    demo,
    token_digest,
)

ALICE_TOKEN = "synthetic-alice-token"
BOB_TOKEN = "synthetic-bob-token"


class IdentitySessionTest(unittest.TestCase):
    def setUp(self):
        self.token_index = {
            token_digest(ALICE_TOKEN): "alice",
            token_digest(BOB_TOKEN): "bob",
        }
        self.alice = authenticate(ALICE_TOKEN, self.token_index)
        self.bob = authenticate(BOB_TOKEN, self.token_index)
        self.store = SessionStore(ttl_seconds=10)

    def test_authentication_maps_token_to_server_owned_principal(self):
        self.assertEqual(self.alice, Principal("alice"))
        self.assertNotIn(ALICE_TOKEN, self.token_index)

    def test_invalid_token_fails_without_revealing_identity(self):
        with self.assertRaisesRegex(AuthenticationError, "invalid credentials"):
            authenticate("wrong-token", self.token_index)

    def test_owner_can_read_own_session(self):
        session_id = self.store.create(self.alice)
        self.store.add_message(session_id, self.alice, "private query")
        self.assertEqual(self.store.read_messages(session_id, self.alice), ("private query",))

    def test_other_principal_cannot_read_write_or_revoke_session(self):
        session_id = self.store.create(self.alice)
        self.store.add_message(session_id, self.alice, "private query")
        for action in (
            lambda: self.store.read_messages(session_id, self.bob),
            lambda: self.store.add_message(session_id, self.bob, "injected"),
            lambda: self.store.revoke(session_id, self.bob),
        ):
            with self.subTest(action=action), self.assertRaisesRegex(SessionUnavailable, "session unavailable"):
                action()
        self.assertEqual(self.store.read_messages(session_id, self.alice), ("private query",))

    def test_session_expires_at_the_boundary(self):
        now = [100.0]
        store = SessionStore(ttl_seconds=10, clock=lambda: now[0])
        session_id = store.create(self.alice)
        now[0] = 110.0
        with self.assertRaises(SessionUnavailable):
            store.read_messages(session_id, self.alice)

    def test_only_owner_can_revoke_and_revoked_session_is_unavailable(self):
        session_id = self.store.create(self.alice)
        with self.assertRaises(SessionUnavailable):
            self.store.revoke(session_id, self.bob)
        self.store.revoke(session_id, self.alice)
        with self.assertRaises(SessionUnavailable):
            self.store.read_messages(session_id, self.alice)

    def test_demo_outputs_no_tokens_session_ids_or_message_text(self):
        output = repr(demo())
        self.assertNotIn("demo-alice-token", output)
        self.assertNotIn("demo-bob-token", output)
        self.assertNotIn("Synthetic order query", output)


if __name__ == "__main__":
    unittest.main()
