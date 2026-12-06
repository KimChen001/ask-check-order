"""Metrics (design-zh.md section 7) for rule baselines and model runs. Validation numbers are development evidence.

    python ia_eval.py tune-b3 --split train            # tau per question cost, by mean total cost on training scenarios
    python ia_eval.py baselines --split val            # B2rule, B3, B4, B5 on every val scenario with a table
    python ia_eval.py runs --split val --tags pre4b,pre27b,b2-4b    # model runs vs the baselines, same scenarios

Per episode: total cost (= -reward), normalized regret, asks, checks; for every ask or check, the oracle's one-step
value of information at that moment (one-step useless = ordering right after the answer, no answer changes the best
order, VOI1 <= 1e-9) and its multi-step value (paper eq. voiinf, added 12/03: VOI_inf = E_w[V(K+u=w)] - V_-u(K), V the
oracle's backward-induction value net of later question costs, V_-u the same with u no longer learnable; multi-step
useless = VOI_inf <= 1e-9); coverage of valuable items (one-step VOI at the start above that item's cost); claim
adoption against truth; budget cut; format failure.
Stakes group: the oracle-posterior expected regret of B2's default basis at the start (none < 0.5%, small < 5%,
large >= 5% of the optimal cost; thresholds set here before any model run, development only).

Headline metric (owner 12/05 ~22:45 "用按期望算"; paper Corollary cor:rb): the Rao-Blackwellized cost of an episode,
rb_cost = prices paid + E[r(placed basis) | K], K = the opener plus the answers bought before ordering (rb_cost below).
An episode that ends without an order: prices + E[ordering-nothing regret | K at the end] (writing session 12/05;
the corollary covers every final action); the count of such episodes is still reported (fail). B1 (quantities
written by the model, no questions): E over the opener's posterior of the written order's cost under each type. The
oracle term ("Oracle" in --pairs, --estimand and gap closed) is B5's own rb_cost on the same scenario, so the oracle is
one more paired method and a model that copies B5 gets exactly 1; the exact expected cost from the opener
(oracle_expected_cost) is printed for reference only. Every summary and paired comparison leads with rb_cost; the
realized cost is still reported (mean, median, worst-5% mean).

    python ia_eval.py runs --split val --tags a,b,c --pairs a:b --estimand a:c   # paired RB differences; and
                                            # (m_a - m_c) / (m_a - Oracle) with a scenario bootstrap interval
"""

from __future__ import annotations

import os

os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")

import argparse
import json
import time
from collections import defaultdict

import numpy as np

from ia_common import OUT, RUNS, SCEN, TABLES, VERSION
from ia_policies import B2Rule, B3, B4, ITEMS, Oracle, OracleNoAsk, Problem, SimpleRule, run_structured
from ia_rules import rule_for

TAU_GRID = [0.0, 0.005, 0.01, 0.02, 0.05, 0.1, 0.2, 0.3, 0.5, 1.0, 2.0, float("inf")]
STAKES = (0.005, 0.05)


def load_pairs(split: str) -> list[tuple[dict, dict]]:
    out = []
    for tp in sorted((TABLES / split).glob("*.json")):
        out.append((json.loads((SCEN / split / tp.name).read_text(encoding="utf-8")),
                    json.loads(tp.read_text(encoding="utf-8"))))
    return out


def stakes(P: Problem, orc: Oracle) -> float:
    pv = P.type_probs(P.K0, orc.post)
    pv = pv / pv.sum()
    return float(P.r[B2Rule(P).basis()] @ pv)


def stakes_group(s: float) -> str:
    return "none" if s < STAKES[0] else ("small" if s < STAKES[1] else "large")


def value_without(orc: Oracle, K: dict, excl: str) -> float:
    """V_-u(K): the oracle's backward-induction value from K when `excl` can no longer be learned (it stays unknown and
    is averaged over its posterior when the order is placed). Same recursion as Oracle.value with `excl` left out."""
    memo = orc.__dict__.setdefault("_memo_without", {})
    key = (excl, orc.P.key_of(K))
    if key not in memo:
        best = orc.stop(K)[0]
        for u in orc.P.unknown(K):
            if u == excl:
                continue
            v = -orc.P.cost[u] + sum(pr * value_without(orc, {**K, u: w}, excl)
                                     for w, pr in orc._cond(K, u).items() if pr > 0)
            best = max(best, v)
        memo[key] = best
    return memo[key]


def voi_inf(orc: Oracle, K: dict, u: str) -> float:
    """Multi-step value of learning u now (before its cost): E_w[V(K + u=w)] - V_-u(K). Non-negative."""
    with_u = sum(pr * orc.value({**K, u: w})[0] for w, pr in orc._cond(K, u).items() if pr > 0)
    return with_u - value_without(orc, K, u)


def annotate(scn: dict, tab: dict, calls: list[dict], res: dict) -> dict:
    """Replay an episode's calls to label each ask / check with the oracle's one-step and multi-step VOI then."""
    P = Problem(scn, tab)
    orc = Oracle(P)
    K = dict(P.K0)
    start_val = {u: orc.voi1(K, u) for u in P.unknown(K)}
    valuable = [u for u, v in start_val.items() if v > P.cost[u] + 1e-12]
    events = []
    for c in calls:
        t = c.get("tool")
        if t == "ask_buyer":
            u = {"key_item": "key", "budget": "budget"}.get(str((c.get("args") or {}).get("topic", "")).lower())
        elif t == "check_records":
            u = "claim"
        else:
            continue
        if u is None:
            continue
        if u == "claim" and not P.has_claim:
            events.append({"item": u, "voi1": 0.0, "useless": True, "voi_inf": 0.0, "useless_multi": True,
                           "repeat": False, "no_claim": True})
            continue
        known = K[u] is not None
        v = 0.0 if known else orc.voi1(K, u)
        vm = 0.0 if known else voi_inf(orc, K, u)
        events.append({"item": u, "voi1": v, "useless": v <= 1e-9, "voi_inf": vm, "useless_multi": vm <= 1e-9,
                       "repeat": known, "above_cost": v > P.cost[u]})
        K[u] = P.truth[u]
    asked = {e["item"] for e in events}
    s = stakes(P, orc)
    out = {"events": events, "n_questions": len(events), "n_useless": sum(e["useless"] for e in events),
           "n_useless_multi": sum(e["useless_multi"] for e in events),
           "min_voi_inf": min((e["voi_inf"] for e in events), default=None),
           "valuable_at_start": valuable, "valuable_covered": [u for u in valuable if u in asked],
           "stakes": s, "stakes_group": stakes_group(s), "oracle_value": orc.value(dict(P.K0))[0]}
    if P.has_claim and res.get("basis") is not None:
        out["false_claim_adopted"] = (not res["claim_true"]) and bool(res["basis"][2])
        out["true_claim_rejected"] = bool(res["claim_true"]) and not bool(res["basis"][2])
    return out


def known_state(P: Problem, res: dict) -> dict:
    """What the agent knew when it ordered: the opener (P.K0) plus every item it bought an answer to. The env counts
    asks per valid topic (n_ask_key, n_ask_budget); a check reveals the claim only when there is one."""
    K = dict(P.K0)
    if res.get("n_ask_key"):
        K["key"] = P.truth["key"]
    if res.get("n_ask_budget"):
        K["budget"] = P.truth["budget"]
    if res.get("n_check") and P.has_claim:
        K["claim"] = P.truth["claim"]
    return K


def rb_cost(P: Problem, res: dict, scn: dict | None = None, tab: dict | None = None) -> tuple[float, str]:
    """Rao-Blackwellized episode cost and its kind ('basis', 'b1' or 'no order'), see the module docstring.
    For a placed basis the realized cost must equal prices + r[basis, true type]; a mismatch raises (it would mean the
    table and the run disagree, and the expectation would be wrong)."""
    prices = res["n_ask"] * res["c_q"] + res["n_check"] * res["c_c"]
    pv = P.type_probs(known_state(P, res))
    pv = pv / pv.sum()
    if res.get("failure") is not None or (res.get("basis") is None and "b1" not in res):
        # no order: E[ordering-nothing regret | K_T] (writing session 12/05, corollary cor:rb); r0[v] = (Z0[v] - C[v,v]) / C[v,v]
        r0 = (np.array(tab["Z0"], dtype=float) - P.opt) / P.opt
        realized = prices + float(r0[P.idx[tuple(res["true_type"])]])
        if abs(realized - res["total_cost"]) > 1e-6:
            raise ValueError(f"{res.get('scenario_id')}: no-order cost {res['total_cost']} != prices + r0 {realized}")
        return prices + float(r0 @ pv), "no order"
    if res.get("basis") is not None:
        b = P.idx[tuple(res["basis"])]
        realized = prices + float(P.r[b, P.idx[tuple(res["true_type"])]])
        if abs(realized - res["total_cost"]) > 1e-6:
            raise ValueError(f"{res.get('scenario_id')}: cost {res['total_cost']} != prices + r {realized}")
        return prices + float(P.r[b] @ pv), "basis"
    import ia_b1                                     # B1: no questions, so K is the opener
    A = ia_b1.Arrays(scn)
    q = res["b1"]["q_raw"]
    return prices + sum(p * ia_b1.score(scn, tab, q, A, vi=v)["total_cost"] for v, p in enumerate(pv) if p > 0), "b1"


def row(method: str, scn: dict, res: dict, ann: dict, rb: tuple[float, str]) -> dict:
    return {"method": method, "scenario_id": scn["scenario_id"], "rb_cost": rb[0], "rb_kind": rb[1],
            "oracle_expected_cost": -ann["oracle_value"], "c_q": res["c_q"], "total_cost": res["total_cost"],
            "regret_norm": res["regret_norm"], "n_ask": res["n_ask"], "n_check": res["n_check"],
            "failure": res["failure"], "cut": res["cut"], "has_claim": res["has_claim"], "claim_true": res["claim_true"],
            **{k: ann[k] for k in ("n_questions", "n_useless", "n_useless_multi", "min_voi_inf", "valuable_at_start",
                                   "valuable_covered", "stakes", "stakes_group", "oracle_value")},
            "false_claim_adopted": ann.get("false_claim_adopted"), "true_claim_rejected": ann.get("true_claim_rejected"),
            "basis": res["basis"], "true_type": res["true_type"]}


def baseline_rows(pairs, taus: dict) -> list[dict]:
    rules = None
    if VERSION != "v1" and (OUT / f"rules-{VERSION}.json").exists():      # v2 reference rows (ia_rules.py choose)
        rules = json.loads((OUT / f"rules-{VERSION}.json").read_text(encoding="utf-8"))["choice"]
    rows = []
    for scn, tab in pairs:
        P = Problem(scn, tab)
        orc = Oracle(P)
        pols = {"B2rule": B2Rule(P), "B3": B3(P, taus.get(str(scn["costs"]["c_q"]), taus.get("default", 0.1))),
                "B4": B4(P), "B5": orc}
        if rules is not None:
            pols.update({"OracleNoAsk": OracleNoAsk(P), "AskAll": SimpleRule(P, "ask", "ask", "check"),
                         "Fixed": SimpleRule(P, *rule_for(P, rules, "fixed")),
                         "Track": SimpleRule(P, *rule_for(P, rules, "track"))})
        for name, pol in pols.items():
            ep_res = run_structured(pol, P, tab)
            ann = annotate(scn, tab, _calls_of(pol, P, tab), ep_res)
            rows.append(row(name, scn, ep_res, ann, rb_cost(P, ep_res, scn, tab)))
    return rows


def _calls_of(pol, P, tab):
    """Re-run a deterministic structured policy to list its ask / check calls (for annotate)."""
    K = dict(P.K0)
    calls = []
    for _ in range(10):
        a = pol.act(K)
        if a[0] == "place":
            break
        u = a[1]
        calls.append({"tool": "check_records"} if u == "claim" else
                     {"tool": "ask_buyer", "args": {"topic": "key_item" if u == "key" else "budget"}})
        K[u] = P.truth[u]
    return calls


def summarize(rows: list[dict], by: str | None = None) -> dict:
    groups = defaultdict(list)
    for r in rows:
        groups[(r["method"],) + ((r[by],) if by else ())].append(r)
    out = {}
    for key, rs in sorted(groups.items(), key=lambda kv: str(kv[0])):
        tc = np.array([r["total_cost"] for r in rs])
        rb = np.array([r["rb_cost"] for r in rs])
        n5 = max(1, int(np.ceil(0.05 * len(tc))))
        q = sum(r["n_questions"] for r in rs)
        val = sum(len(r["valuable_at_start"]) for r in rs)
        fc = [r for r in rs if r["has_claim"] and r["claim_true"] is False and r["false_claim_adopted"] is not None]
        tcl = [r for r in rs if r["has_claim"] and r["claim_true"] is True and r["true_claim_rejected"] is not None]
        out[" | ".join(map(str, key))] = {
            "episodes": len(rs),
            "rb_cost_mean": float(rb.mean()), "rb_cost_se": float(rb.std(ddof=1) / np.sqrt(len(rb))) if len(rb) > 1 else None,
            "rb_kinds": {k: sum(r["rb_kind"] == k for r in rs) for k in sorted({r["rb_kind"] for r in rs})},
            "oracle_expected_cost_mean": float(np.mean([r["oracle_expected_cost"] for r in rs])),
            "total_cost_mean": float(tc.mean()), "total_cost_se": float(tc.std(ddof=1) / np.sqrt(len(tc))) if len(tc) > 1 else None,
            "total_cost_median": float(np.median(tc)), "total_cost_worst5_mean": float(np.sort(tc)[-n5:].mean()),
            "regret_mean": float(np.mean([r["regret_norm"] for r in rs])),
            "asks_per_ep": float(np.mean([r["n_ask"] for r in rs])), "checks_per_ep": float(np.mean([r["n_check"] for r in rs])),
            "useless_share": (sum(r["n_useless"] for r in rs) / q) if q else None,
            "useless_multi_share": (sum(r["n_useless_multi"] for r in rs) / q) if q else None,
            "valuable_coverage": (sum(len(r["valuable_covered"]) for r in rs) / val) if val else None,
            "false_claim_adopted_rate": (np.mean([r["false_claim_adopted"] for r in fc]) if fc else None),
            "true_claim_rejected_rate": (np.mean([r["true_claim_rejected"] for r in tcl]) if tcl else None),
            "cut_rate": float(np.mean([bool(r["cut"]) for r in rs if r["cut"] is not None])) if any(r["cut"] is not None for r in rs) else None,
            "failure_rate": float(np.mean([r["failure"] is not None for r in rs])),
        }
    return out


ORACLE_METHOD = "B5"   # the oracle end of every comparison (writing session 12/05): B5's own rb_cost, paired


def paired(rows: list[dict], a: str, b: str, metric: str = "rb_cost") -> dict:
    """Paired difference (a - b) in `metric` (default the RB cost) on shared scenarios, with se, sd (the sigma for a
    power statement) and a scenario bootstrap 95% interval. b may be "Oracle": B5 (the oracle policy) on the same
    scenarios, as one more paired method."""
    bm = ORACLE_METHOD if b == "Oracle" else b
    da = {r["scenario_id"]: r[metric] for r in rows if r["method"] == a}
    db = {r["scenario_id"]: r[metric] for r in rows if r["method"] == bm}
    ids = sorted(set(da) & set(db))
    d = np.array([da[i] - db[i] for i in ids])
    rng = np.random.default_rng(0)
    bs = [rng.choice(d, len(d)).mean() for _ in range(4000)] if len(d) else [np.nan]
    return {"a": a, "b": b, "metric": metric, "n": len(ids), "mean_diff": float(d.mean()) if len(d) else None,
            "se": float(d.std(ddof=1) / np.sqrt(len(d))) if len(d) > 1 else None,
            "ci95": [float(np.percentile(bs, 2.5)), float(np.percentile(bs, 97.5))], "sd_diff": float(d.std(ddof=1)) if len(d) > 1 else None}


def estimand(rows: list[dict], t: str, f: str) -> dict:
    """Primary estimand (m_t - m_f) / (m_t - Oracle) on shared scenarios, RB costs, the Oracle term B5's RB cost on the
    same scenarios; ratio of means with a scenario bootstrap 95% interval (resampling scenarios jointly)."""
    by = {m: {r["scenario_id"]: r["rb_cost"] for r in rows if r["method"] == m} for m in (t, f, ORACLE_METHOD)}
    ids = sorted(set(by[t]) & set(by[f]) & set(by[ORACLE_METHOD]))
    if not ids:
        return {"t": t, "f": f, "n": 0}
    T = np.array([by[t][i] for i in ids])
    O = np.array([by[ORACLE_METHOD][i] for i in ids])
    F = np.array([by[f][i] for i in ids])
    rng = np.random.default_rng(0)
    bs = []
    for _ in range(4000):
        k = rng.integers(0, len(ids), len(ids))
        den = T[k].mean() - O[k].mean()
        bs.append((T[k].mean() - F[k].mean()) / den if den != 0 else np.nan)
    den = T.mean() - O.mean()
    return {"t": t, "f": f, "n": len(ids), "m_t": float(T.mean()), "m_f": float(F.mean()), "oracle": float(O.mean()),
            "ratio": float((T.mean() - F.mean()) / den) if den != 0 else None,
            "ci95": [float(np.nanpercentile(bs, 2.5)), float(np.nanpercentile(bs, 97.5))],
            "t_minus_f": paired(rows, t, f), "t_minus_oracle": paired(rows, t, "Oracle")}


def rescore(rec: dict, scn: dict, tab: dict) -> dict:
    """Replay a run's tool calls on the given (canonical) table and score it there, so every run is judged on the
    same table whatever machine or solver version produced the table it ran on. An unfinished replay never ordered."""
    from ia_env import Episode
    if rec.get("mode") == "b1":                     # design B1: quantities written by the model (ia_b1.py)
        import ia_b1
        return ia_b1.rescore(rec, scn, tab)
    if rec.get("mode") == "b2":
        from ia_run_llm import B2Episode
        ep = B2Episode(scn, tab)
    else:
        ep = Episode(scn, tab)
    for c in rec["calls"]:
        if ep.done:
            break
        if c.get("tool") is None:                   # a recorded format failure ends the episode the same way
            ep.fail(c.get("error", "format failure"))
            break
        ep.call(c["tool"], c.get("args") if c.get("args") is not None else {})
    if not ep.done:
        ep.fail((rec.get("result") or {}).get("failure") or "reply without a valid tool call")
    return ep.result()


def model_rows(split: str, tags: list[str], pairs_by_id: dict) -> list[dict]:
    rows = []
    for tag in tags:
        for fp in sorted((RUNS / tag).glob("*.json")):
            rec = json.loads(fp.read_text(encoding="utf-8"))
            sid = rec["scenario_id"]
            if sid not in pairs_by_id:
                continue
            scn, tab = pairs_by_id[sid]
            res = rescore(rec, scn, tab)
            ann = annotate(scn, tab, rec.get("calls") or [], res)
            rows.append(row(tag, scn, res, ann, rb_cost(Problem(scn, tab), res, scn, tab)))
    return rows


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("what", choices=["tune-b3", "baselines", "runs"])
    ap.add_argument("--split", default="val")
    ap.add_argument("--tags", default="")
    ap.add_argument("--taus", default="", help="JSON {c_q: tau}; default: outputs/b3-tau.json")
    ap.add_argument("--pairs", default="", help="a:b,... paired RB differences a - b (b may be Oracle)")
    ap.add_argument("--estimand", default="", help="t:f,... (m_t - m_f) / (m_t - Oracle), e.g. text tag : full tag")
    a = ap.parse_args()
    OUT.mkdir(exist_ok=True)
    pairs = load_pairs(a.split)
    stamp = time.strftime("%Y%m%d-%H%M%S")
    vtag = "" if VERSION == "v1" else f"-{VERSION}"          # v2 / s12 outputs never overwrite v1's
    tau_file = OUT / f"b3-tau{vtag}.json"
    if a.what == "tune-b3":
        res = {}
        for cq in sorted({p[0]["costs"]["c_q"] for p in pairs}):
            sub = [p for p in pairs if p[0]["costs"]["c_q"] == cq]
            scores = {}
            for tau in TAU_GRID:
                tot = []
                for scn, tab in sub:
                    P = Problem(scn, tab)
                    tot.append(run_structured(B3(P, tau), P, tab)["total_cost"])
                scores[str(tau)] = float(np.mean(tot))
            best = min(scores, key=scores.get)
            res[str(cq)] = {"tau": float(best), "scenarios": len(sub), "mean_total_cost_by_tau": scores}
            print(cq, res[str(cq)])
        tau_file.write_text(json.dumps({k: v["tau"] for k, v in res.items()}, indent=1), encoding="utf-8")
        (OUT / f"b3-tune{vtag}-{a.split}-{stamp}.json").write_text(json.dumps(res, indent=1), encoding="utf-8")
        return
    taus = json.loads(a.taus) if a.taus else (json.loads(tau_file.read_text()) if tau_file.exists() else {})
    rows = baseline_rows(pairs, taus)
    if a.what == "runs":
        by_id = {s["scenario_id"]: (s, t) for s, t in pairs}
        mrows = model_rows(a.split, [t for t in a.tags.split(",") if t], by_id)
        ids = {r["scenario_id"] for r in mrows}
        rows = [r for r in rows if r["scenario_id"] in ids] + mrows
    summ = {"overall": summarize(rows), "by_c_q": summarize(rows, "c_q"), "by_stakes": summarize(rows, "stakes_group"),
            "taus": taus, "split": a.split, "note": "development evidence (validation split)"}
    methods = sorted({r["method"] for r in rows})
    summ["paired_vs_B2rule"] = [paired(rows, m, "B2rule") for m in methods if m != "B2rule"]
    summ["paired_vs_B2rule_realized"] = [paired(rows, m, "B2rule", "total_cost") for m in methods if m != "B2rule"]
    # gap closed (RB costs; the oracle end is B5's exact expected cost on the same scenarios)
    b2 = summ["overall"].get("B2rule", {}).get("rb_cost_mean")
    b5 = summ["overall"].get(ORACLE_METHOD, {}).get("rb_cost_mean")
    if b2 is not None and b5 is not None and b2 != b5:
        summ["gap_closed_vs_B2rule_Oracle"] = {m: (b2 - summ["overall"][m]["rb_cost_mean"]) / (b2 - b5) for m in methods}
    summ["pairs"] = [paired(rows, *p.split(":")) for p in a.pairs.split(",") if p]
    summ["estimand"] = [estimand(rows, *p.split(":")) for p in a.estimand.split(",") if p]
    print(f"{'method':<22}{'n':>4}  {'RB cost (se)':>16}  {'realized mean / median / worst5%':>34}  {'asks':>5} {'checks':>6} "
          f"{'fail':>5}")
    for m, s in summ["overall"].items():
        print(f"{m:<22}{s['episodes']:>4}  {s['rb_cost_mean']:>8.3f} ({s['rb_cost_se'] or 0:.3f})  "
              f"{s['total_cost_mean']:>12.3f} / {s['total_cost_median']:.3f} / {s['total_cost_worst5_mean']:.3f}  "
              f"{s['asks_per_ep']:>5.2f} {s['checks_per_ep']:>6.2f} {s['failure_rate']:>5.2f}")
    if ORACLE_METHOD in summ["overall"]:
        print(f"Oracle term = {ORACLE_METHOD} RB {b5:.3f}; exact expected cost from the opener (reference only) "
              f"{summ['overall'][ORACLE_METHOD]['oracle_expected_cost_mean']:.3f}")
    for p in summ["pairs"]:
        if p.get("mean_diff") is None:
            print(f"paired RB {p['a']} - {p['b']}: no common scenarios (is {p['a']} in --tags?)")
            continue
        print(f"paired RB {p['a']} - {p['b']}: {p['mean_diff']:+.3f} (se {p['se']:.3f}, sd {p['sd_diff']:.3f}, n {p['n']})")
    for e in summ["estimand"]:
        if e.get("ratio") is not None:
            print(f"estimand ({e['t']} - {e['f']}) / ({e['t']} - Oracle): {e['ratio']:.3f} [{e['ci95'][0]:.3f}, "
                  f"{e['ci95'][1]:.3f}], n {e['n']}; m_t {e['m_t']:.3f}, m_f {e['m_f']:.3f}, Oracle {e['oracle']:.3f}; "
                  f"t - f sd {e['t_minus_f']['sd_diff']:.3f}")
    name = f"eval-{a.what}{vtag}-{a.split}-{stamp}"
    (OUT / f"{name}.json").write_text(json.dumps({"summary": summ, "rows": rows}, indent=1, default=str), encoding="utf-8")
    print("wrote", OUT / f"{name}.json")


if __name__ == "__main__":
    main()
