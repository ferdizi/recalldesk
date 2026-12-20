"""Measured evidence for judges: recall quality + token efficiency.

Baseline = stuff the whole datapack into the prompt (what teams do today).
RecallDesk = retrieve top-5 relevance-scored context from the datapack.
Same answer quality target: the correct solved case must be in context.
"""
import json

from engine import Datapack
from seed import seed

QUERIES = [
    ("webhook signature fails after rotating secret, hmac mismatch", "secret rotation"),
    ("okta saml sso login loop redirect", "Assertion Consumer"),
    ("charged twice duplicate invoice after upgrade", "Duplicate invoice"),
    ("api 429 rate limit bulk export retry", "429"),
    ("salesforce connector sync stale hours", "refresh token"),
    ("azure sso AADSTS50011 reply url", "AADSTS50011"),
    ("eu vat tax rate wrong on invoice", "VAT"),
    ("search api timeout large filter array", "saved filter"),
    ("import duplicates records every sync external id", "dedupe key"),
    ("webhook deliveries delayed retry queue 5xx", "backlog"),
]


def main():
    pack = seed(Datapack())
    rows, hits_at_1, hits_at_5, saved = [], 0, 0, []
    for query, needle in QUERIES:
        hits = pack.search(query, agent_id="resolver", top_k=5)
        budget = pack.context_budget(query, agent_id="resolver")
        rank = next((i + 1 for i, h in enumerate(hits) if needle.lower() in h.text.lower()), None)
        hits_at_1 += rank == 1
        hits_at_5 += rank is not None
        saved.append(budget["saved_pct"])
        rows.append({"query": query, "correct_rank": rank,
                     "top_score": hits[0].score if hits else 0, **budget})
    summary = {"queries": len(QUERIES), "recall_at_1": hits_at_1 / len(QUERIES),
               "recall_at_5": hits_at_5 / len(QUERIES),
               "avg_token_saved_pct": round(sum(saved) / len(saved), 1),
               "rows": rows}
    print(json.dumps(summary, indent=2))
    return summary


if __name__ == "__main__":
    main()
