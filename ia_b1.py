"""Design B1 (design-zh.md section 6): the one-shot language model. It sees the same snapshot, buyer's message and
track record as the agent, plus each item's holding and shortage cost (the solver knows them; a model that writes
quantities needs them), and writes the order quantities itself. No tools: it cannot ask, check or preview.

Scoring, on the scenario's true type v = (k, beta, t), the same way the table scores a solver order (ia_table.py):
  1. read {"order": {sku: qty}} from the last JSON object of the reply; a missing item is 0; no readable order is a
     format failure scored as ordering nothing (Z0, as in the agent episode);
  2. negative quantities become 0 and fractions are rounded (counted as violations);
  3. a quantity between 0 and the MOQ goes to the nearer of 0 and the MOQ (ties up; counted: design "约束违规");
  4. the order is cut to the true budget with ia_table.cut (the harness's A1 repair) and, on v2 scenarios, the overspend
     charge psi is added when the cut fires;
  5. expected cost = h . E[(I_t + q - D)^+] + pi_k . E[(D - I_t - q)^+] on the 20,000 held-out samples, so the
     table's own orders reproduce C[b, v] exactly (checked by `python ia_b1.py selftest`).
reward = -(cost - C[v, v]) / C[v, v] - psi * cut. Validation numbers are development evidence.

    python ia_b1.py selftest --split val --count 20      # scoring reproduces the table on its own orders
    python ia_b1.py prompt --split val --sid val-00000   # print the B1 prompts
Runs go through ia_run_llm.py --mode b1 (runs/<tag>/<sid>.json, rescored by ia_eval.py runs).
"""

from __future__ import annotations

import os

os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")

import argparse
import json
import math
import re

import numpy as np

from ia_env import Episode, type_index
from ia_table import Arrays, cut

MAX_TOKENS = 4096


def _unit(x: float, currency: str) -> str:
    sym = {"USD": "$", "GBP": "£"}.get(currency, "")
    return f"{sym}{x:.4f}"


def system_prompt(scn: dict) -> str:
    v2 = "c_c_stock" in scn["costs"]
    psi = float(scn["costs"].get("psi", 0.0))
    kappa, phi = float(scn["kappa"]), float(scn["phi"])
    return (
        "You are a replenishment agent for one retail store. A buyer asks you to place this cycle's purchase order. "
        "Decide how many units of each item to order today. You have no tools: you cannot ask the buyer, check records "
        "or run a solver. Decide from the message.\n\n"
        "Planning rules:\n"
        "- The order arrives after the lead time and must cover demand through the end of the protection interval "
        "(dates in the message). Inventory position = on hand + open purchase orders due by then.\n"
        "- Demand: the snapshot's daily sales statistics are the guide to demand over the interval.\n"
        "- Cost: for each item, a holding cost per unit left over at the end of the interval and a shortage cost per "
        "unit of demand not met within it (listed under the snapshot). Leftover stock carries over; there is no other "
        "cost.\n"
        f"- If there is a key item that must not run out this week, its shortage cost is {kappa:g} times the listed one.\n"
        "- Constraints: whole units; an item that is ordered must be ordered at or above its minimum order quantity "
        "(MOQ); total spend (unit price x quantity) must not exceed the budget. A fixed budget is the nominal budget; "
        f"a flexible one allows up to {100 * phi:g}% more.\n\n"
        "The buyer knows whether there is a key item and how firm the budget is, but may not mention either. Anything "
        "the buyer says about priorities or the budget is true. The planning snapshot is from last night: a factual "
        "claim by the buyer (a stock count or a purchase-order delivery date) may be right (the snapshot is stale) or "
        "wrong (the buyer misremembers). The track record line tells you how often this buyer's past corrections were "
        "confirmed.\n\n"
        "Scoring: your order is judged against the true situation. A quantity between 0 and the MOQ is moved to the "
        "nearer of 0 and the MOQ. If the order spends more than the true budget, it is cut back proportionally"
        + (f" and an overspend charge of {100 * psi:g}% of the best achievable expected cost is added" if v2 else "")
        + ". Regret = expected cost of your order minus that of the best order for the true situation. Your score is "
        "minus (regret as a share of the best achievable expected cost)"
        + (" minus the overspend charge" if v2 else "") + ".\n\n"
        "Think briefly, then end your reply with one JSON object in a ```json block: "
        '{"order": {"<SKU>": <units>, ...}} with every SKU in the snapshot.'
    )


def user_prompt(scn: dict, tab: dict) -> str:
    base = Episode(scn, tab).user_prompt()
    m, cur = scn["model"], scn["currency"]
    lines = ["", f"Costs per unit over the {scn['H']}-day interval (shortage cost before any key-item factor):"]
    for it, h, p in zip(scn["items"], m["h"], m["pi0"]):
        lines.append(f"- {it['sku']}: holding {_unit(float(h), cur)}, shortage {_unit(float(p), cur)}")
    return base + "\n" + "\n".join(lines)


def last_json(text: str | None) -> dict | None:
    """The last parsable JSON object in a ```json block, else the last balanced {...} (misread harness arms.last_json)."""
    if not text:
        return None
    cands = re.findall(r"```(?:json)?\s*(\{.*?\})\s*```", text, flags=re.S)[::-1]
    if not cands:
        depth, start, found = 0, None, []
        for i, ch in enumerate(text):
            if ch == "{":
                if depth == 0:
                    start = i
                depth += 1
            elif ch == "}" and depth:
                depth -= 1
                if depth == 0:
                    found.append(text[start:i + 1])
        cands = found[::-1]
    for c in cands:
        try:
            v = json.loads(c)
        except json.JSONDecodeError:
            continue
        if isinstance(v, dict):
            return v
    return None


def parse_order(text: str | None, skus: list[str]) -> dict:
    """{"q_raw": list | None, "failure": str | None, "unknown_items": [...], "missing_items": [...]}"""
    out = {"q_raw": None, "failure": None, "unknown_items": [], "missing_items": []}
    obj = last_json(text)
    if obj is None:
        out["failure"] = "no JSON object in the reply"
        return out
    order = obj.get("order")
    if not isinstance(order, dict) or not order:
        out["failure"] = "no order object"
        return out
    out["unknown_items"] = [k for k in order if k not in skus]
    if not any(k in skus for k in order):
        out["failure"] = "order names no known SKU"
        return out
    q = []
    for s in skus:
        if s not in order:
            out["missing_items"].append(s)
            q.append(0.0)
            continue
        v = order[s]
        try:
            x = float(v) if not isinstance(v, bool) else float("nan")
        except (TypeError, ValueError):
            x = float("nan")
        if not math.isfinite(x):
            out["failure"] = f"quantity for {s} is not a number"
            return out
        q.append(x)
    out["q_raw"] = q
    return out


def repair(q_raw, qmin: np.ndarray) -> tuple[np.ndarray, dict]:
    """Whole, non-negative units; a quantity strictly between 0 and the MOQ goes to the nearer of 0 and the MOQ."""
    q = np.asarray(q_raw, dtype=float)
    neg = q < 0
    q = np.where(neg, 0.0, q)
    frac = np.abs(q - np.round(q)) > 1e-9
    q = np.round(q)
    below = (q > 0) & (q < qmin)
    q = np.where(below, np.where(q >= qmin / 2, qmin, 0.0), q)
    return q, {"negative": int(neg.sum()), "fractional": int(frac.sum()), "below_moq": int(below.sum())}


def score(scn: dict, tab: dict, q_raw, A: Arrays | None = None, vi: int | None = None) -> dict:
    """Episode.result()-shaped record for a B1 order (q_raw None = no readable order, scored as Z0). `vi` scores the
    order as if the true type were bases[vi] (12/05, for the expected-cost metric in ia_eval.rb_cost); default: the
    scenario's own hidden type."""
    A = A or Arrays(scn)
    bases = [tuple(b) for b in tab["bases"]]
    vi = type_index(scn, bases) if vi is None else vi
    kv, bv, uv = bases[vi]
    C = np.array(tab["C"])
    opt = float(C[vi, vi])
    psi = float(scn["costs"].get("psi", 0.0))
    viol, q_final, cutf = None, None, None
    if q_raw is None:
        cost = float(np.array(tab["Z0"])[vi])
    else:
        q, viol = repair(q_raw, A.qmin)
        q_final, cutf = cut(q, A.c, A.qmin, A.B[bv])
        over, under = A.parts(A.I[uv], q_final)
        cost = float(A.h @ over + A.pi(kv) @ under)
    r = (cost - opt) / opt
    pen = psi if cutf else 0.0
    reward = -r - pen
    h = scn["hidden"]
    return {"scenario_id": scn["scenario_id"], "reward": reward, "total_cost": -reward, "regret_norm": r,
            "overspend": pen, "regret_abs": cost - opt, "opt_cost": opt, "basis": None, "true_type": list(bases[vi]),
            "n_ask": 0, "n_ask_key": 0, "n_ask_budget": 0, "n_check": 0, "n_preview": 0, "n_calls": 0,
            "failure": None if q_raw is not None else "no readable order", "cut": cutf,
            "c_q": scn["costs"]["c_q"], "c_c": scn["costs"]["c_c"], "has_claim": scn["claim"] is not None,
            "claim_true": h["claim_true"],
            "b1": {"q_raw": None if q_raw is None else [float(x) for x in q_raw],
                   "q_scored": None if q_final is None else q_final.tolist(), "violations": viol,
                   "spend_raw": None if q_raw is None else float(A.c @ np.maximum(np.asarray(q_raw, float), 0))}}


def rescore(rec: dict, scn: dict, tab: dict) -> dict:
    """Score a recorded B1 run on the given (canonical) table, as ia_eval.rescore does for agent runs."""
    b1 = rec.get("b1") or {}
    res = score(scn, tab, b1.get("q_raw"))
    if b1.get("q_raw") is None:
        res["failure"] = b1.get("failure") or "no readable order"
    return res


def selftest(split: str, count: int) -> None:
    """On each scenario, score every table order q_b as if a model had written it: must equal C[b, v] (and the cut
    flag), and ordering nothing must equal Z0[v]."""
    from ia_eval import load_pairs
    worst, n = 0.0, 0
    for scn, tab in load_pairs(split)[:count]:
        A = Arrays(scn)
        bases = [tuple(b) for b in tab["bases"]]
        vi = type_index(scn, bases)
        C = np.array(tab["C"])
        for bi in range(len(bases)):
            res = score(scn, tab, tab["q"][bi], A)
            opt = C[vi, vi]
            cost = res["regret_abs"] + opt
            worst = max(worst, abs(cost - C[bi, vi]) / opt)
            assert res["cut"] == bool(tab["cut"][bi][bases[vi][1]]), (scn["scenario_id"], bi)
            assert res["b1"]["violations"] == {"negative": 0, "fractional": 0, "below_moq": 0}, (scn["scenario_id"], bi)
            n += 1
        z = score(scn, tab, [0.0] * A.n, A)
        worst = max(worst, abs(z["regret_abs"] + C[vi, vi] - tab["Z0"][vi]) / C[vi, vi])
    print(f"selftest: {n} table orders on {min(count, len(load_pairs(split)))} scenarios, worst relative error {worst:.2e}")
    assert worst < 1e-9


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("what", choices=["selftest", "prompt"])
    ap.add_argument("--split", default="val", choices=["val", "train"])
    ap.add_argument("--count", type=int, default=20)
    ap.add_argument("--sid", default="val-00000")
    a = ap.parse_args()
    if a.what == "selftest":
        selftest(a.split, a.count)
    else:
        from ia_gen import load_scenario
        from ia_table import load_table
        scn, tab = load_scenario(a.split, a.sid), load_table(a.split, a.sid)
        print(system_prompt(scn), "\n\n-----\n", user_prompt(scn, tab), sep="")


if __name__ == "__main__":
    main()
