"""R1, parse-then-solve reference (owner 12/04 "加呀，并改文字"; spec: shared note
interaction-agent-parse-then-solve-spec-2026-12-04.md). A prompted language model (Qwen3-4B-Instruct-2507, the agent's
own base model, no training, greedy) only reads text into the generator's fields; a structured decider makes every
ask, check and order decision:
  oracle   the backward-induction oracle (ia_policies.Oracle) on the parsed knowledge state, with probabilities
           estimated by counts on the training scenarios' generator records (`estimate`), not the generator constants;
  minimax  the B4 rule (minimax regret, no probabilities) on the parsed state.
Both are handed the whole regret table, as the rule baselines are. Validation numbers are development evidence.

What the reader reads, and how a reading is used:
  opener   {"key_item": SKU | "none" | "not_mentioned", "budget": "fixed" | "flexible" | "not_mentioned",
            "claim": null | {"type": "stock" | "po", "id": SKU or PO id, "value": units or YYYY-MM-DD},
            "track_record_confirmed": 0..10}
           A hinted SKU or budget becomes known; "none" makes the key item known to be none. A claim the reader misses
           (or a scenario with no claim) leaves the claim fixed at the snapshot (no check, no adoption); a claim the
           reader reports in a scenario without one cannot be acted on (the table has no such basis) and is counted.
  answers  key-item answer -> SKU | "none"; budget answer -> fixed | flexible; check reply -> confirmed true | false.
A reading that cannot be parsed, or names something not in the snapshot, falls back to the no-ask default (B2's fill:
key none, budget fixed, claim adopted; an unreadable track record is taken as 5 of 10) and is counted. Only the claim's
presence and the track record affect decisions: the table already holds the order for the buyer's number. The claim's
type, id and value are read and graded but not used.

    python ia_r1.py estimate --split train                # count-estimated probabilities -> outputs/r1-probs-<v>.json
    python ia_r1.py run --split val --first 0 --count 100 --model Qwen3-4B-Instruct-2507 \
        --base-url http://127.0.0.1:PORT/v1 --decider oracle --tag r1o-4b-v2
Runs go to runs/<tag>/<sid>.json (mode "r1"; ia_eval.py runs replays their tool calls like an agent's).
"""

from __future__ import annotations

import os

os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")

import argparse
import json
import re
import time
from concurrent.futures import ThreadPoolExecutor
from math import comb

import numpy as np

from ia_common import OUT, RUNS, SCEN, VERSION
from ia_env import Episode
from ia_policies import ITEMS, B4, Oracle, Problem, basis_args

DEFAULT_J = 5
PROBS_FILE = OUT / f"r1-probs{'' if VERSION == 'v1' else '-' + VERSION}.json"


# --------------------------------------------------------------------------- probabilities by counts
def estimate(split: str = "train") -> dict:
    """Counts on the training scenarios' generator records (hidden types and hints): P(k = 0 | no key hint),
    P(flexible | no budget hint), and the frequency of each error rate rho among scenarios with a claim. Also the
    generator constants, for the gap report."""
    files = sorted((SCEN / split).glob("*.json"))
    nk = nk0 = nb = nbf = 0
    rho_counts: dict = {}
    params = None
    for f in files:
        s = json.loads(f.read_text(encoding="utf-8"))
        params = params or s["generator"]["params"]
        h = s["hidden"]
        if not s["hints"]["key_item"]:
            nk += 1
            nk0 += h["k"] == 0
        if s["hints"]["budget"] is None:
            nb += 1
            nbf += h["beta"] == "flexible"
        if s["claim"] is not None:
            r = float(h["rho"])
            rho_counts[r] = rho_counts.get(r, 0) + 1
    nr = sum(rho_counts.values())
    est = {"split": split, "scenarios": len(files),
           "p_k0_given_no_hint": nk0 / nk, "n_no_key_hint": nk,
           "p_flex_given_no_hint": nbf / nb, "n_no_budget_hint": nb,
           "rho_freq": {str(r): c / nr for r, c in sorted(rho_counts.items())}, "n_claims": nr}
    p = params
    true_k0 = (1 - p["p_key"]) / ((1 - p["p_key"]) + p["p_key"] * (1 - p["p_hint"]))
    rhos = [float(x) for x in p["rhos"]]
    gaps = {"p_k0_given_no_hint": abs(est["p_k0_given_no_hint"] - true_k0),
            "p_flex_given_no_hint": abs(est["p_flex_given_no_hint"] - p["p_flex"]),
            "rho_freq": max(abs(est["rho_freq"].get(str(r), 0.0) - 1 / len(rhos)) for r in rhos)}
    est["generator_constants"] = {"p_k0_given_no_hint": true_k0, "p_flex_given_no_hint": p["p_flex"],
                                  "rho_freq": {str(r): 1 / len(rhos) for r in rhos}}
    est["abs_gap"] = gaps
    est["max_abs_gap"] = max(gaps.values())
    return est


class EstProblem(Problem):
    """Problem whose posteriors use the count estimates (and the parsed opener) instead of the generator constants."""

    def __init__(self, scn: dict, table: dict, est: dict | None):
        super().__init__(scn, table)
        self.est = est

    def posterior(self, item: str) -> dict:
        if self.est is None:
            return super().posterior(item)
        e = self.est
        if item == "key":
            if self.K0["key"] is not None:
                return {self.K0["key"]: 1.0}
            p0 = e["p_k0_given_no_hint"]
            return {0: p0, **{i: (1 - p0) / self.n for i in range(1, self.n + 1)}}
        if item == "budget":
            if self.K0["budget"] is not None:
                return {self.K0["budget"]: 1.0}
            pf = e["p_flex_given_no_hint"]
            return {0: 1 - pf, 1: pf}
        if not self.has_claim or self.K0["claim"] is not None:
            return {0: 1.0} if not self.has_claim else {self.K0["claim"]: 1.0}
        num = den = 0.0
        for r, w in e["rho_freq"].items():
            rho = float(r)
            like = w * comb(self.n_track, self.j) * (1 - rho) ** self.j * rho ** (self.n_track - self.j)
            den += like
            num += like * (1 - rho)
        pt = num / den
        return {0: 1 - pt, 1: pt}


# --------------------------------------------------------------------------- the reader
def _json_obj(text: str | None) -> dict | None:
    if not text:
        return None
    for c in (re.findall(r"```(?:json)?\s*(\{.*?\})\s*```", text, flags=re.S)[::-1]
              + re.findall(r"(\{.*\})", text, flags=re.S)[::-1]):
        try:
            v = json.loads(c)
        except json.JSONDecodeError:
            continue
        if isinstance(v, dict):
            return v
    return None


READER_SYSTEM = ("You read short messages from a store buyer and fill in fields exactly as stated. Do not guess or "
                 "infer anything that is not said. Reply with one JSON object only.")


def opener_prompt(scn: dict) -> str:
    skus = [it["sku"] for it in scn["items"]]
    pos = [po["po"] for po in scn["open_pos"]]
    return (f"Today is {scn['decision_date']}. Store items (SKUs): {', '.join(skus)}. Open purchase orders: "
            f"{', '.join(pos) if pos else 'none'}.\n\n"
            f"Buyer's message: \"{scn['text']['opener']}\"\n{scn['text']['track_record']}\n\n"
            "Fill in:\n"
            '- "key_item": the SKU the buyer says must not run out this week; "none" if the buyer says no item needs '
            'special treatment; "not_mentioned" otherwise.\n'
            '- "budget": "fixed" if the buyer says the budget is strict or cannot be exceeded; "flexible" if the buyer '
            'says it can go over; "not_mentioned" otherwise.\n'
            '- "claim": null if the buyer states no fact about stock on hand or a purchase-order delivery date. '
            'Otherwise {"type": "stock" or "po", "id": the SKU (stock) or PO number (po), "value": the stated number '
            'of units (stock) or the stated delivery date as YYYY-MM-DD (po)}.\n'
            '- "track_record_confirmed": how many of the buyer\'s last 10 corrections were confirmed (an integer).\n'
            'Reply with the JSON object only, e.g. {"key_item": "not_mentioned", "budget": "not_mentioned", '
            '"claim": null, "track_record_confirmed": 0}.')


def answer_prompt(scn: dict, u: str, reply: str, claim: dict | None) -> str:
    skus = [it["sku"] for it in scn["items"]]
    if u == "key":
        return (f"Store items (SKUs): {', '.join(skus)}. You asked the buyer whether any item must not run out this week."
                f"\nBuyer's answer: \"{reply}\"\n\n"
                'Reply with {"key_item": the SKU the buyer names} or {"key_item": "none"} if there is no such item.')
    if u == "budget":
        return ("You asked the buyer whether the budget for this order is fixed or can go over."
                f"\nBuyer's answer: \"{reply}\"\n\n"
                'Reply with {"budget": "fixed"} if it cannot be exceeded, or {"budget": "flexible"} if it can go over.')
    said = scn["text"]["opener"] if claim is None else json.dumps(claim)
    return (f"The buyer claimed: {said}\nThe live records say: \"{reply}\"\n\n"
            'Reply with {"confirmed": true} if the live records agree with the buyer\'s claim, or '
            '{"confirmed": false} if they agree with the old planning value instead.')


def chat(a, system: str, user: str) -> tuple[str, dict]:
    from ia_run_llm import chat as _chat
    body = {"model": a.model, "messages": [{"role": "system", "content": system}, {"role": "user", "content": user}],
            "max_tokens": a.max_tokens, "temperature": 0.0}
    if a.extra_body:
        body.update(json.loads(a.extra_body))
    resp = _chat(a, body)
    u = resp.get("usage") or {}
    return (resp["choices"][0]["message"].get("content") or ""), {
        "prompt_tokens": int(u.get("prompt_tokens", 0) or 0), "completion_tokens": int(u.get("completion_tokens", 0) or 0)}


def read(a, system: str, user: str) -> tuple[dict | None, str, dict]:
    """One reader call: (parsed object or None, raw text, usage). Replaced by a fake in tests."""
    text, usage = chat(a, system, user)
    return _json_obj(text), text, usage


# --------------------------------------------------------------------------- grading the reader
def opener_truth(scn: dict) -> dict:
    cl = scn["claim"]
    claim = None
    if cl is not None:
        claim = {"type": cl["type"], "id": cl["sku"] if cl["type"] == "stock" else cl["po"],
                 "value": cl["claimed_value"] if cl["type"] == "stock" else cl["claimed_date"]}
    return {"key_item": scn["hints"]["key_item"] or "not_mentioned", "budget": scn["hints"]["budget"] or "not_mentioned",
            "claim": claim, "track_record_confirmed": scn["track_record_j"]}


def grade_opener(parsed: dict | None, truth: dict) -> dict:
    p = parsed or {}
    pc, tc = p.get("claim"), truth["claim"]
    g = {"key_item": str(p.get("key_item", "")).strip() == truth["key_item"],
         "budget": str(p.get("budget", "")).strip().lower() == truth["budget"],
         "claim_present": (isinstance(pc, dict)) == (tc is not None),
         "track_record": _int(p.get("track_record_confirmed")) == truth["track_record_confirmed"]}
    if tc is not None and isinstance(pc, dict):
        g["claim_type"] = str(pc.get("type", "")).lower() == tc["type"]
        g["claim_id"] = str(pc.get("id", "")).strip() == tc["id"]
        v = pc.get("value")
        g["claim_value"] = (_int(v) == tc["value"]) if tc["type"] == "stock" else (str(v).strip() == tc["value"])
    return g


def _int(v):
    try:
        x = float(v)
    except (TypeError, ValueError):
        return None
    return int(x) if x == int(x) else None


# --------------------------------------------------------------------------- one episode
def run_one(scn: dict, tab: dict, a, est: dict | None) -> dict:
    skus = [it["sku"] for it in scn["items"]]
    P = EstProblem(scn, tab, est)
    reads, fallbacks, usage = [], [], {"prompt_tokens": 0, "completion_tokens": 0, "reader_calls": 0}

    def call_reader(kind, user):
        obj, raw, u = read(a, READER_SYSTEM, user)
        usage["prompt_tokens"] += u.get("prompt_tokens", 0)
        usage["completion_tokens"] += u.get("completion_tokens", 0)
        usage["reader_calls"] += 1
        reads.append({"kind": kind, "parsed": obj, "raw": raw[:2000]})
        return obj

    t0 = time.perf_counter()
    o = call_reader("opener", opener_prompt(scn)) or {}
    if o == {}:
        fallbacks.append("opener unparseable")
    truth = opener_truth(scn)
    grade = grade_opener(o, truth)
    # knowledge state from the reading
    key = str(o.get("key_item", "not_mentioned")).strip()
    if key in skus:
        k0 = skus.index(key) + 1
    elif key.lower() == "none":
        k0 = 0
    else:
        k0 = None
        if key.lower() != "not_mentioned":
            fallbacks.append(f"opener key_item {key[:40]!r}")
    bud = str(o.get("budget", "not_mentioned")).strip().lower()
    b0 = {"fixed": 0, "flexible": 1}.get(bud)
    if b0 is None and bud != "not_mentioned":
        fallbacks.append(f"opener budget {bud[:40]!r}")
    claim_read = o.get("claim") if isinstance(o.get("claim"), dict) else None
    phantom_claim = claim_read is not None and not P.has_claim
    missed_claim = claim_read is None and P.has_claim
    j = _int(o.get("track_record_confirmed"))
    if j is None or not 0 <= j <= P.n_track:
        fallbacks.append(f"opener track record {str(o.get('track_record_confirmed'))[:20]!r}")
        j = DEFAULT_J
    P.K0 = {"key": k0, "budget": b0, "claim": None if (P.has_claim and claim_read is not None) else 0}
    P.j = j
    decider = Oracle(P) if a.decider == "oracle" else B4(P)
    ep = Episode(scn, tab)
    K = dict(P.K0)
    answers = []
    while not ep.done:
        act = decider.act(K)
        if act[0] == "place":
            ep.call("place_order", basis_args(P, act[1]))
            break
        u = act[1]
        if u == "claim":
            reply = ep.call("check_records", {})
        else:
            reply = ep.call("ask_buyer", {"topic": "key_item" if u == "key" else "budget"})
        obj = call_reader(u, answer_prompt(scn, u, reply, claim_read)) or {}
        if u == "key":
            v = str(obj.get("key_item", "")).strip()
            w = skus.index(v) + 1 if v in skus else (0 if v.lower() == "none" else None)
        elif u == "budget":
            w = {"fixed": 0, "flexible": 1}.get(str(obj.get("budget", "")).strip().lower())
        else:
            c = obj.get("confirmed")
            w = 1 if c is True else (0 if c is False else None)
        if w is None:
            fallbacks.append(f"answer {u} unreadable")
            w = {"key": 0, "budget": 0, "claim": 1}[u]
        answers.append({"item": u, "read": w, "truth": P.truth[u], "correct": w == P.truth[u]})
        K[u] = w
    res = ep.result()
    all_ok = all(grade[f] for f in ("key_item", "budget", "claim_present", "track_record")) and \
        all(x["correct"] for x in answers)
    return {"scenario_id": scn["scenario_id"], "split": scn["split"], "model": a.model, "mode": "r1",
            "decider": a.decider, "probs": "estimated" if est is not None else "generator", "tag": a.tag,
            "result": res, "calls": ep.calls, "reads": reads, "opener_grade": grade, "answers": answers,
            "parse_all_correct": all_ok, "fallbacks": fallbacks, "phantom_claim": phantom_claim,
            "missed_claim": missed_claim, "usage": usage, "seconds": round(time.perf_counter() - t0, 2)}


# --------------------------------------------------------------------------- summary of the reader
def summarize(recs: list[dict]) -> dict:
    out = {"episodes": len(recs)}
    fields = ("key_item", "budget", "claim_present", "track_record", "claim_type", "claim_id", "claim_value")
    for f in fields:
        xs = [r["opener_grade"][f] for r in recs if f in r["opener_grade"]]
        out[f"acc_{f}"] = (float(np.mean(xs)), len(xs)) if xs else None
    for u in ITEMS:
        xs = [x["correct"] for r in recs for x in r["answers"] if x["item"] == u]
        out[f"acc_answer_{u}"] = (float(np.mean(xs)), len(xs)) if xs else None
    out["share_any_parse_error"] = float(np.mean([not r["parse_all_correct"] for r in recs]))
    out["share_with_fallback"] = float(np.mean([bool(r["fallbacks"]) for r in recs]))
    out["phantom_claims"] = sum(r["phantom_claim"] for r in recs)
    out["missed_claims"] = sum(r["missed_claim"] for r in recs)
    tc = np.array([r["result"]["total_cost"] for r in recs])
    ok = np.array([r["parse_all_correct"] for r in recs])
    out["total_cost_mean"] = float(tc.mean())
    out["total_cost_mean_parse_correct"] = float(tc[ok].mean()) if ok.any() else None
    out["total_cost_mean_parse_error"] = float(tc[~ok].mean()) if (~ok).any() else None
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("what", choices=["estimate", "run", "summary"])
    ap.add_argument("--split", default="val", choices=["val", "train"])
    ap.add_argument("--first", type=int, default=0)
    ap.add_argument("--count", type=int, default=100)
    ap.add_argument("--model", default="Qwen3-4B-Instruct-2507")
    ap.add_argument("--base-url", default="")
    ap.add_argument("--provider", default="openai-compatible", choices=["openai-compatible"])
    ap.add_argument("--decider", default="oracle", choices=["oracle", "minimax"])
    ap.add_argument("--probs", default="estimated", choices=["estimated", "generator"],
                    help="oracle probabilities: count estimates (R1) or the generator constants (check only)")
    ap.add_argument("--tag", default="")
    ap.add_argument("--workers", type=int, default=32)
    ap.add_argument("--max-tokens", type=int, default=512)
    ap.add_argument("--extra-body", default="")
    ap.add_argument("--timeout", type=float, default=300)
    a = ap.parse_args()
    if a.what == "estimate":
        est = estimate(a.split)
        OUT.mkdir(exist_ok=True)
        PROBS_FILE.write_text(json.dumps(est, indent=1), encoding="utf-8")
        print(json.dumps(est, indent=1))
        print("wrote", PROBS_FILE)
        return
    if a.what == "summary":
        recs = [json.loads(f.read_text(encoding="utf-8")) for f in sorted((RUNS / a.tag).glob("*.json"))]
        print(json.dumps(summarize(recs), indent=1))
        return
    if not a.base_url or not a.tag:
        ap.error("run needs --base-url and --tag")
    # attributes ia_run_llm.chat reads
    a.price_in = a.price_out = 0.0
    a.spend_cap = float("inf")
    est = json.loads(PROBS_FILE.read_text(encoding="utf-8")) if (a.decider == "oracle" and a.probs == "estimated") else None
    if a.decider == "oracle" and a.probs == "estimated" and est.get("split") != "train":
        raise SystemExit("probability estimates must come from the training split")
    from ia_gen import load_scenario
    from ia_table import load_table
    out_dir = RUNS / a.tag
    out_dir.mkdir(parents=True, exist_ok=True)
    sids = [f"{a.split}-{i:05d}" for i in range(a.first, a.first + a.count)]
    todo = [s for s in sids if not (out_dir / f"{s}.json").exists()]

    def job(sid):
        scn, tab = load_scenario(a.split, sid), load_table(a.split, sid)
        try:
            rec = run_one(scn, tab, a, est)
        except RuntimeError as e:                  # the endpoint failed: not written, so a rerun redoes it
            return f"{sid} skipped: {str(e)[:160]}"
        with open(out_dir / f"{sid}.json", "x", encoding="utf-8") as f:
            json.dump(rec, f, indent=1)
        r = rec["result"]
        return (f"{sid} reward {r['reward']:+.3f} asks {r['n_ask']} checks {r['n_check']} parse_ok "
                f"{rec['parse_all_correct']} fallbacks {len(rec['fallbacks'])}")

    with ThreadPoolExecutor(max_workers=a.workers) as ex:
        for line in ex.map(job, todo):
            print(line, flush=True)
    recs = [json.loads(f.read_text(encoding="utf-8")) for f in sorted(out_dir.glob("*.json"))]
    print(json.dumps(summarize(recs), indent=1))


if __name__ == "__main__":
    main()
