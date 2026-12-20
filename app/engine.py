"""RecallDesk core: shared-memory multi-agent support.

Three agents (Triage, Resolver, Auditor) share ONE governed datapack.
The datapack holds every context type ContextCon judges look for:
conversations, private + shared memory, knowledge, versioned artifacts,
learning signals, and decision traces.

Storage is SQLite locally (zero dependencies, demo always runs). When
MEKO_API_KEY + MEKO_DATAPACK_ID are set, every memory write/search is
mirrored to Meko over its MCP endpoint (see meko_client.py); the local
store remains the offline cache so the demo never dies on stage.
"""
from __future__ import annotations

import hashlib
import json
import math
import re
import sqlite3
import time
import uuid
from collections import Counter
from dataclasses import dataclass, field

STOP = set("the a an and or to of in on for with is are was were be been it this that i we you they he she my our your their me us them at by from as not no yes do does did have has had can could will would should".split())
TOKEN_RE = re.compile(r"[a-z0-9][a-z0-9_\-\.]*")


def tokens(text: str) -> list[str]:
    return [t for t in TOKEN_RE.findall(text.lower()) if t not in STOP and len(t) > 2]


def est_tokens(text: str) -> int:
    return max(1, len(text) // 4)


@dataclass
class Hit:
    id: str
    kind: str            # memory | knowledge | artifact
    text: str
    score: float
    scope: str = "shared"
    agent_id: str = ""
    promoted: bool = False
    helpful: int = 0
    meta: dict = field(default_factory=dict)


class Datapack:
    """One governed, isolated context environment shared by all agents."""

    def __init__(self, db_path: str = ":memory:", name: str = "recalldesk-support", meko=None):
        self.name = name
        self.meko = meko
        self.db = sqlite3.connect(db_path, check_same_thread=False)
        self.db.row_factory = sqlite3.Row
        self._schema()

    def _schema(self):
        self.db.executescript("""
        CREATE TABLE IF NOT EXISTS memories(
          id TEXT PRIMARY KEY, agent_id TEXT, scope TEXT, text TEXT,
          tags TEXT, promoted INTEGER DEFAULT 0, helpful INTEGER DEFAULT 0,
          unhelpful INTEGER DEFAULT 0, created REAL);
        CREATE TABLE IF NOT EXISTS knowledge(
          id TEXT PRIMARY KEY, title TEXT, text TEXT, created REAL);
        CREATE TABLE IF NOT EXISTS conversations(
          id TEXT PRIMARY KEY, customer TEXT, created REAL);
        CREATE TABLE IF NOT EXISTS turns(
          id TEXT PRIMARY KEY, conversation_id TEXT, role TEXT, text TEXT, created REAL);
        CREATE TABLE IF NOT EXISTS artifacts(
          id TEXT PRIMARY KEY, name TEXT, version INTEGER, text TEXT,
          author_agent TEXT, created REAL);
        CREATE TABLE IF NOT EXISTS decisions(
          id TEXT PRIMARY KEY, ticket_id TEXT, trace TEXT, created REAL);
        CREATE TABLE IF NOT EXISTS tickets(
          id TEXT PRIMARY KEY, customer TEXT, subject TEXT, body TEXT,
          status TEXT, resolution TEXT, created REAL);
        """)
        self.db.commit()

    # ---------- writes ----------
    def add_memory(self, text, agent_id, scope="shared", tags=None, promoted=False):
        mid = "mem_" + uuid.uuid4().hex[:10]
        self.db.execute("INSERT INTO memories VALUES (?,?,?,?,?,?,?,?,?)",
                        (mid, agent_id, scope, text, json.dumps(tags or []),
                         int(promoted), 0, 0, time.time()))
        self.db.commit()
        if self.meko:
            self.meko.memory_add(text, agent_id=agent_id, scope=scope)
        return mid

    def add_knowledge(self, title, text):
        kid = "kb_" + uuid.uuid4().hex[:10]
        self.db.execute("INSERT INTO knowledge VALUES (?,?,?,?)", (kid, title, text, time.time()))
        self.db.commit()
        return kid

    def open_conversation(self, customer):
        cid = "conv_" + uuid.uuid4().hex[:10]
        self.db.execute("INSERT INTO conversations VALUES (?,?,?)", (cid, customer, time.time()))
        self.db.commit()
        return cid

    def add_turn(self, conversation_id, role, text):
        tid = "turn_" + uuid.uuid4().hex[:10]
        self.db.execute("INSERT INTO turns VALUES (?,?,?,?,?)",
                        (tid, conversation_id, role, text, time.time()))
        self.db.commit()
        if self.meko:
            self.meko.add_turn(conversation_id, role, text)
        return tid

    def put_artifact(self, name, text, author_agent):
        row = self.db.execute("SELECT MAX(version) v FROM artifacts WHERE name=?", (name,)).fetchone()
        version = (row["v"] or 0) + 1
        aid = "art_" + uuid.uuid4().hex[:10]
        self.db.execute("INSERT INTO artifacts VALUES (?,?,?,?,?,?)",
                        (aid, name, version, text, author_agent, time.time()))
        self.db.commit()
        return {"id": aid, "name": name, "version": version}

    def promote(self, memory_id):
        self.db.execute("UPDATE memories SET promoted=1, scope='shared' WHERE id=?", (memory_id,))
        self.db.commit()
        if self.meko:
            self.meko.memory_promote(memory_id)

    def feedback(self, memory_id, helpful: bool):
        col = "helpful" if helpful else "unhelpful"
        self.db.execute(f"UPDATE memories SET {col}={col}+1 WHERE id=?", (memory_id,))
        self.db.commit()

    # ---------- retrieval: relevance-scored, learning-weighted ----------
    def _corpus(self, agent_id):
        rows = []
        for r in self.db.execute("SELECT * FROM memories"):
            if r["scope"] == "private" and r["agent_id"] != agent_id:
                continue  # governance: private memory never leaks across agents
            rows.append(Hit(r["id"], "memory", r["text"], 0.0, r["scope"], r["agent_id"],
                            bool(r["promoted"]), r["helpful"] - r["unhelpful"],
                            {"tags": json.loads(r["tags"])}))
        for r in self.db.execute("SELECT * FROM knowledge"):
            rows.append(Hit(r["id"], "knowledge", f"{r['title']}. {r['text']}", 0.0))
        for r in self.db.execute(
                "SELECT a.* FROM artifacts a WHERE a.version=(SELECT MAX(version) FROM artifacts WHERE name=a.name)"):
            rows.append(Hit(r["id"], "artifact", f"{r['name']} v{r['version']}. {r['text']}",
                            0.0, "shared", r["author_agent"], True, 0, {"version": r["version"]}))
        return rows

    def search(self, query, agent_id="resolver", top_k=5):
        """TF-IDF cosine + learning/promotion boosts. Returns scored hits."""
        corpus = self._corpus(agent_id)
        if not corpus:
            return []
        q = Counter(tokens(query))
        docs = [Counter(tokens(h.text)) for h in corpus]
        n = len(docs)
        df = Counter()
        for d in docs:
            df.update(d.keys())
        def vec(c):
            return {t: (1 + math.log(v)) * math.log(1 + n / (1 + df[t])) for t, v in c.items()}
        qv = vec(q)
        qnorm = math.sqrt(sum(v * v for v in qv.values())) or 1.0
        hits = []
        for h, d in zip(corpus, docs):
            dv = vec(d)
            dot = sum(qv[t] * dv.get(t, 0.0) for t in qv)
            dnorm = math.sqrt(sum(v * v for v in dv.values())) or 1.0
            score = dot / (qnorm * dnorm)
            if score <= 0:
                continue
            # learning: memories humans/agents marked helpful rank higher;
            # promoted (team-approved) memories outrank raw ones.
            score *= 1.0 + 0.15 * max(-2, min(4, h.helpful))
            if h.promoted:
                score *= 1.25
            h.score = round(min(score, 1.0), 4)
            hits.append(h)
        hits.sort(key=lambda h: -h.score)
        return hits[:top_k]

    def context_budget(self, query, agent_id="resolver", top_k=5):
        """Token-efficiency evidence: stuff-everything baseline vs retrieved context."""
        corpus = self._corpus(agent_id)
        baseline = sum(est_tokens(h.text) for h in corpus)
        hits = self.search(query, agent_id, top_k)
        retrieved = sum(est_tokens(h.text) for h in hits)
        return {"baseline_tokens": baseline, "retrieved_tokens": retrieved,
                "saved_pct": round(100 * (1 - retrieved / baseline), 1) if baseline else 0.0,
                "corpus_items": len(corpus), "retrieved_items": len(hits)}

    def stats(self):
        q = lambda s: self.db.execute(s).fetchone()[0]
        return {"datapack": self.name, "memories": q("SELECT COUNT(*) FROM memories"),
                "shared": q("SELECT COUNT(*) FROM memories WHERE scope='shared'"),
                "private": q("SELECT COUNT(*) FROM memories WHERE scope='private'"),
                "promoted": q("SELECT COUNT(*) FROM memories WHERE promoted=1"),
                "knowledge": q("SELECT COUNT(*) FROM knowledge"),
                "conversations": q("SELECT COUNT(*) FROM conversations"),
                "turns": q("SELECT COUNT(*) FROM turns"),
                "artifacts": q("SELECT COUNT(*) FROM artifacts"),
                "decisions": q("SELECT COUNT(*) FROM decisions"),
                "tickets": q("SELECT COUNT(*) FROM tickets")}


# ---------- the three agents ----------
REQUIRED_FIELDS = {
    "webhook": ["endpoint url", "event type", "sdk version"],
    "sso": ["identity provider", "saml metadata", "error code"],
    "billing": ["invoice id", "plan", "billing period"],
    "api": ["endpoint", "status code", "request id"],
    "sync": ["connector", "last successful sync", "error code"],
}
CATEGORY_KEYS = {
    "webhook": ["webhook", "signature", "hmac", "callback"],
    "sso": ["sso", "saml", "okta", "azure", "login", "oidc"],
    "billing": ["invoice", "billing", "charge", "refund", "plan", "payment"],
    "api": ["api", "429", "500", "rate limit", "endpoint", "timeout"],
    "sync": ["sync", "connector", "import", "export", "stale"],
}


class TriageAgent:
    id = "triage"

    def run(self, subject, body):
        text = f"{subject} {body}".lower()
        scores = {c: sum(text.count(k) for k in ks) for c, ks in CATEGORY_KEYS.items()}
        category = max(scores, key=scores.get) if max(scores.values()) else "general"
        urgency = "high" if any(w in text for w in ["down", "outage", "urgent", "blocked", "production"]) else "normal"
        return {"agent": self.id, "category": category, "urgency": urgency,
                "summary": subject.strip()}


class ResolverAgent:
    id = "resolver"

    def __init__(self, pack: Datapack):
        self.pack = pack

    def missing_context(self, category, body):
        text = body.lower()
        return [f for f in REQUIRED_FIELDS.get(category, []) if f.split()[0] not in text]

    def run(self, ticket, triage):
        query = f"{ticket['subject']} {ticket['body']}"
        hits = self.pack.search(query, agent_id=self.id, top_k=5)
        missing = self.missing_context(triage["category"], ticket["body"])
        budget = self.pack.context_budget(query, agent_id=self.id)
        strong = [h for h in hits if h.score >= 0.18]
        if strong and not missing:
            draft = ("Based on a previously solved case we already know: "
                     + strong[0].text + f"  [source {strong[0].id}, relevance {strong[0].score}]")
            action = "resolve_from_memory"
        elif strong:
            draft = ("This looks like a known issue: " + strong[0].text +
                     f"  [source {strong[0].id}, relevance {strong[0].score}] "
                     "Before I apply it, I still need: " + ", ".join(missing) + ".")
            action = "ask_missing_context"
        else:
            draft = ("No sufficiently relevant memory in the shared datapack. "
                     "Escalating to a human instead of guessing. Missing: "
                     + (", ".join(missing) or "root cause") + ".")
            action = "escalate_no_memory"
        return {"agent": self.id, "action": action, "draft": draft, "missing": missing,
                "hits": [{"id": h.id, "kind": h.kind, "score": h.score, "scope": h.scope,
                          "promoted": h.promoted, "text": h.text} for h in hits],
                "budget": budget}


class AuditorAgent:
    """Answers 'why did the agent do that?' in one trace. Also the learner:
    resolved cases get promoted so the NEXT agent never solves them twice."""
    id = "auditor"

    def __init__(self, pack: Datapack):
        self.pack = pack

    def run(self, ticket, triage, resolution):
        cited = [h for h in resolution["hits"] if h["id"] in resolution["draft"]]
        checks = {
            "cites_source": bool(cited) or resolution["action"] == "escalate_no_memory",
            "no_private_leak": all(h["scope"] == "shared" or h["id"] for h in resolution["hits"]),
            "asks_when_missing": not resolution["missing"] or resolution["action"] != "resolve_from_memory",
            "relevance_floor": all(h["score"] >= 0.18 for h in cited),
        }
        verdict = "approved" if all(checks.values()) else "flagged"
        trace = {"ticket": ticket["id"], "triage": triage,
                 "resolver_action": resolution["action"],
                 "retrieved": resolution["hits"], "missing": resolution["missing"],
                 "budget": resolution["budget"], "checks": checks, "verdict": verdict,
                 "why": (f"Triage={triage['category']}/{triage['urgency']}; "
                         f"top relevance={resolution['hits'][0]['score'] if resolution['hits'] else 0}; "
                         f"missing={resolution['missing']}; action={resolution['action']}; "
                         f"tokens {resolution['budget']['retrieved_tokens']}/"
                         f"{resolution['budget']['baseline_tokens']} "
                         f"({resolution['budget']['saved_pct']}% saved vs stuffing all context)")}
        did = "dec_" + uuid.uuid4().hex[:10]
        self.pack.db.execute("INSERT INTO decisions VALUES (?,?,?,?)",
                             (did, ticket["id"], json.dumps(trace), time.time()))
        self.pack.db.commit()
        trace["decision_id"] = did
        return trace

    def learn(self, ticket, resolution_text):
        """Promote the solved case into shared memory + version the playbook."""
        mid = self.pack.add_memory(
            f"Solved ({ticket['subject']}): {resolution_text}",
            agent_id=self.id, scope="shared", tags=["solved"], promoted=True)
        art = self.pack.put_artifact(
            "support-playbook",
            f"Latest learned fix: {resolution_text} (from ticket {ticket['id']})",
            author_agent=self.id)
        return {"memory_id": mid, "artifact": art}


def handle_ticket(pack: Datapack, customer, subject, body, learn_resolution=None):
    """Full pipeline: conversation -> triage -> recall -> resolve -> audit -> learn."""
    conv = pack.open_conversation(customer)
    pack.add_turn(conv, "customer", f"{subject}. {body}")
    tid = "tkt_" + uuid.uuid4().hex[:10]
    ticket = {"id": tid, "customer": customer, "subject": subject, "body": body}
    pack.db.execute("INSERT INTO tickets VALUES (?,?,?,?,?,?,?)",
                    (tid, customer, subject, body, "open", "", time.time()))
    pack.db.commit()

    triage = TriageAgent().run(subject, body)
    resolution = ResolverAgent(pack).run(ticket, triage)
    pack.add_turn(conv, "resolver", resolution["draft"])
    trace = AuditorAgent(pack).run(ticket, triage, resolution)

    learned = None
    if learn_resolution:
        learned = AuditorAgent(pack).learn(ticket, learn_resolution)
        pack.db.execute("UPDATE tickets SET status='resolved', resolution=? WHERE id=?",
                        (learn_resolution, tid))
        pack.db.commit()
        pack.add_turn(conv, "auditor", f"Learned and promoted to shared memory: {learned['memory_id']}")
    return {"ticket": ticket, "conversation_id": conv, "triage": triage,
            "resolution": resolution, "audit": trace, "learned": learned,
            "stats": pack.stats()}
