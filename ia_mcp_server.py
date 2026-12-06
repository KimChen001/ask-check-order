"""Minimal MCP stdio server: the four environment tools for ONE episode (used by ia_run_claude.py).

    python ia_mcp_server.py --split val --sid val-00000 --mode agent --state <path.json>

JSON-RPC 2.0, one message per line on stdin/stdout (MCP stdio transport): initialize, tools/list, tools/call, ping.
Each tools/call goes to ia_env.Episode.call (or the B2 episode without ask/check), so the rules are the same as in the
API runner: at most 8 calls, previews at most 3, a call that cannot be parsed ends the episode with no order. After
every call the episode state (calls, and the scored result once the episode is over) is written to --state, which the
driver reads when the claude process exits. Nothing else is printed to stdout; diagnostics go to stderr.
"""

from __future__ import annotations

import os

os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")

import argparse
import json
import sys

from ia_env import Episode
from ia_gen import load_scenario
from ia_table import load_table


def build_episode(split: str, sid: str, mode: str):
    scn, tab = load_scenario(split, sid), load_table(split, sid)
    if mode == "b2":
        from ia_run_llm import B2Episode
        return B2Episode(scn, tab)
    return Episode(scn, tab)


def save(ep, path: str) -> None:
    rec = {"calls": ep.calls, "done": ep.done, "result": ep.result() if ep.done else None}
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(rec, f, indent=1)
    os.replace(tmp, path)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--split", required=True)
    ap.add_argument("--sid", required=True)
    ap.add_argument("--mode", default="agent", choices=["agent", "b2"])
    ap.add_argument("--state", required=True)
    a = ap.parse_args()
    ep = build_episode(a.split, a.sid, a.mode)
    tools = [{"name": t["function"]["name"], "description": t["function"]["description"],
              "inputSchema": t["function"]["parameters"]} for t in ep.tools()]
    save(ep, a.state)

    def reply(mid, result=None, error=None):
        msg = {"jsonrpc": "2.0", "id": mid}
        if error is not None:
            msg["error"] = error
        else:
            msg["result"] = result
        sys.stdout.write(json.dumps(msg) + "\n")
        sys.stdout.flush()

    for line in sys.stdin:
        line = line.strip()
        if not line:
            continue
        try:
            req = json.loads(line)
        except json.JSONDecodeError:
            continue
        method, mid = req.get("method"), req.get("id")
        if mid is None:                       # a notification (e.g. notifications/initialized): no reply
            continue
        if method == "initialize":
            pv = (req.get("params") or {}).get("protocolVersion", "2025-06-18")
            reply(mid, {"protocolVersion": pv, "capabilities": {"tools": {"listChanged": False}},
                        "serverInfo": {"name": "ia-env", "version": "1.0"}})
        elif method == "ping":
            reply(mid, {})
        elif method == "tools/list":
            reply(mid, {"tools": tools})
        elif method == "tools/call":
            p = req.get("params") or {}
            name, args = p.get("name", ""), p.get("arguments") or {}
            if ep.done:
                text = "The episode is over."
            else:
                text = ep.call(name, args)
                save(ep, a.state)
            reply(mid, {"content": [{"type": "text", "text": text}], "isError": False})
        else:
            reply(mid, error={"code": -32601, "message": f"method not found: {method}"})


if __name__ == "__main__":
    main()
