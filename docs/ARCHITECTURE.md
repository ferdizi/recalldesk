# RecallDesk architecture

```
Customer ticket
      |
      v
+-----------+   conversation + turns stored in datapack
|  Triage   |   category, urgency
+-----------+
      |
      v
+-----------+   relevance-scored recall over shared memory + knowledge
| Resolver  |   + latest playbook artifact; missing-context check;
+-----------+   relevance floor -> resolve / ask / escalate
      |
      v
+-----------+   citation + privacy + relevance checks; decision trace;
|  Auditor  |   promotes solved case to shared memory; versions artifact
+-----------+
      |
      v
One governed Meko datapack (conversations, private/shared memory,
knowledge, artifacts, learning signals, decision traces)
      |
      +-- local SQLite cache (offline demo, zero dependencies)
      +-- Meko Cloud via MCP when MEKO_API_KEY + MEKO_DATAPACK_ID are set
```

## Design decisions

1. **Governance first.** Private memory is scoped to its agent and filtered
   at retrieval time, not by prompt instruction. A test proves Triage's
   private note never surfaces for Resolver.
2. **Relevance floor, not vibes.** Below 0.18 relevance the Resolver refuses
   to answer from memory and escalates. Above it, every draft cites the
   memory id and score it used.
3. **Missing context is a first-class output.** Each category declares the
   fields a safe fix needs (endpoint, event type, SDK version...). If they
   are absent, the agent asks, mirroring how Meko explains what is missing.
4. **Learning loop.** Helpful/unhelpful feedback re-weights ranking;
   promoted (auditor-approved) memories outrank raw ones; solved tickets
   are promoted automatically so the team never re-solves them.
5. **Token efficiency measured, not claimed.** `benchmark.py` compares
   retrieved context against stuffing the whole datapack: 73.6% average
   saving at recall@1 = 1.00 on the seed set.
6. **Auditability.** Every run stores a decision trace: triage, retrieved
   hits with scores, missing fields, token budget, checks, verdict, and a
   one-line "why". That is the answer to "why did the agent do that?".
