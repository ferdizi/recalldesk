import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "app"))

from engine import Datapack, handle_ticket  # noqa: E402
from seed import seed  # noqa: E402


class RecallDeskTest(unittest.TestCase):
    def setUp(self):
        self.pack = seed(Datapack())

    def test_recall_finds_solved_webhook_case(self):
        hits = self.pack.search("webhook signature hmac secret rotation", agent_id="resolver")
        self.assertTrue(hits)
        self.assertIn("secret", hits[0].text.lower())
        self.assertGreater(hits[0].score, 0.18)

    def test_private_memory_never_leaks(self):
        hits = self.pack.search("Acme renewal billing gently", agent_id="resolver", top_k=10)
        self.assertFalse(any("Acme" in h.text for h in hits))
        own = self.pack.search("Acme renewal", agent_id="triage", top_k=10)
        self.assertTrue(any("Acme" in h.text for h in own))

    def test_missing_context_asked_not_guessed(self):
        r = handle_ticket(self.pack, "Globex", "Webhook signature failing",
                          "Our webhook signature verification broke after secret rotation.")
        self.assertEqual(r["resolution"]["action"], "ask_missing_context")
        self.assertTrue(r["resolution"]["missing"])

    def test_full_context_resolves_from_memory(self):
        r = handle_ticket(
            self.pack, "Globex", "Webhook signature failing after secret rotation",
            "Endpoint url https://x.example/hooks, event type invoice.paid, "
            "sdk version 4.2, hmac signature verification fails.")
        self.assertEqual(r["resolution"]["action"], "resolve_from_memory")
        self.assertEqual(r["audit"]["verdict"], "approved")

    def test_unknown_issue_escalates(self):
        r = handle_ticket(self.pack, "Globex", "Printer jamming",
                          "Office printer jams every morning, labels will not print.")
        self.assertEqual(r["resolution"]["action"], "escalate_no_memory")

    def test_learning_promotes_and_next_agent_reuses(self):
        before = self.pack.stats()["promoted"]
        r = handle_ticket(self.pack, "Globex", "SSO login loop",
                          "Okta saml sso login loop, identity provider Okta, "
                          "saml metadata uploaded, error code none shown.",
                          learn_resolution="Fix ACS URL trailing slash to match entity ID.")
        self.assertIsNotNone(r["learned"])
        self.assertEqual(self.pack.stats()["promoted"], before + 1)
        hits = self.pack.search("ACS URL trailing slash entity ID", agent_id="resolver")
        self.assertIn("trailing slash", hits[0].text)

    def test_token_budget_saves_vs_stuffing(self):
        b = self.pack.context_budget("webhook hmac signature secret", agent_id="resolver")
        self.assertLess(b["retrieved_tokens"], b["baseline_tokens"])
        self.assertGreater(b["saved_pct"], 50)

    def test_decision_trace_answers_why(self):
        r = handle_ticket(self.pack, "Globex", "API 429 on export",
                          "Endpoint /export, status code 429, request id req_123, rate limit.")
        self.assertIn("tokens", r["audit"]["why"])
        self.assertTrue(r["audit"]["checks"]["cites_source"])

    def test_artifact_versions(self):
        a1 = self.pack.put_artifact("runbook", "v one", "auditor")
        a2 = self.pack.put_artifact("runbook", "v two", "auditor")
        self.assertEqual((a1["version"], a2["version"]), (1, 2))


if __name__ == "__main__":
    unittest.main()
