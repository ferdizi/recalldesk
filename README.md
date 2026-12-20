# RecallDesk

**Support agents that never solve the same ticket twice.**
Built for ContextCon: Remember Everything (Yugabyte / Meko, theme: Agentic support).

Three agents share one governed Meko datapack:

- **Triage** classifies the ticket and its urgency.
- **Resolver** recalls what the team already solved, with relevance scores,
  explains what context is missing, and asks instead of guessing. If nothing
  relevant exists, it escalates to a human instead of hallucinating.
- **Auditor** writes a decision trace that answers "why did the agent do
  that?" in one line, checks citations and privacy, then promotes the solved
  case into shared memory and versions the playbook artifact. The next agent,
  on the next shift, reuses it instantly.

## Why this wins on the rubric

| Criterion | How RecallDesk hits it |
|---|---|
| Use of Meko (30%) | Every context type in one datapack: conversations/turns, private + shared memory, knowledge base, versioned artifacts, learning feedback, decision traces, promotion. Private memory is governed: it never leaks across agents (tested). |
| Impact (25%) | Support teams re-solve known issues daily. RecallDesk turns every resolution into team memory automatically. |
| Technical (20%) | Zero-dependency Python, 9 unit tests, measured benchmark, offline-safe demo, MCP mirror to Meko Cloud with two env vars. |
| Innovation (15%) | Missing-context detection + relevance floor + auditor promotion loop: memory that is governed, cited, and self-improving, not a vector dump. |
| Presentation (10%) | One-screen pipeline demo, token-savings meter, audit trace, 90-second script in `docs/DEMO-SCRIPT.md`. |

## Measured results (synthetic seed, reproducible)

```
python3 app/benchmark.py
recall@1 = 1.00   recall@5 = 1.00   avg token saving vs stuffing all context = 73.6%
```

Baseline is the thing teams actually do today: paste the whole knowledge
base into the prompt. RecallDesk retrieves only the top relevance-scored
context and still puts the correct solved case first on all 10 queries.

## Run it

```bash
cd app && python3 server.py        # http://127.0.0.1:8765
python3 -m unittest discover -s tests -v
cd app && python3 benchmark.py
```

No dependencies. Python 3.10+.

## Connect Meko Cloud

1. Create a free Meko account and a datapack, generate an API key.
2. Copy `.env.example` values into your environment:

```bash
export MEKO_API_KEY=...        # never commit this
export MEKO_DATAPACK_ID=...
export MEKO_MCP_URL=https://mcp.mekodata.ai/mcp
cd app && python3 server.py    # header stats show meko_mirror: true
```

Every memory write, conversation turn, and promotion is then mirrored to
Meko over MCP (`app/meko_client.py`), while the local datapack cache keeps
the demo alive if the network blips. Same code path, governed shared
context in Meko, Postgres-backed datapack underneath.

## Architecture

See `docs/ARCHITECTURE.md`. Short version: `engine.py` (datapack, retrieval
with learning-weighted relevance, three agents, decision traces),
`meko_client.py` (MCP adapter), `seed.py` (synthetic solved cases),
`server.py` (demo UI + JSON API), `benchmark.py` (evidence).

## Data and safety

All demo data is synthetic. No real customer data, no secrets in the repo,
API keys only via environment variables.
