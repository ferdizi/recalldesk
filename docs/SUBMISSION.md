# ContextCon submission fields (ready to paste, NOT submitted)

- Project name: RecallDesk
- Theme: Agentic support (agents that never solve the same bug twice)
- Tagline: Three support agents, one shared Meko datapack. They recall solved
  cases with relevance scores, ask for missing context instead of guessing,
  trace every decision, and promote each fix so no ticket is solved twice.
- Repository: PENDING Gadiel go to publish (local git repo ready)
- Demo video: PENDING record/upload after Gadiel go (script in DEMO-SCRIPT.md,
  silent captioned draft in demo/recalldesk-demo-draft.mp4)
- Deadline: 17 Jan 2027 23:59 PT = 18 Jan 2027 14:59 WIB
- Prizes: grand $4,000, runner-up $2,500, second runner-up $1,500,
  best shared memory $1,000, people's choice $1,000 (pool $10,000, 5 awards)

## Description

Support agents forget. Every shift re-solves known issues, stuffs the whole
knowledge base into the prompt, and cannot explain why it answered that way.

RecallDesk runs Triage, Resolver, and Auditor agents over one governed Meko
datapack holding conversations, private and shared memory, knowledge,
versioned artifacts, learning signals, and decision traces. Resolver recalls
previously solved cases with relevance scores, detects missing context and
asks instead of guessing, and escalates when nothing relevant exists.
Auditor checks citations and privacy, writes a one-line decision trace, and
promotes each resolution into shared memory while versioning the playbook
artifact, so the next agent reuses it instantly.

Measured on the synthetic seed set: recall@1 = 1.00, recall@5 = 1.00, and
73.6% average token saving versus stuffing all context into the prompt
(reproduce with `python3 app/benchmark.py`). Private memory governance and
the learning loop are covered by 9 unit tests. Setting MEKO_API_KEY and
MEKO_DATAPACK_ID mirrors every write to Meko Cloud over MCP; the local
datapack cache keeps the demo running offline.

## Blockers before submit (need Gadiel go, in order)

1. Register on HackerEarth for ContextCon (his account).
2. Create free Meko account + datapack + API key (his account, key via env,
   never in chat), then re-run demo with meko_mirror=true and screenshot it.
3. Publish GitHub repo public.
4. Record final demo video under 5 minutes (script ready), upload.
5. Submit on HackerEarth before 18 Jan 2027 14:59 WIB.
