import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from main import (  # noqa: E402
    Decision,
    Principal,
    Request,
    Resource,
    authorize,
    enforce,
)


class AuthorizationModelsTest(unittest.TestCase):
    def setUp(self):
        self.alice = Principal("alice", "tenant-a", frozenset({"support-agent"}), "internal")
        self.own_ticket = Resource("ticket", "t-1", "tenant-a", "alice")

    def request(self, principal=None, action="ticket:update", resource=None):
        return Request(principal or self.alice, action, resource or self.own_ticket)

    def test_role_grant_allows_owner_scoped_ticket_update(self):
        decision = authorize(self.request())
        self.assertTrue(decision.allowed)
        self.assertEqual(decision.reason, "allow")

    def test_role_without_action_is_denied(self):
        customer = Principal("alice", "tenant-a", frozenset({"customer"}), "internal")
        decision = authorize(self.request(principal=customer))
        self.assertFalse(decision.allowed)
        self.assertEqual(decision.reason, "role_not_granted")

    def test_relationship_check_denies_another_owners_ticket(self):
        other_ticket = Resource("ticket", "t-2", "tenant-a", "bob")
        decision = authorize(self.request(resource=other_ticket))
        self.assertEqual(decision.reason, "relationship_mismatch")

    def test_support_agent_can_read_tenant_ticket_but_customer_cannot(self):
        other_ticket = Resource("ticket", "t-2", "tenant-a", "bob")
        self.assertTrue(authorize(self.request(action="ticket:read", resource=other_ticket)).allowed)
        customer = Principal("alice", "tenant-a", frozenset({"customer"}), "internal")
        decision = authorize(self.request(principal=customer, action="ticket:read", resource=other_ticket))
        self.assertEqual(decision.reason, "relationship_mismatch")

    def test_support_lead_can_cross_owner_but_not_tenant(self):
        lead = Principal("lead", "tenant-a", frozenset({"support-lead"}), "internal")
        another_owner = Resource("ticket", "t-2", "tenant-a", "bob")
        self.assertTrue(authorize(self.request(principal=lead, resource=another_owner)).allowed)
        other_tenant = Resource("ticket", "t-3", "tenant-b", "bob")
        decision = authorize(self.request(principal=lead, resource=other_tenant))
        self.assertEqual(decision.reason, "tenant_mismatch")

    def test_classification_requires_sufficient_clearance(self):
        analyst = Principal("analyst", "tenant-a", frozenset({"security-analyst"}), "internal")
        restricted = Resource("knowledge", "kb-9", "tenant-a", None, "restricted")
        request = self.request(principal=analyst, action="knowledge:read", resource=restricted)
        self.assertEqual(authorize(request).reason, "insufficient_clearance")
        cleared = Principal("analyst", "tenant-a", frozenset({"security-analyst"}), "restricted")
        self.assertTrue(authorize(self.request(principal=cleared, action="knowledge:read", resource=restricted)).allowed)

    def test_unknown_action_and_wrong_resource_kind_fail_closed(self):
        self.assertEqual(authorize(self.request(action="ticket:delete")).reason, "unknown_action")
        order = Resource("order", "o-1", "tenant-a", "alice")
        self.assertEqual(authorize(self.request(action="ticket:update", resource=order)).reason,
                         "resource_type_mismatch")

    def test_unknown_role_is_denied_by_default(self):
        principal = Principal("alice", "tenant-a", frozenset({"unregistered-role"}), "internal")
        self.assertEqual(authorize(self.request(principal=principal)).reason, "role_not_granted")

    def test_enforcement_rejects_reuse_for_a_different_action_or_resource(self):
        read_request = self.request(action="ticket:read")
        read_decision = authorize(read_request)
        self.assertTrue(read_decision.allowed)
        changed_action = self.request(action="ticket:update")
        changed_resource = self.request(
            action="ticket:read",
            resource=Resource("ticket", "t-2", "tenant-a", "bob"),
        )
        for changed in (changed_action, changed_resource):
            with self.subTest(changed=changed), self.assertRaises(PermissionError):
                enforce(read_decision, changed)
        enforce(read_decision, read_request)

    def test_enforcement_rejects_a_forged_allow_for_a_denied_request(self):
        customer = Principal("alice", "tenant-a", frozenset({"customer"}), "internal")
        denied_request = self.request(principal=customer)
        forged_allow = Decision(denied_request, True, "allow")
        with self.assertRaises(PermissionError):
            enforce(forged_allow, denied_request)


if __name__ == "__main__":
    unittest.main()
