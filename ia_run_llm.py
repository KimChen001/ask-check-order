"""Run a language-model agent through the environment on an OpenAI-compatible endpoint (vLLM on ORCD).

    python ia_run_llm.py --split val --first 0 --count 100 --model Qwen3-4B-Instruct-2507 \
        --base-url http://127.0.0.1:18xxx/v1 --tag pre4b --workers 16
    python ia_run_llm.py ... --mode b2      # B2: no ask / check tools (preview + place only)
    python ia_run_llm.py --provider parley --model claude-opus-5-5 --tag opus-agent --spend-cap 60 ...
                                            # frontier reference through MIT Parley (paid; owner approved 12/03)
    python ia_run_llm.py --provider opencode --model gpt-6-luna --tag gpt6-agent ...
                                            # owner's OpenCode Go plan (.local/opencode-go.env; owner asked 12/03)
    python ia_run_llm.py ... --info full    # information condition F (ia_info.py; owner 12/05); default T = text;
                                            # --info prob = condition P (posteriors only; owner 12/05 ~15:05)

Modes: agent (all four tools; "the pre-training agent"), b2 (preview_plan + place_order only; design B2),
agent-nopreview (ask / check / place, no preview_plan: the first ablation's evaluation, design section 9), b1 (one call,
no tools, the model writes the quantities; design B1, ia_b1.py; use --max-tokens 4096). One episode
per scenario, at most 8 tool calls; a reply without a tool call, or a call that cannot be parsed, ends the episode with
no order (design 3.3). Only the first tool call of a reply is executed; any others get a fixed "ignored" reply.
Transcripts, token counts and results go to runs/<tag>/<scenario_id>.json (never overwritten; a rerun skips them).
Numbers from the validation split are development evidence only.
"""

from __future__ import annotations

import os

os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")

import argparse
import json
import threading
import time
import uuid
from concurrent.futures import ThreadPoolExecutor

import requests

from ia_common import HERE, RUNS
from ia_env import Episode
from ia_gen import load_scenario
from ia_table import load_table


class B2Episode(Episode):
    """Design B2: the same episode without ask_buyer and check_records."""

    def tools(self):
        return [t for t in super().tools() if t["function"]["name"] in ("preview_plan", "place_order")]

    def system_prompt(self) -> str:
        s = super().system_prompt()
        start = s.index("Tools (call exactly one per turn):")
        end = s.index("- preview_plan") if self.preview_enabled else s.index("- place_order")
        s = s[:start] + "Tools (call exactly one per turn):\n" + s[end:]
        return (s.replace("Your score is minus (regret as a share of the best achievable expected cost) minus the costs "
                          "of your questions and checks.", "Your score is minus regret as a share of the best "
                          "achievable expected cost.")
                 .replace(" Ask or check only when the answer could change the order by more than it costs.", "")
                 .replace("The buyer knows whether there is a key item and how firm the budget is, but may not mention "
                          "either.", "You cannot ask the buyer or check records in this setting; decide from the "
                          "message."))

    def call(self, name, args):
        if name in ("ask_buyer", "check_records"):
            return self.fail(f"unknown tool {name!r}")
        return super().call(name, args)


class SpendCap(RuntimeError):
    pass


class ProviderDown(RuntimeError):
    """The endpoint kept failing (budget, outage). The episode is not written, so a rerun redoes it."""


_SPEND = {"usd": 0.0}
_SPEND_LOCK = threading.Lock()


def _read_env(path) -> dict:
    out = {}
    for line in open(path, encoding="utf-8"):
        line = line.strip()
        if line and not line.startswith("#") and "=" in line:
            k, v = line.split("=", 1)
            out[k.strip()] = v.strip().strip('"').strip("'")
    return out


def parley_settings() -> tuple[str, str]:
    """MIT Parley (OpenAI-compatible chat completions) from .local/ai-provider.parley.env, as the misread harness
    does. The key stays in memory and is never printed or written."""
    env = _read_env(HERE.parents[1] / "ai-provider.parley.env")
    url = env["FLOWCHAIN_AI_PROVIDER_ENDPOINT"]
    if "parley.api.mit.edu" not in url:
        raise RuntimeError("ai-provider.parley.env does not point at Parley")
    return url, env["FLOWCHAIN_AI_PROVIDER_API_KEY"]


def opencode_settings() -> tuple[str, str]:
    """The owner's OpenCode Go plan (OpenAI-compatible) from .local/opencode-go.env; the model comes from --model.
    The key stays in memory and is never printed or written."""
    env = _read_env(HERE.parents[1] / "opencode-go.env")
    url = env["FLOWCHAIN_AI_PROVIDER_ENDPOINT"]
    if "opencode.ai" not in url:
        raise RuntimeError("opencode-go.env does not point at opencode.ai")
    return url, env["FLOWCHAIN_AI_PROVIDER_API_KEY"]


def cost_usd(usage: dict, price_in: float, price_out: float) -> float:
    """Billed cost of one response (misread llm._cost): Parley's Claude route reports uncached input in prompt_tokens
    with cache writes (1.25x) and reads (0.1x) in prompt_tokens_details; OpenAI-style routes report cached_tokens."""
    det = usage.get("prompt_tokens_details") or {}
    pt = int(usage.get("prompt_tokens", 0) or 0)
    if "cache_write_input_tokens" in det or "cache_read_input_tokens" in det:
        unc, w, r = pt, int(det.get("cache_write_input_tokens", 0) or 0), int(det.get("cache_read_input_tokens", 0) or 0)
    else:
        r = int(det.get("cached_tokens", 0) or 0)
        unc, w = max(pt - r, 0), 0
    out = int(usage.get("completion_tokens", 0) or 0)
    return (unc * price_in + w * 1.25 * price_in + r * 0.1 * price_in + out * price_out) / 1e6


def chat(a, body: dict, retries: int = 4, session: str = "") -> dict:
    if a.provider in ("parley", "opencode"):
        url, key = a._remote
        headers = {"Authorization": f"Bearer {key}", "Content-Type": "application/json"}
        if a.provider == "opencode":                # OpenCode asks for one stable session id per conversation
            headers["x-opencode-session"] = session
    else:
        url, headers = a.base_url.rstrip("/") + "/chat/completions", {}
    last = None
    for k in range(retries):
        with _SPEND_LOCK:
            if _SPEND["usd"] >= a.spend_cap:
                raise SpendCap(f"spend cap ${a.spend_cap:.2f} reached (${_SPEND['usd']:.2f})")
        try:
            r = requests.post(url, headers=headers, json=body, timeout=a.timeout)
            data = None
            try:
                data = r.json()
            except ValueError:
                pass
            usage = (data or {}).get("usage") if isinstance(data, dict) else None
            if isinstance(usage, dict):
                with _SPEND_LOCK:
                    _SPEND["usd"] += cost_usd(usage, a.price_in, a.price_out)
            if r.status_code == 200 and isinstance(data, dict) and data.get("choices"):
                return data
            last = f"HTTP {r.status_code}: {r.text[:300]}"
            if r.status_code in (400, 401, 403, 404):
                break
        except requests.RequestException as e:
            last = f"{type(e).__name__}: {e}"
        time.sleep(3 * (k + 1))
    raise RuntimeError(last)


def run_b1(scn: dict, tab: dict, a) -> dict:
    """Design B1: one call, no tools; the model writes the quantities (ia_b1.py scores them)."""
    import ia_b1
    msgs = [{"role": "system", "content": ia_b1.system_prompt(scn)}, {"role": "user", "content": ia_b1.user_prompt(scn, tab)}]
    extra = json.loads(a.extra_body) if a.extra_body else {}
    body = {"model": a.model, "messages": msgs, "max_tokens": a.max_tokens, **extra}
    if a.provider != "parley" and not a.no_sampling:
        body["temperature"] = a.temperature
        if a.top_p is not None:
            body["top_p"] = a.top_p
    t0 = time.perf_counter()
    try:
        resp = chat(a, body, session=str(uuid.uuid4()))
    except SpendCap:
        raise
    except RuntimeError as e:
        raise ProviderDown(str(e)) from e
    u = resp.get("usage") or {}
    usage = {"prompt_tokens": int(u.get("prompt_tokens", 0) or 0), "completion_tokens": int(u.get("completion_tokens", 0) or 0),
             "usd": cost_usd(u, a.price_in, a.price_out)}
    choice = resp["choices"][0]
    m = choice["message"]
    content = m.get("content") or ""
    skus = [it["sku"] for it in scn["items"]]
    parsed = ia_b1.parse_order(content, skus)
    if parsed["failure"] and choice.get("finish_reason") == "length":
        parsed["failure"] += " (length limit)"
    res = ia_b1.score(scn, tab, parsed["q_raw"])
    if parsed["failure"]:
        res["failure"] = parsed["failure"]
    turns = [{"content": content, "reasoning": m.get("reasoning_content") or m.get("reasoning"),
              "finish_reason": choice.get("finish_reason"), "tool_calls": []}]
    return {"scenario_id": scn["scenario_id"], "split": scn["split"], "model": a.model, "mode": "b1", "tag": a.tag,
            "result": res, "calls": [], "b1": {**parsed}, "turns": turns, "usage": usage,
            "seconds": round(time.perf_counter() - t0, 2),
            "settings": {"provider": a.provider,
                         "temperature": None if a.provider == "parley" or a.no_sampling else a.temperature,
                         "top_p": None if a.provider == "parley" or a.no_sampling else a.top_p,
                         "max_tokens": a.max_tokens, "extra_body": extra, "prices_per_1M": [a.price_in, a.price_out]},
            "system_prompt": msgs[0]["content"], "user_prompt": msgs[1]["content"]}


def run_one(scn: dict, tab: dict, a) -> dict:
    if a.mode == "b1":
        return run_b1(scn, tab, a)
    ep = B2Episode(scn, tab) if a.mode == "b2" else Episode(scn, tab, preview=a.mode != "agent-nopreview")
    msgs = [{"role": "system", "content": ep.system_prompt()}, {"role": "user", "content": ep.user_prompt()}]
    if a.info in ("prob", "full"):                  # conditions P and F (ia_info.py); T leaves both messages unchanged
        import ia_info
        msgs[0]["content"] += " " + ia_info.SYSTEM_SENTENCES[a.info]
        msgs[1]["content"] += "\n\n" + ia_info.info_block(scn, tab, a.info)
    turns, usage = [], {"prompt_tokens": 0, "completion_tokens": 0, "usd": 0.0}
    t0 = time.perf_counter()
    extra = json.loads(a.extra_body) if a.extra_body else {}
    session = str(uuid.uuid4())
    while not ep.done:
        if len(turns) >= ep.max_calls + 2:
            ep.fail("too many turns")
            break
        body = {"model": a.model, "messages": msgs, "tools": ep.tools(), "tool_choice": "auto",
                "max_tokens": a.max_tokens, **extra}
        if a.provider != "parley" and not a.no_sampling:   # Claude Opus 5.5 rejects sampling parameters: send none
            body["temperature"] = a.temperature
            if a.top_p is not None:
                body["top_p"] = a.top_p
        try:
            resp = chat(a, body, session=session)
        except SpendCap:
            raise
        except RuntimeError as e:                  # the provider failed, not the agent: the episode is not scored
            raise ProviderDown(str(e)) from e
        for kk in ("prompt_tokens", "completion_tokens"):
            usage[kk] += int((resp.get("usage") or {}).get(kk, 0) or 0)
        usage["usd"] += cost_usd(resp.get("usage") or {}, a.price_in, a.price_out)
        choice = resp["choices"][0]
        m = choice["message"]
        content = m.get("content") or ""
        reasoning = m.get("reasoning_content") or m.get("reasoning")
        calls = m.get("tool_calls") or []
        turn = {"content": content, "reasoning": reasoning, "finish_reason": choice.get("finish_reason"),
                "tool_calls": [{"name": c["function"]["name"], "arguments": c["function"].get("arguments")} for c in calls]}
        turns.append(turn)
        if not calls:
            ep.fail("reply without a tool call" + (" (length limit)" if choice.get("finish_reason") == "length" else ""))
            break
        amsg = {"role": "assistant", "content": content, "tool_calls": calls}
        if reasoning and a.send_reasoning:
            amsg["reasoning_content"] = reasoning
        msgs.append(amsg)
        first = calls[0]
        reply = ep.call(first["function"]["name"], first["function"].get("arguments") or "{}")
        turn["reply"] = reply
        msgs.append({"role": "tool", "tool_call_id": first.get("id", "call_0"), "content": reply})
        for extra_call in calls[1:]:
            msgs.append({"role": "tool", "tool_call_id": extra_call.get("id", "call_x"),
                         "content": "Ignored: call one tool per turn."})
    res = ep.result()
    return {"scenario_id": scn["scenario_id"], "split": scn["split"], "model": a.model, "mode": a.mode, "tag": a.tag,
            "result": res, "calls": ep.calls, "turns": turns, "usage": usage, "seconds": round(time.perf_counter() - t0, 2),
            "settings": {"provider": a.provider,
                         "temperature": None if a.provider == "parley" or a.no_sampling else a.temperature,
                         "top_p": None if a.provider == "parley" or a.no_sampling else a.top_p,
                         "max_tokens": a.max_tokens,
                         "extra_body": extra, "send_reasoning": a.send_reasoning, "info": a.info,
                         "prices_per_1M": [a.price_in, a.price_out]},
            "system_prompt": msgs[0]["content"], "user_prompt": msgs[1]["content"]}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--split", default="val", choices=["val", "train"])
    ap.add_argument("--first", type=int, default=0)
    ap.add_argument("--count", type=int, default=100)
    ap.add_argument("--model", required=True)
    ap.add_argument("--provider", default="openai-compatible", choices=["openai-compatible", "parley", "opencode"])
    ap.add_argument("--no-sampling", action="store_true", help="send no temperature/top_p (models that reject them)")
    ap.add_argument("--base-url", default="", help="openai-compatible: e.g. http://127.0.0.1:20123/v1")
    ap.add_argument("--price-in", type=float, default=0.0, help="$ per 1M input tokens (parley Opus 5.5: 4)")
    ap.add_argument("--price-out", type=float, default=0.0, help="$ per 1M output tokens (parley Opus 5.5: 20)")
    ap.add_argument("--spend-cap", type=float, default=float("inf"), help="stop new calls once this many $ are billed")
    ap.add_argument("--tag", required=True)
    ap.add_argument("--mode", default="agent", choices=["agent", "b2", "agent-nopreview", "b1"])
    ap.add_argument("--workers", type=int, default=16)
    ap.add_argument("--max-tokens", type=int, default=2048)
    ap.add_argument("--temperature", type=float, default=0.0)
    ap.add_argument("--top-p", type=float, default=None)
    ap.add_argument("--timeout", type=float, default=900)
    ap.add_argument("--extra-body", default="", help='JSON, e.g. {"chat_template_kwargs": {"enable_thinking": false}}')
    ap.add_argument("--send-reasoning", action="store_true", help="send reasoning_content back between tool turns")
    ap.add_argument("--info", default="text", choices=["text", "prob", "full"],
                    help="information condition (ia_info.py): text = T, the prompt unchanged; prob = P, plus the "
                         "posteriors; full = F, plus the posteriors and the outcome table (P and F: agent mode only)")
    a = ap.parse_args()
    if a.info != "text" and a.mode != "agent":
        ap.error(f"--info {a.info} is defined for agent mode only")
    if a.provider == "parley":
        a._remote = parley_settings()
    elif a.provider == "opencode":
        a._remote = opencode_settings()
    elif not a.base_url:
        ap.error("--base-url is required for an openai-compatible endpoint")
    out_dir = RUNS / a.tag
    out_dir.mkdir(parents=True, exist_ok=True)
    sids = [f"{a.split}-{i:05d}" for i in range(a.first, a.first + a.count)]
    todo = [s for s in sids if not (out_dir / f"{s}.json").exists()]

    def job(sid):
        scn, tab = load_scenario(a.split, sid), load_table(a.split, sid)
        try:
            rec = run_one(scn, tab, a)
        except (SpendCap, ProviderDown) as e:       # not written, so a later run redoes it
            return f"{sid} skipped: {type(e).__name__}: {str(e)[:160]}"
        with open(out_dir / f"{sid}.json", "x", encoding="utf-8") as f:
            json.dump(rec, f, indent=1)
        r = rec["result"]
        return (f"{sid} reward {r['reward']:+.3f} asks {r['n_ask']} checks {r['n_check']} fail {r['failure']} "
                f"{rec['seconds']}s ${rec['usage']['usd']:.3f} (run total ${_SPEND['usd']:.2f})")

    with ThreadPoolExecutor(max_workers=a.workers) as ex:
        for line in ex.map(job, todo):
            print(line, flush=True)
    print(f"billed this run: ${_SPEND['usd']:.2f}", flush=True)


if __name__ == "__main__":
    main()
