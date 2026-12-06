"""Claude Opus as a prompted agent, one fresh headless Claude Code session per episode (owner, 2026-12-03).

    python ia_run_claude.py --split val --first 0 --count 100 --mode agent --tag opus-agent --workers 4
    python ia_run_claude.py --split val --first 0 --count 100 --mode b2 --tag opus-b2 --workers 4
    IA_VERSION=v2 python ia_run_claude.py ... --tag opus-v2-F --info full   # information condition (ia_info.py;
                                            # owner 12/05): text = T (default), prob = P, full = F; agent mode only.
                                            # Same system sentence and block as ia_run_llm.py --info.

Each episode runs `claude -p` in a new empty temp folder with:
  --system-prompt-file   Episode's system prompt, replacing Claude Code's own
  --tools ""             no built-in tools (no shell, no file reads or writes)
  --mcp-config + --strict-mcp-config + --allowedTools
                         only ia_mcp_server.py: the four environment tools of this one scenario (B2 mode: two)
  --setting-sources "", --no-session-persistence, an empty working folder
                         no project or local settings, no CLAUDE.md in reach, nothing saved, nothing resumed.
                         (--bare would also skip the login, so the call fails; it is not used.) Checked 12/03: the
                         context is our system prompt, the user message, and Claude Code's short environment block
                         (platform, date, account email; ~700 tokens). No memory, no other tools.
  --model claude-opus-5-5 --effort medium   (medium = the API default for Opus 5.5)
The user message is Episode's user prompt. Rules and scoring are the API runner's (ia_env.Episode). Differences from
an API call, recorded with each run: the tools reach the model as mcp__ia__<name>; Claude Code may run several tool
calls from one reply (the API runner executes only the first); usage is the subscription's, not billed per token.
Validation numbers are development evidence only.
"""

from __future__ import annotations

import os

os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")

import argparse
import json
import subprocess
import sys
import tempfile
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from ia_common import HERE, RUNS, VERSION
from ia_mcp_server import build_episode

CLAUDE = Path.home() / ".local" / "bin" / ("claude.exe" if os.name == "nt" else "claude")


def run_episode(split: str, sid: str, a) -> dict:
    ep = build_episode(split, sid, a.mode)
    work = Path(tempfile.mkdtemp(prefix="ep-"))       # neutral name: the folder path appears in the environment block
    state = work / "state.json"
    sysfile = work / "system.txt"
    sys_text, user_text = ep.system_prompt(), ep.user_prompt()
    if a.info in ("prob", "full"):                  # conditions P and F, exactly as ia_run_llm.py; T leaves both unchanged
        import ia_info
        from ia_gen import load_scenario
        from ia_table import load_table
        sys_text += " " + ia_info.SYSTEM_SENTENCES[a.info]
        user_text += "\n\n" + ia_info.info_block(load_scenario(split, sid), load_table(split, sid), a.info)
    sysfile.write_text(sys_text, encoding="utf-8")
    cfg = {"mcpServers": {"ia": {"command": sys.executable,
                                 "args": ["-u", str(HERE / "ia_mcp_server.py"), "--split", split, "--sid", sid,
                                          "--mode", a.mode, "--state", str(state)],
                                 "env": {"OPENBLAS_NUM_THREADS": "1", "PYTHONIOENCODING": "utf-8",
                                         "IA_VERSION": VERSION}}}}
    (work / "mcp.json").write_text(json.dumps(cfg), encoding="utf-8")
    allowed = ",".join(f"mcp__ia__{t['function']['name']}" for t in ep.tools())
    cmd = [str(CLAUDE), "-p", "--model", a.model, "--effort", a.effort, "--system-prompt-file", str(sysfile),
           "--tools", "", "--mcp-config", str(work / "mcp.json"), "--strict-mcp-config", "--allowedTools", allowed,
           "--setting-sources", "", "--no-session-persistence", "--output-format", "stream-json", "--verbose"]
    if a.bare:
        cmd.append("--bare")
    t0 = time.perf_counter()
    try:
        proc = subprocess.run(cmd, input=user_text, capture_output=True, text=True, encoding="utf-8",
                              cwd=str(work), timeout=a.timeout)
        out, err, code = proc.stdout, proc.stderr, proc.returncode
    except subprocess.TimeoutExpired as e:
        out, err, code = (e.stdout or ""), (e.stderr or ""), "timeout"
        out = out.decode("utf-8", "replace") if isinstance(out, bytes) else out
    secs = round(time.perf_counter() - t0, 2)
    events = []
    for line in out.splitlines():
        try:
            events.append(json.loads(line))
        except json.JSONDecodeError:
            pass
    final = next((e for e in reversed(events) if e.get("type") == "result"), None)
    turns, multi = [], 0
    for e in events:
        if e.get("type") != "assistant":
            continue
        content = (e.get("message") or {}).get("content") or []
        uses = [c for c in content if c.get("type") == "tool_use"]
        multi += len(uses) > 1
        turns.append({"text": " ".join(c.get("text", "") for c in content if c.get("type") == "text"),
                      "tool_calls": [{"name": u.get("name"), "arguments": u.get("input")} for u in uses]})
    st = json.loads(state.read_text(encoding="utf-8")) if state.exists() else {"calls": [], "done": False}
    # rebuild the episode from the recorded calls (deterministic) and score it; an unfinished one never ordered
    ep2 = build_episode(split, sid, a.mode)
    for c in st["calls"]:
        if c.get("tool") is not None and not ep2.done:
            ep2.call(c["tool"], c.get("args") or {})
    # 12/05: a session cut by the account's spend limit ends with is_error / exit 1 ("You've hit your individual spend
    # limit"). Before the order is placed that is the provider, not the model, so the episode is not scored (not
    # written; a rerun redoes it). After the order is placed the episode is complete and scored as usual. A model that
    # just stops with a text reply ends normally (exit 0, no error) and is still scored as a failure below.
    provider_failed = not ep2.done and (final is None or bool(final.get("is_error")) or code != 0)
    if not ep2.done:
        ep2.fail("reply without a valid tool call" if not provider_failed else "claude session failed")
    res = ep2.result()
    return {"scenario_id": sid, "split": split, "model": a.model, "mode": a.mode, "tag": a.tag, "runner": "claude -p",
            "result": res, "calls": ep2.calls, "turns": turns, "replies_with_several_tool_calls": multi,
            "usage": (final or {}).get("usage"), "session_cost_usd_reported": (final or {}).get("total_cost_usd"),
            "num_turns": (final or {}).get("num_turns"), "final_text": (final or {}).get("result"),
            "exit": code, "stderr_tail": (err or "")[-800:], "provider_failed": bool(provider_failed),
            "seconds": secs, "settings": {"effort": a.effort, "bare": a.bare, "claude_version": a.claude_version,
                                          "tools": "none built-in; MCP ia only", "work_dir": str(work),
                                          "info": a.info, "ia_version": VERSION},
            "system_prompt": sys_text, "user_prompt": user_text}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--split", default="val", choices=["val", "train"])
    ap.add_argument("--first", type=int, default=0)
    ap.add_argument("--count", type=int, default=100)
    ap.add_argument("--mode", default="agent", choices=["agent", "b2"])
    ap.add_argument("--tag", required=True)
    ap.add_argument("--model", default="claude-opus-5-5")
    ap.add_argument("--effort", default="medium")
    ap.add_argument("--workers", type=int, default=4)
    ap.add_argument("--timeout", type=float, default=900)
    ap.add_argument("--bare", action="store_true", help="skips the login too, so the call fails; kept for tests")
    ap.add_argument("--info", default="text", choices=["text", "prob", "full"],
                    help="information condition (ia_info.py): text = T, prob = P (posteriors), full = F (plus the table)")
    a = ap.parse_args()
    if a.info != "text" and a.mode != "agent":
        ap.error("--info prob/full applies to agent mode only")
    a.claude_version = subprocess.run([str(CLAUDE), "--version"], capture_output=True, text=True).stdout.strip()
    out_dir = RUNS / a.tag
    out_dir.mkdir(parents=True, exist_ok=True)
    sids = [f"{a.split}-{i:05d}" for i in range(a.first, a.first + a.count)]
    todo = [s for s in sids if not (out_dir / f"{s}.json").exists()]

    def job(sid):
        rec = run_episode(a.split, sid, a)
        if rec["provider_failed"]:                 # not written: a rerun redoes it
            return f"{sid} session failed (exit {rec['exit']}): {rec['stderr_tail'][-200:]!r}"
        with open(out_dir / f"{sid}.json", "x", encoding="utf-8") as f:
            json.dump(rec, f, indent=1)
        r = rec["result"]
        return (f"{sid} reward {r['reward']:+.3f} asks {r['n_ask']} checks {r['n_check']} previews {r['n_preview']} "
                f"fail {r['failure']} {rec['seconds']}s")

    with ThreadPoolExecutor(max_workers=a.workers) as ex:
        for line in ex.map(job, todo):
            print(line, flush=True)


if __name__ == "__main__":
    main()
