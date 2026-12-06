"""Loss decomposition of Proposition 1 (paper, Metrics / Appendix "Proofs") and the Rao-Blackwellized total cost.
Validation numbers are development evidence.

    python ia_decomp.py selftest --split val --max 60          # exact check on structured policies (no noise)
    python ia_decomp.py runs --split val --tags warm4b-v2,pre4b-v2 --baselines

For an episode, replay its tool calls on the canonical table (as ia_eval.rescore does) and track the knowledge state
K_t (hints, then each answer or check). Each charged ask or check is a decision with loss
    Delta_t = V*(K_t) - Q*(K_t, a_t),   Q*(K, learn u) = -c(u) + E_w[V*(K + u=w)]   (u already known: -c(u) + V*(K)),
where V* is the oracle's backward-induction value (B5, ia_policies.Oracle). Previews and calls that charge nothing
have loss 0. The final decision is the order on basis b, with loss
    (V*(K_T) - S(K_T))  [ordered too early]  +  (S(K_T) - Q*(K_T, b))  [wrong basis given what was known],
S(K) = max_b -E[r(b, H) | K], or, when the episode ends without an order, V*(K_T) - Q*(K_T, none) with
Q*(K, none) = -E[r_none(H) | K] (regret of ordering nothing, as Episode.result scores a failure) [failure].
E[sum of losses] = E[cost] - E[oracle cost] (Proposition 1); per episode the two differ by zero-mean noise from the
answers. The Rao-Blackwellized cost replaces the realized regret by its expectation given K_T and the final decision:
prices paid + E[r | K_T, a_T]. B1 runs (the model writes quantities, no basis) are not decomposed.
"""
from __future__ import annotations

import os

os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")

import argparse
import copy
import json
import time
from collections import defaultdict

import numpy as np

from ia_common import OUT, RUNS, VERSION
from ia_env import Episode
from ia_policies import B4, ITEMS, B2Rule, Oracle, OracleNoAsk, Problem, SimpleRule

PARTS = ("asks_checks", "too_early", "wrong_basis", "failure")


def _posterior(P: Problem, orc: Oracle, K: dict) -> np.ndarray:
    pv = P.type_probs(K, orc.post)
    return pv / pv.sum()


def decompose(scn: dict, tab: dict, calls: list[dict], mode: str = "agent", P: Problem | None = None,
              orc: Oracle | None = None) -> dict:
    P = P or Problem(scn, tab)
    orc = orc or Oracle(P)
    if mode == "b2":
        from ia_run_llm import B2Episode
        ep = B2Episode(scn, tab)
    else:
        ep = Episode(scn, tab)
    opt = np.diag(np.array(tab["C"], dtype=float))
    r_none = (np.array(tab["Z0"], dtype=float) - opt) / opt
    K = dict(P.K0)
    v0 = orc.value(dict(P.K0))[0]
    steps, prices = [], 0.0
    for c in calls:
        if ep.done:
            break
        if c.get("tool") is None:
            ep.fail(c.get("error", "format failure"))
            break
        n_key, n_bud, n_chk = ep.n_ask["key_item"], ep.n_ask["budget"], ep.n_check
        ep.call(c["tool"], c.get("args") if c.get("args") is not None else {})
        if ep.n_check > n_chk:
            u = "claim"
        elif ep.n_ask["key_item"] > n_key:
            u = "key"
        elif ep.n_ask["budget"] > n_bud:
            u = "budget"
        else:
            continue                                   # preview, order, or a call that charged nothing
        V = orc.value(K)[0]
        known = K[u] is not None
        if known:
            q = -P.cost[u] + V
        else:
            q = -P.cost[u] + sum(pr * orc.value({**K, u: w})[0] for w, pr in orc._cond(K, u).items() if pr > 0)
        steps.append({"item": u, "repeat": known, "loss": V - q, "oracle_action": list(orc.act(K))})
        prices += P.cost[u]
        K[u] = P.truth[u]
    if not ep.done:
        ep.fail("reply without a valid tool call")
    V = orc.value(K)[0]
    pv = _posterior(P, orc, K)
    exp_b = -(P.r @ pv)                                # Q*(K_T, b) for every basis
    S = float(exp_b.max())
    q_none = float(-(r_none @ pv))
    parts = {"asks_checks": float(sum(s["loss"] for s in steps)), "too_early": 0.0, "wrong_basis": 0.0, "failure": 0.0}
    if ep.basis is not None:
        bi = P.idx[tuple(ep.basis)]
        parts["too_early"] = V - S
        parts["wrong_basis"] = S - float(exp_b[bi])
        exp_regret = -float(exp_b[bi])
        # items in which the chosen basis differs from the nearest best basis (ties: bases with the same expected reward
        # differ in items that do not matter, so compare with the tied best basis closest to the chosen one)
        tied = [P.bases[i] for i in np.flatnonzero(exp_b >= S - 1e-12)]
        best = min(tied, key=lambda b: sum(b[j] != P.bases[bi][j] for j in range(len(ITEMS))))
        diff_items = [it for j, it in enumerate(ITEMS) if P.bases[bi][j] != best[j]]
    else:
        parts["failure"] = V - q_none
        exp_regret = -q_none
        diff_items = None
    res = ep.result()
    return {"oracle_cost": -v0, "total_cost": res["total_cost"], "excess": res["total_cost"] + v0,
            "rb_cost": prices + exp_regret, "parts": parts, "loss_sum": float(sum(parts.values())),
            "steps": steps, "ordered": ep.basis is not None, "basis_vs_best": diff_items,
            "none_beats_bases": q_none > S + 1e-12, "c_q": P.cost["key"], **opener_groups(scn)}


def opener_groups(scn: dict) -> dict:
    """What is known at the opener, for the subgroup alarm."""
    cl = scn.get("claim")
    j = scn.get("track_record_j")
    return {"claim_type": cl["type"] if cl else "none", "key_hint": scn["hints"]["key_item"] is not None,
            "budget_hint": scn["hints"]["budget"] is not None, "n_items": len(scn["items"]),
            "track_j": ("none" if not cl else "0-4" if j <= 4 else "5-7" if j <= 7 else "8-10")}


ALARM_GROUPS = ("c_q", "claim_type", "key_hint", "budget_hint", "n_items", "track_j")


def alarm(rows: list[dict], min_rows: int = 20) -> dict:
    """Proposition 1 alarm (panel P3). Given the opener, no policy's expected cost can be below the oracle's, so in
    any subgroup defined by the opener the mean of (realized cost - oracle expected cost) is >= 0 in expectation.
    A clearly negative mean means information the oracle's model does not have (a leak). Reports the most negative
    z per method and every subgroup with z < -3 (with this many subgroups, z < -2 happens by chance)."""
    out = {}
    for m in sorted({r["method"] for r in rows}):
        rs = [r for r in rows if r["method"] == m]
        cells = []
        for g in ALARM_GROUPS:
            for v in sorted({r[g] for r in rs}, key=str):
                ex = np.array([r["excess"] for r in rs if r[g] == v])
                if len(ex) < min_rows:
                    continue
                se = float(ex.std(ddof=1) / np.sqrt(len(ex)))
                cells.append({"group": f"{g}={v}", "n": int(len(ex)), "excess_mean": float(ex.mean()), "se": se,
                              "z": float(ex.mean() / se) if se > 0 else 0.0})
        worst = min(cells, key=lambda c: c["z"]) if cells else None
        out[m] = {"cells": len(cells), "worst": worst, "flagged": [c for c in cells if c["z"] < -3],
                  "below_minus_2": sum(c["z"] < -2 for c in cells)}
    return out


# --------------------------------------------------------------------------- structured policies
def policies(P: Problem, scn: dict, rules: dict | None, taus: dict) -> dict:
    from ia_policies import B3
    from ia_rules import rule_for
    pols = {"B2rule": B2Rule(P), "B4": B4(P), "B5": Oracle(P), "OracleNoAsk": OracleNoAsk(P),
            "AskAll": SimpleRule(P, "ask", "ask", "check"),
            "B3": B3(P, taus.get(str(scn["costs"]["c_q"]), taus.get("default", 0.1)))}
    if rules is not None:
        pols["Fixed"] = SimpleRule(P, *rule_for(P, rules, "fixed"))
        pols["Track"] = SimpleRule(P, *rule_for(P, rules, "track"))
    return pols


def drive(pol, P: Problem, tab: dict) -> list[dict]:
    """Run a structured policy in an Episode and return its calls (as run_structured does)."""
    from ia_policies import basis_args
    ep = Episode(P.scn, tab)
    K = dict(P.K0)
    while not ep.done:
        a = pol.act(K)
        if a[0] == "place":
            ep.call("place_order", basis_args(P, a[1]))
        else:
            u = a[1]
            ep.call("check_records", {}) if u == "claim" else ep.call("ask_buyer", {"topic": "key_item" if u == "key" else "budget"})
            K[u] = P.truth[u]
    return [{k: c[k] for k in ("tool", "args") if k in c} for c in ep.calls]


def with_truth(scn: dict, v: tuple) -> dict:
    s2 = copy.deepcopy(scn)
    k, b, t = v
    s2["hidden"]["k"] = k
    s2["hidden"]["beta"] = "flexible" if b else "fixed"
    if scn["claim"] is not None:
        s2["hidden"]["claim_true"] = bool(t)
    return s2


def selftest(pairs, rules, taus) -> dict:
    """For every structured policy and scenario, enumerate the hidden type: sum_v p(v | opener) * (sum of losses) must
    equal sum_v p(v | opener) * (total cost) - oracle cost, and the same for the Rao-Blackwellized cost. Exact."""
    worst = defaultdict(float)
    worst_rb = defaultdict(float)
    b5_loss = 0.0
    none_wins = 0
    for scn, tab in pairs:
        P0 = Problem(scn, tab)
        orc0 = Oracle(P0)
        pv0 = _posterior(P0, orc0, P0.K0)
        for name in policies(P0, scn, rules, taus):
            lhs = rhs = rb = 0.0
            for vi, v in enumerate(P0.bases):
                if pv0[vi] <= 0:
                    continue
                s2 = with_truth(scn, v)
                P = Problem(s2, tab)
                pol = policies(P, s2, rules, taus)[name]
                d = decompose(s2, tab, drive(pol, P, tab), P=P)
                lhs += pv0[vi] * d["loss_sum"]
                rhs += pv0[vi] * d["excess"]
                rb += pv0[vi] * (d["rb_cost"] - d["total_cost"])
                none_wins += d["none_beats_bases"]
                if name == "B5":
                    b5_loss = max(b5_loss, d["loss_sum"])
            worst[name] = max(worst[name], abs(lhs - rhs))
            worst_rb[name] = max(worst_rb[name], abs(rb))
    return {"scenarios": len(pairs), "max_abs_identity_gap": dict(worst), "max_abs_rb_mean_gap": dict(worst_rb),
            "max_B5_loss": b5_loss, "states_where_no_order_beats_every_basis": none_wins}


# --------------------------------------------------------------------------- value-of-information ladder
def value_restricted(orc: Oracle, K: dict, allowed: frozenset, memo: dict) -> float:
    """The oracle's backward-induction value from K when only the items in `allowed` can be asked or checked."""
    P = orc.P
    key = (allowed, P.key_of(K))
    if key not in memo:
        best = orc.stop(K)[0]
        for u in P.unknown(K):
            if u in allowed:
                v = -P.cost[u] + sum(pr * value_restricted(orc, {**K, u: w}, allowed, memo)
                                     for w, pr in orc._cond(K, u).items() if pr > 0)
                best = max(best, v)
        memo[key] = best
    return memo[key]


def ladder_row(scn: dict, tab: dict) -> dict:
    """Exact expected total costs given the opener (no sampling): the oracle ordering at once (= EVPI, since ordering on
    the true basis has zero regret), the oracle allowed only to ask, only to check, and fully (B5), and the No-ask rule
    (B2rule's fixed defaults). Paper appendix "Value of information". Conditional on each scenario's realized opener,
    like the methods evaluated on the same scenarios; ia_rules.exact_means instead averages over the generator's
    openers, so the two differ when a split's realized hint rates differ from the generator's (S12 train: 55.7% vs 50%)."""
    P = Problem(scn, tab)
    orc = Oracle(P)
    memo: dict = {}
    K0 = dict(P.K0)
    full = value_restricted(orc, K0, frozenset(ITEMS), memo)
    assert abs(full - orc.value(K0)[0]) < 1e-12
    pv = _posterior(P, orc, K0)
    return {"scenario_id": scn["scenario_id"], "c_q": P.cost["key"], "has_claim": P.has_claim,
            "evpi": -orc.stop(K0)[0], "ask_only": -value_restricted(orc, K0, frozenset({"key", "budget"}), memo),
            "check_only": -value_restricted(orc, K0, frozenset({"claim"}), memo), "oracle": -full,
            "no_ask_rule": float(P.r[B2Rule(P).basis()] @ pv)}


def ladder(pairs) -> dict:
    rows = [ladder_row(s, t) for s, t in pairs]
    out = {}
    for name, rs in [("all", rows)] + [(f"c_q={cq}", [r for r in rows if r["c_q"] == cq])
                                       for cq in sorted({r["c_q"] for r in rows})]:
        m = {k: float(np.mean([r[k] for r in rs])) for k in ("evpi", "ask_only", "check_only", "oracle", "no_ask_rule")}
        out[name] = {"scenarios": len(rs), **m,
                     "net_value_ask_and_check": m["evpi"] - m["oracle"],
                     "net_value_ask_only": m["evpi"] - m["ask_only"],
                     "net_value_check_only": m["evpi"] - m["check_only"],
                     "share_of_evpi_not_worth_recovering": m["oracle"] / m["evpi"] if m["evpi"] > 0 else None,
                     "loss_from_fixed_defaults": m["no_ask_rule"] - m["evpi"]}
    return {"by_group": out, "rows": rows}


# --------------------------------------------------------------------------- summaries
def summarize(rows: list[dict], by: str | None = None) -> dict:
    groups = defaultdict(list)
    for r in rows:
        groups[(r["method"],) + ((r[by],) if by else ())].append(r)
    out = {}
    for key, rs in sorted(groups.items(), key=lambda kv: str(kv[0])):
        n = len(rs)

        def m_se(x):
            x = np.asarray(x, dtype=float)
            return float(x.mean()), (float(x.std(ddof=1) / np.sqrt(n)) if n > 1 else None)
        tc, tc_se = m_se([r["total_cost"] for r in rs])
        rb, rb_se = m_se([r["rb_cost"] for r in rs])
        ex = np.array([r["excess"] for r in rs])
        ls = np.array([r["loss_sum"] for r in rs])
        resid, resid_se = m_se(ex - ls)
        ordered = [r for r in rs if r["ordered"]]
        out[" | ".join(map(str, key))] = {
            "episodes": n, "total_cost_mean": tc, "total_cost_se": tc_se, "rb_cost_mean": rb, "rb_cost_se": rb_se,
            "oracle_cost_mean": float(np.mean([r["oracle_cost"] for r in rs])),
            "excess_mean": float(ex.mean()), "loss_sum_mean": float(ls.mean()),
            "residual_mean": resid, "residual_se": resid_se,
            **{f"{p}_mean": float(np.mean([r["parts"][p] for r in rs])) for p in PARTS},
            **{f"{p}_share": (float(np.mean([r["parts"][p] for r in rs])) / float(ls.mean()) if ls.mean() > 0 else None)
               for p in PARTS},
            "orders_with_wrong_basis": float(np.mean([r["parts"]["wrong_basis"] > 1e-12 for r in ordered])) if ordered else None,
            "orders_too_early": float(np.mean([r["parts"]["too_early"] > 1e-12 for r in ordered])) if ordered else None,
            "wrong_item_share": ({it: float(np.mean([it in r["basis_vs_best"] for r in ordered])) for it in ITEMS}
                                 if ordered else None),
            "failure_rate": float(np.mean([not r["ordered"] for r in rs]))}
    return out


def main():
    from ia_eval import load_pairs
    ap = argparse.ArgumentParser()
    ap.add_argument("what", choices=["selftest", "runs", "ladder"])
    ap.add_argument("--split", default="val")
    ap.add_argument("--tags", default="")
    ap.add_argument("--baselines", action="store_true", help="also decompose the structured reference rows")
    ap.add_argument("--max", type=int, default=0)
    a = ap.parse_args()
    pairs = load_pairs(a.split)
    if a.max:
        pairs = pairs[:a.max]
    rules = None
    if VERSION != "v1" and (OUT / f"rules-{VERSION}.json").exists():
        rules = json.loads((OUT / f"rules-{VERSION}.json").read_text(encoding="utf-8"))["choice"]
    vtag = "" if VERSION == "v1" else f"-{VERSION}"
    tau_file = OUT / f"b3-tau{vtag}.json"
    taus = json.loads(tau_file.read_text()) if tau_file.exists() else {}
    stamp = time.strftime("%Y%m%d-%H%M%S")
    if a.what == "selftest":
        t0 = time.time()
        res = selftest(pairs, rules, taus)
        res["seconds"] = round(time.time() - t0, 1)
        print(json.dumps(res, indent=1))
        ok = (max(res["max_abs_identity_gap"].values()) < 1e-9 and max(res["max_abs_rb_mean_gap"].values()) < 1e-9
              and res["max_B5_loss"] < 1e-9)
        print("selftest", "passed" if ok else "FAILED")
        return
    if a.what == "ladder":
        res = ladder(pairs)
        for g, s in res["by_group"].items():
            print(f"{g:10s} n={s['scenarios']:4d} no-ask oracle (EVPI) {s['evpi']:.4f}  ask-only {s['ask_only']:.4f}  "
                  f"check-only {s['check_only']:.4f}  oracle {s['oracle']:.4f}  No-ask rule {s['no_ask_rule']:.4f}  "
                  f"| net value ask+check {s['net_value_ask_and_check']:.4f}  fixed-default loss "
                  f"{s['loss_from_fixed_defaults']:.4f}")
        p = OUT / f"ladder{vtag}-{a.split}-{stamp}.json"
        p.write_text(json.dumps({**res, "split": a.split, "note": "exact expectations given each opener"}, indent=1),
                     encoding="utf-8")
        print("wrote", p)
        return
    by_id = {s["scenario_id"]: (s, t) for s, t in pairs}
    rows, skipped = [], defaultdict(int)
    for tag in [t for t in a.tags.split(",") if t]:
        for fp in sorted((RUNS / tag).glob("*.json")):
            rec = json.loads(fp.read_text(encoding="utf-8"))
            if rec["scenario_id"] not in by_id:
                continue
            if rec.get("mode") == "b1":
                skipped[tag] += 1
                continue
            scn, tab = by_id[rec["scenario_id"]]
            d = decompose(scn, tab, rec["calls"], rec.get("mode", "agent"))
            rows.append({"method": tag, "scenario_id": rec["scenario_id"], **d})
    if a.baselines:
        ids = {r["scenario_id"] for r in rows} or set(by_id)
        for sid in sorted(ids):
            scn, tab = by_id[sid]
            P = Problem(scn, tab)
            for name, pol in policies(P, scn, rules, taus).items():
                d = decompose(scn, tab, drive(pol, P, tab), P=P)
                rows.append({"method": name, "scenario_id": sid, **d})
    summ = {"overall": summarize(rows), "by_c_q": summarize(rows, "c_q"), "skipped_b1": dict(skipped),
            "prop1_alarm": alarm(rows), "split": a.split, "note": "development evidence (validation split)"}
    for m, s in summ["overall"].items():
        print(f"{m:22s} n={s['episodes']:4d} cost {s['total_cost_mean']:.4f} (RB {s['rb_cost_mean']:.4f}) oracle "
              f"{s['oracle_cost_mean']:.4f} excess {s['excess_mean']:.4f} = asks {s['asks_checks_mean']:.4f} + early "
              f"{s['too_early_mean']:.4f} + basis {s['wrong_basis_mean']:.4f} + fail {s['failure_mean']:.4f} "
              f"(resid {s['residual_mean']:+.4f} se {s['residual_se'] if s['residual_se'] is None else round(s['residual_se'], 4)})")
    for m, al in summ["prop1_alarm"].items():
        w = al["worst"]
        print(f"alarm {m:22s} {al['cells']} subgroups, z<-2 in {al['below_minus_2']}, flagged (z<-3) {len(al['flagged'])}"
              + (f"; worst {w['group']} n={w['n']} mean {w['excess_mean']:+.4f} z {w['z']:+.2f}" if w else ""))
    p = OUT / f"decomp{vtag}-{a.split}-{stamp}.json"
    p.write_text(json.dumps({"summary": summ, "rows": rows}, indent=1, default=str), encoding="utf-8")
    print("wrote", p)


if __name__ == "__main__":
    main()
