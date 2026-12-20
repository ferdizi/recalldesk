"""Synthetic seed context: solved cases, knowledge, one private note.

All data is invented for the demo. No real customer data anywhere.
"""
from engine import Datapack

SOLVED = [
    ("Webhook signature verification fails after secret rotation: customers must "
     "verify against BOTH the old and new signing secret for 24 hours, and compare "
     "the HMAC of the raw request body, not the re-serialized JSON. Re-serializing "
     "changes key order and breaks the signature.", ["webhook", "hmac"]),
    ("SSO SAML login loop with Okta: the Assertion Consumer Service URL in Okta "
     "must match the SP entity ID exactly including trailing slash; a mismatch "
     "causes an infinite redirect with no error code shown to the user.", ["sso", "saml"]),
    ("Duplicate invoice charge after plan upgrade: prorated invoices are issued "
     "immediately while the old cycle invoice stays open; void the old invoice "
     "before collecting, then refund the duplicate from the billing console.", ["billing"]),
    ("API 429 rate limit on bulk export: exports share the per-key bucket; move "
     "bulk jobs to the async export endpoint and poll the job id instead of "
     "retrying the synchronous endpoint, which resets the retry-after window.", ["api", "429"]),
    ("Connector sync stale for 6 hours: the Salesforce connector pauses when the "
     "refresh token expires; reconnecting the connector resumes from the last "
     "successful sync cursor without data loss.", ["sync", "connector"]),
    ("Webhook deliveries delayed 15 minutes: the retry queue backs off "
     "exponentially after a 5xx from the endpoint url; returning 200 fast and "
     "processing asynchronously clears the backlog.", ["webhook"]),
    ("Azure AD SSO error AADSTS50011: reply URL mismatch, add the exact callback "
     "URL with https scheme to the app registration authentication settings.", ["sso", "azure"]),
    ("Invoice shows wrong tax rate for EU customers: VAT is calculated from the "
     "billing address country at invoice creation; updating the address does not "
     "recalculate an already-issued invoice, void and reissue it.", ["billing", "vat"]),
    ("API timeout on search endpoint with large filters: filters over 500 values "
     "must be sent as a saved filter id; inline arrays hit the 30 second gateway "
     "timeout.", ["api", "timeout"]),
    ("Import connector duplicates records: dedupe key must be the external id "
     "field; importing without mapping external id creates a new record per row "
     "on every sync.", ["sync", "import"]),
]

KNOWLEDGE = [
    ("Webhook signing guide",
     "Signatures are HMAC-SHA256 over timestamp + '.' + raw body. Verify with the "
     "endpoint signing secret, allow 5 minutes clock skew, support dual secrets "
     "during rotation for 24 hours."),
    ("SSO setup checklist",
     "SAML: entity ID, ACS URL, X.509 certificate, NameID format emailAddress. "
     "OIDC: client id, secret, redirect URI. Test with a non-admin user first."),
    ("Billing policy",
     "Refunds within 30 days, prorated upgrades charged immediately, downgrades "
     "apply next cycle, void before collect to avoid duplicate charges."),
    ("Rate limits",
     "Per API key: 600 requests/minute standard, async export jobs excluded. "
     "429 responses include retry-after seconds; honour it, do not retry early."),
]


def seed(pack: Datapack) -> Datapack:
    if pack.stats()["memories"]:
        return pack
    for text, tags in SOLVED:
        pack.add_memory(text, agent_id="resolver", scope="shared", tags=tags, promoted=True)
    for title, text in KNOWLEDGE:
        pack.add_knowledge(title, text)
    # Governance demo: this private note must never surface for other agents.
    pack.add_memory("Private triage note: customer Acme is negotiating renewal, "
                    "handle billing tickets gently this month.",
                    agent_id="triage", scope="private", tags=["private"])
    pack.put_artifact("support-playbook",
                      "Always cite the memory you used. Ask for missing context "
                      "instead of guessing. Escalate when relevance is low.",
                      author_agent="auditor")
    return pack
