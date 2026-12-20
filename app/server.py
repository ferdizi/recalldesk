"""RecallDesk web demo. Stdlib only: python3 server.py  ->  http://127.0.0.1:8765"""
import json
import os
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from engine import Datapack, handle_ticket
from meko_client import MekoClient
from seed import seed

MEKO = MekoClient()
PACK = seed(Datapack(os.environ.get("RECALLDESK_DB", ":memory:"), meko=MEKO if MEKO.enabled else None))

PAGE = r"""<!doctype html><html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>RecallDesk - agents that never solve the same ticket twice</title>
<style>
:root{--bg:#0b1020;--card:#141b33;--ink:#e8ecf8;--mut:#93a0c4;--acc:#5eead4;--acc2:#fbbf24;--bad:#f87171}
*{box-sizing:border-box}body{margin:0;font-family:system-ui,Segoe UI,Roboto,sans-serif;background:var(--bg);color:var(--ink)}
header{padding:28px 32px 8px}h1{margin:0;font-size:34px}h1 span{color:var(--acc)}
.sub{color:var(--mut);max-width:820px;line-height:1.5}
main{display:grid;grid-template-columns:380px 1fr;gap:18px;padding:20px 32px 40px}
@media(max-width:900px){main{grid-template-columns:1fr}}
.card{background:var(--card);border:1px solid #26315c;border-radius:14px;padding:18px}
label{font-size:12px;color:var(--mut);text-transform:uppercase;letter-spacing:.08em}
input,textarea{width:100%;margin:6px 0 14px;padding:10px;border-radius:8px;border:1px solid #33417a;background:#0d1430;color:var(--ink)}
button{background:var(--acc);color:#04241e;border:0;border-radius:9px;padding:11px 16px;font-weight:700;cursor:pointer}
button.ghost{background:transparent;color:var(--acc);border:1px solid var(--acc);margin-left:8px}
.agent{display:flex;gap:12px;margin:14px 0}.dot{width:38px;height:38px;border-radius:50%;flex:none;display:grid;place-items:center;font-weight:800;background:#1e2a52}
.agent b{color:var(--acc)}.mut{color:var(--mut);font-size:14px;line-height:1.55}
.hit{border-left:3px solid var(--acc);padding:8px 12px;margin:8px 0;background:#0d1430;border-radius:0 8px 8px 0}
.score{color:var(--acc2);font-weight:700}.pill{display:inline-block;padding:2px 9px;border-radius:99px;background:#1e2a52;font-size:12px;margin-right:6px}
.meter{height:10px;background:#0d1430;border-radius:99px;overflow:hidden}.meter i{display:block;height:100%;background:var(--acc)}
pre{white-space:pre-wrap;background:#0d1430;padding:12px;border-radius:8px;font-size:13px;line-height:1.5}
.stats{display:flex;flex-wrap:wrap;gap:8px}.stats div{background:#0d1430;border-radius:9px;padding:8px 12px;font-size:13px}
</style></head><body>
<header><h1>Recall<span>Desk</span></h1>
<p class="sub">Three support agents, one shared Meko datapack. Triage classifies, Resolver recalls
what the team already solved (with relevance scores and missing-context checks), Auditor traces
every decision and promotes the fix so no agent ever solves the same ticket twice.</p>
<div class="stats" id="stats"></div></header>
<main>
<section class="card"><h3>New ticket</h3>
<label>Customer</label><input id="customer" value="Globex">
<label>Subject</label><input id="subject" value="Webhook signature verification failing after we rotated the secret">
<label>Body</label><textarea id="body" rows="6">Since rotating our webhook signing secret yesterday every delivery fails signature verification. Endpoint url is https://api.globex.example/hooks, event type invoice.paid, sdk version 4.2. We verify the HMAC over the JSON we parsed.</textarea>
<label>Resolution learned (optional, teaches the datapack)</label>
<textarea id="learn" rows="3">Verify HMAC over the raw body bytes, accept both old and new secret for 24h after rotation.</textarea>
<button onclick="run()">Run agents</button>
<button class="ghost" onclick="preset2()">Try: unknown issue</button>
<p class="mut">Demo data is synthetic. Private memories of one agent never leak to another.
Set MEKO_API_KEY + MEKO_DATAPACK_ID to mirror everything into Meko Cloud.</p></section>
<section class="card"><h3>Agent pipeline</h3><div id="out"><p class="mut">Run a ticket to see recall, relevance, missing context, token savings and the audit trace.</p></div></section>
</main>
<script>
const $=id=>document.getElementById(id);
async function stats(){const s=await(await fetch('/api/stats')).json();
 $('stats').innerHTML=Object.entries(s).map(([k,v])=>`<div>${k}: <b>${v}</b></div>`).join('')}
function preset2(){$('subject').value='Printer on floor 3 keeps jamming';
 $('body').value='The office printer jams every morning and nobody can print labels.';$('learn').value=''}
async function run(){
 const payload={customer:$('customer').value,subject:$('subject').value,body:$('body').value,
   learn_resolution:$('learn').value||null};
 const r=await(await fetch('/api/ticket',{method:'POST',headers:{'Content-Type':'application/json'},
   body:JSON.stringify(payload)})).json();
 const hits=r.resolution.hits.map(h=>`<div class="hit"><span class="score">${h.score}</span>
   <span class="pill">${h.kind}</span><span class="pill">${h.scope}</span>${h.promoted?'<span class="pill">promoted</span>':''}
   <div class="mut">${h.text}</div><div class="mut">${h.id}</div></div>`).join('');
 $('out').innerHTML=`
 <div class="agent"><div class="dot">T</div><div><b>Triage</b>
   <div class="mut">category=${r.triage.category} urgency=${r.triage.urgency}</div></div></div>
 <div class="agent"><div class="dot">R</div><div><b>Resolver</b> <span class="pill">${r.resolution.action}</span>
   <div class="mut">${r.resolution.draft}</div>
   <div class="mut">Missing context: ${r.resolution.missing.join(', ')||'none'}</div>${hits}
   <div class="mut">Context tokens: ${r.resolution.budget.retrieved_tokens} retrieved vs
   ${r.resolution.budget.baseline_tokens} stuffing everything
   (<b>${r.resolution.budget.saved_pct}% saved</b>)</div>
   <div class="meter"><i style="width:${r.resolution.budget.saved_pct}%"></i></div></div></div>
 <div class="agent"><div class="dot">A</div><div><b>Auditor</b> <span class="pill">${r.audit.verdict}</span>
   <pre>${r.audit.why}\nchecks: ${JSON.stringify(r.audit.checks)}</pre>
   ${r.learned?`<div class="mut">Learned -> promoted memory ${r.learned.memory_id},
     playbook artifact v${r.learned.artifact.version}. The next agent reuses this instantly.</div>`:''}
 </div></div>`;
 stats();
}
stats();
</script></body></html>"""


class Handler(BaseHTTPRequestHandler):
    def _send(self, code, body, ctype="application/json"):
        data = body.encode() if isinstance(body, str) else json.dumps(body).encode()
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        if self.path == "/":
            self._send(200, PAGE, "text/html; charset=utf-8")
        elif self.path == "/api/stats":
            self._send(200, {**PACK.stats(), "meko_mirror": MEKO.enabled})
        elif self.path == "/api/health":
            self._send(200, {"ok": True, "meko_mirror": MEKO.enabled})
        else:
            self._send(404, {"error": "not found"})

    def do_POST(self):
        if self.path != "/api/ticket":
            return self._send(404, {"error": "not found"})
        try:
            payload = json.loads(self.rfile.read(int(self.headers.get("Content-Length", 0))))
            result = handle_ticket(PACK, payload.get("customer", "demo"),
                                   payload["subject"], payload["body"],
                                   payload.get("learn_resolution"))
            self._send(200, result)
        except Exception as exc:
            self._send(400, {"error": f"{type(exc).__name__}: {exc}"})

    def log_message(self, *args):
        pass


if __name__ == "__main__":
    port = int(os.environ.get("PORT", "8765"))
    print(f"RecallDesk on http://127.0.0.1:{port}  meko_mirror={MEKO.enabled}")
    ThreadingHTTPServer(("127.0.0.1", port), Handler).serve_forever()
