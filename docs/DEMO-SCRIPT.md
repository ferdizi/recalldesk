# Demo script, under 5 minutes (target 90 seconds of talking)

Record the browser at http://127.0.0.1:8765 after `cd app && python3 server.py`.

1. **Hook (0:00)** "Support teams solve the same ticket every week because
   their agents forget. RecallDesk agents share one Meko datapack, so they
   never solve the same ticket twice."
2. **Ticket (0:15)** Show the prefilled webhook ticket. "A customer rotated
   their signing secret and signature verification broke. A human solved
   this exact issue before. Watch the agents remember."
3. **Run (0:25)** Click Run agents. Point at Triage (webhook, normal),
   Resolver draft citing the solved memory with its relevance score, and
   the retrieved hits: shared memory, knowledge, playbook artifact.
4. **Tokens (0:50)** Point at the meter. "We retrieved only the relevant
   context: about 74 percent fewer tokens than stuffing the whole knowledge
   base into the prompt, and the correct case still ranks first. The
   benchmark in the repo reproduces this."
5. **Audit + learn (1:05)** Point at Auditor. "Every decision is traced:
   what was retrieved, what was missing, why this action. The fix is
   promoted into shared memory and the playbook artifact gets a new
   version. The next agent reuses it instantly."
6. **Honesty (1:20)** Click "Try: unknown issue", Run. "When memory has
   nothing relevant, RecallDesk escalates instead of hallucinating. And
   private memories never leak between agents, that is enforced and tested."
7. **Close (1:35)** "Conversations, memory, knowledge, artifacts, learning
   and decision traces, one governed Meko datapack. RecallDesk: agents that
   remember, together."

Upload unlisted/public per hackathon rules only after Gadiel approves.
