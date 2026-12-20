"""Meko MCP adapter.

Meko is the context layer: one MCP endpoint, governed datapacks holding
conversations, memory, knowledge, artifacts and decision traces.
Set MEKO_API_KEY + MEKO_DATAPACK_ID (+ optional MEKO_MCP_URL) and every
RecallDesk memory/turn/promote is mirrored to Meko. Without them the app
runs on its local datapack cache, so judges can run the demo offline and
the exact same code path lights up against Meko Cloud with two env vars.
No key is ever hard-coded or logged.
"""
from __future__ import annotations

import json
import os
import urllib.request


class MekoClient:
    def __init__(self, url=None, api_key=None, datapack_id=None, timeout=10):
        self.url = url or os.environ.get("MEKO_MCP_URL", "https://mcp.mekodata.ai/mcp")
        self.api_key = api_key or os.environ.get("MEKO_API_KEY", "")
        self.datapack_id = datapack_id or os.environ.get("MEKO_DATAPACK_ID", "")
        self.timeout = timeout
        self._id = 0

    @property
    def enabled(self):
        return bool(self.api_key and self.datapack_id)

    def _call(self, tool, arguments):
        if not self.enabled:
            return {"skipped": "MEKO_API_KEY/MEKO_DATAPACK_ID not set, local datapack only"}
        self._id += 1
        payload = {"jsonrpc": "2.0", "id": self._id, "method": "tools/call",
                   "params": {"name": tool,
                              "arguments": {"datapack_id": self.datapack_id, **arguments}}}
        req = urllib.request.Request(
            self.url, data=json.dumps(payload).encode(),
            headers={"Content-Type": "application/json",
                     "Authorization": f"Bearer {self.api_key}"})
        try:
            with urllib.request.urlopen(req, timeout=self.timeout) as resp:
                return json.loads(resp.read().decode())
        except Exception as exc:  # demo must survive a network blip
            return {"error": f"{type(exc).__name__}: {exc}"}

    def datapack_list(self):
        return self._call("datapack_list", {})

    def memory_add(self, text, agent_id, scope="shared"):
        return self._call("memory_add", {"text": text, "agent_id": agent_id, "scope": scope})

    def memory_search(self, query, agent_id="resolver", top_k=5):
        return self._call("memory_search",
                          {"query": query, "agent_id": agent_id, "top_k": top_k})

    def context_search(self, query, top_k=5):
        return self._call("context_search", {"query": query, "top_k": top_k})

    def memory_promote(self, memory_id):
        return self._call("memory_promote", {"memory_id": memory_id})

    def add_turn(self, conversation_id, role, text):
        return self._call("conversation_add_turn",
                          {"conversation_id": conversation_id, "role": role, "text": text})
