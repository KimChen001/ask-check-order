"""Hedged no-question reference row (writing session's P8, 12/04). Diagnostic only: training, the environment and the
agent's action set are unchanged. CPU only; validation scenarios = development evidence.

"Oracle, no questions" (ia_policies.OracleNoAsk, ia_rules "or_noask") stops at the opener and places the table order
of one basis: the posterior-best of the per-type orders. The Bayes no-question decision may be an order that no single
type would choose (a hedge). Here, at a knowledge state K with type posterior p(v | K), the candidates are
  - every table order q_b (the set OracleNoAsk picks from), and
  - two mixture SAA orders: the exact minimizer, over saa.py's feasible set with budget B, of
        sum_v p(v | K) / C[v, v] * F_v(q),
    F_v = the 200-sample SAA cost (the table's in-sample draws) under type v's position and shortage costs, i.e. the
    posterior-expected relative regret before any cut. Solved by ia_exact's branch and bound with the mixture cost per
    item (ia_exact's per-item cost function is swapped in for the call; ia_exact.py and saa.py are not changed).
    B = B0: never cut under either budget, so this is exact among orders spending at most B0.
    B = B1 = B0 (1 + phi): the cut and overspend charge under a fixed budget are ignored in the solve (scored below).
Every candidate is scored as the environment scores an order:
    r(q, v) = (C_v(cut_beta(q)) - C[v, v]) / C[v, v] + psi * [cut fires],
C_v on the table's 20,000 held-out samples (checked equal to ia_policies.Problem.r for every table order). The hedged
stop takes the candidate with the lowest posterior-expected r, so it is never worse than OracleNoAsk at any state.
HedgedOracle = the B5 oracle (same ask / check prices, same backward induction) with the hedged stop at every state.
Not the exact Bayes decision over all orders: above B0 the cut makes the objective non-separable.

Per scenario, at the realized opener: posterior-expected regret (+ question costs for the oracles) and the realized
regret under the scenario's true type, for OracleNoAsk, HedgedNoAsk, Oracle (B5) and HedgedOracle.

    IA_VERSION=v2 python ia_hedged.py --split val --first 0 --count 100            # adds the hedged oracle
    IA_VERSION=v2 python ia_hedged.py --split val --first 0 --count 500 --no-oracle
"""
from __future__ import annotations

import os

os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")

import argparse
import json
import time
from contextlib import contextmanager

import numpy as np

import ia_exact
from ia_common import OUT, SCEN, TABLES, VERSION
from ia_policies import ITEMS, Oracle, Problem
from ia_table import Arrays, cut


@contextmanager
def _item_cost(fn):
    orig = ia_exact.item_costs
    ia_exact.item_costs = fn
    try:
        yield
    finally:
        ia_exact.item_costs = orig


class Scorer:
    """Environment score of any order under every true type, and the mixture SAA order for a posterior."""

    def __init__(self, P: Problem, A: Arrays):
        self.P, self.A = P, A
        self.opt = P.opt
        self.psi = float(P.scn["costs"].get("psi", 0.0))
        self.uses = (0, 1) if A.I[1] is not None else (0,)
        self.pis = np.array([A.pi(k) for (k, _, _) in P.bases])

    def r(self, q: np.ndarray) -> np.ndarray:
        A, P = self.A, self.P
        out = np.full(len(P.bases), np.nan)
        for bt in (0, 1):
            qc, flag = cut(q, A.c, A.qmin, A.B[bt])
            for ut in self.uses:
                over, under = A.parts(A.I[ut], qc)
                for vi, (kv, bv, uv) in enumerate(P.bases):
                    if bv == bt and uv == ut:
                        cv = float(A.h @ over + A.pi(kv) @ under)
                        out[vi] = (cv - self.opt[vi]) / self.opt[vi] + (self.psi if flag else 0.0)
        return out

    def mixture(self, pv: np.ndarray, B: float) -> dict:
        A, P = self.A, self.P
        w = pv / self.opt
        groups = []
        for ut in self.uses:
            m = np.array([uv == ut for (_, _, uv) in P.bases]) & (w > 0)
            if m.any():
                groups.append((A.I[ut], float(w[m].sum()), w[m] @ self.pis[m]))

        def cost(hi, _pi, _I, _D, qs):
            i = int(hi)
            D = A.D[i]
            tot = np.zeros(len(qs))
            for I, W, Pi in groups:
                pos = I[i] + qs[:, None]
                tot += W * A.h[i] * np.maximum(pos - D[None, :], 0).mean(axis=1)
                tot += Pi[i] * np.maximum(D[None, :] - pos, 0).mean(axis=1)
            return tot

        Imin = np.min([g[0] for g in groups], axis=0)
        with _item_cost(cost):
            sol = ia_exact.solve(A.c, np.arange(A.n, dtype=float), np.zeros(A.n), Imin, A.qmin, A.D, B)
        return sol


class HedgedOracle(Oracle):
    """B5 with the hedged stop: at each knowledge state, the best of the table orders and the two mixture orders."""

    def __init__(self, P: Problem, S: Scorer):
        super().__init__(P)
        self.S = S
        self.R_table = P.r
        self.choice: dict = {}

    def stop(self, K: dict) -> tuple[float, tuple]:
        key = self.P.key_of(K)
        if key in self.choice:
            c = self.choice[key]
            return c["value"], key
        pv = self.P.type_probs(K, self.post)
        pv = pv / pv.sum()
        exp_t = self.R_table @ pv
        b = int(np.argmin(exp_t))
        best = {"kind": "table", "basis": b, "rvec": self.R_table[b], "exp": float(exp_t[b]),
                "spend": float(self.S.A.c @ np.array(self.P.scn_q[b]))}
        for name, B in (("mix_B0", self.S.A.B[0]), ("mix_B1", self.S.A.B[1])):
            sol = self.S.mixture(pv, B)
            rv = self.S.r(sol["q"])
            e = float(rv @ pv)
            if e < best["exp"] - 1e-12:
                best = {"kind": name, "q": sol["q"].tolist(), "rvec": rv, "exp": e, "spend": float(sol["spend"])}
        best["value"] = -best["exp"]
        self.choice[key] = best
        return best["value"], key


def realized(orc, P: Problem, place_r) -> tuple[float, int]:
    """Follow the oracle's actions from the opener with the scenario's true answers."""
    K = dict(P.K0)
    cost, asks = 0.0, 0
    vt = P.idx[(P.truth["key"], P.truth["budget"], P.truth["claim"])]
    while True:
        a = orc.act(K)
        if a[0] == "place":
            return cost + float(place_r(a[1])[vt]), asks
        u = a[1]
        cost += P.cost[u]
        K = {**K, u: P.truth[u]}
        asks += 1


def evaluate(scn: dict, tab: dict, with_oracle: bool = True) -> dict:
    P = Problem(scn, tab)
    P.scn_q = tab["q"]
    A = Arrays(scn)
    S = Scorer(P, A)
    # the scorer reproduces the environment's regret for every table order
    for b, q in enumerate(tab["q"]):
        d = np.abs(S.r(np.array(q, dtype=float)) - P.r[b]).max()
        if d > 1e-9:
            raise RuntimeError(f"{scn['scenario_id']} basis {P.bases[b]}: scorer differs from the table by {d}")
    vt = P.idx[(P.truth["key"], P.truth["budget"], P.truth["claim"])]
    K0 = dict(P.K0)
    orc = Oracle(P)
    h = HedgedOracle(P, S)
    v0, b0 = orc.stop(K0)
    hv0, hk0 = h.stop(K0)
    c0 = h.choice[hk0]
    row = {"scenario_id": scn["scenario_id"], "n": P.n, "c_q": P.cost["key"],
           "claim_type": scn["claim"]["type"] if P.has_claim else "none",
           "key_hint": P.K0["key"] is not None, "budget_hint": P.K0["budget"] is not None,
           "noask_post": -v0, "noask_real": float(P.r[b0, vt]),
           "hedged_noask_post": -hv0, "hedged_noask_real": float(c0["rvec"][vt]),
           "hedged_noask_kind": c0["kind"], "hedged_noask_spend": c0["spend"],
           "noask_spend": float(A.c @ np.array(tab["q"][b0])), "B0": A.B[0], "B1": A.B[1]}
    if with_oracle:
        ov = orc.value(K0)[0]
        hov = h.value(K0)[0]
        o_real, o_asks = realized(orc, P, lambda b: P.r[b])
        h_real, h_asks = realized(h, P, lambda k: h.choice[k]["rvec"])
        row.update({"oracle_post": -ov, "oracle_real": o_real, "oracle_asks": o_asks,
                    "hedged_oracle_post": -hov, "hedged_oracle_real": h_real, "hedged_oracle_asks": h_asks,
                    "oracle_first": orc.act(K0)[1] if orc.act(K0)[0] == "ask" else "place",
                    "hedged_oracle_first": h.act(K0)[1] if h.act(K0)[0] == "ask" else "place",
                    "hedged_states_mixture": sum(c["kind"] != "table" for c in h.choice.values()),
                    "hedged_states": len(h.choice)})
    return row


def summarize(rows: list[dict]) -> dict:
    keys = [k for k in ("noask_post", "hedged_noask_post", "noask_real", "hedged_noask_real", "oracle_post",
                        "hedged_oracle_post", "oracle_real", "hedged_oracle_real", "oracle_asks", "hedged_oracle_asks")
            if k in rows[0]]
    out = {"scenarios": len(rows)}
    for k in keys:
        x = np.array([r[k] for r in rows], dtype=float)
        out[k] = float(x.mean())
        out[k + "_se"] = float(x.std(ddof=1) / np.sqrt(len(x))) if len(x) > 1 else 0.0
    d = np.array([r["noask_post"] - r["hedged_noask_post"] for r in rows])
    out["hedge_gain_post_mean"] = float(d.mean())
    out["share_mixture_at_opener"] = float(np.mean([r["hedged_noask_kind"] != "table" for r in rows]))
    out["kinds_at_opener"] = {k: int(sum(r["hedged_noask_kind"] == k for r in rows)) for k in ("table", "mix_B0", "mix_B1")}
    if "oracle_post" in out:
        gap = out["noask_post"] - out["oracle_post"]
        out["ask_gap_noask_minus_oracle"] = gap
        out["share_of_ask_gap_closed_by_hedging"] = (out["noask_post"] - out["hedged_noask_post"]) / gap if gap > 0 else None
        out["ask_gap_hedged"] = out["hedged_noask_post"] - out["hedged_oracle_post"]
    groups = {}
    for g in ("c_q", "claim_type", "key_hint", "budget_hint", "n"):
        for val in sorted({str(r[g]) for r in rows}):
            sub = [r for r in rows if str(r[g]) == val]
            e = {"count": len(sub), "noask_post": float(np.mean([r["noask_post"] for r in sub])),
                 "hedged_noask_post": float(np.mean([r["hedged_noask_post"] for r in sub]))}
            if "oracle_post" in sub[0]:
                e["oracle_post"] = float(np.mean([r["oracle_post"] for r in sub]))
                e["hedged_oracle_post"] = float(np.mean([r["hedged_oracle_post"] for r in sub]))
            groups[f"{g}={val}"] = e
    out["groups"] = groups
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--split", default="val")
    ap.add_argument("--first", type=int, default=0)
    ap.add_argument("--count", type=int, default=100)
    ap.add_argument("--no-oracle", action="store_true")
    a = ap.parse_args()
    t0 = time.time()
    paths = sorted((TABLES / a.split).glob("*.json"))[a.first:a.first + a.count]
    rows = []
    for tp in paths:
        scn = json.loads((SCEN / a.split / tp.name).read_text(encoding="utf-8"))
        tab = json.loads(tp.read_text(encoding="utf-8"))
        rows.append(evaluate(scn, tab, not a.no_oracle))
        r = rows[-1]
        print(f"{r['scenario_id']}: noask {r['noask_post']:.4f} hedged {r['hedged_noask_post']:.4f} ({r['hedged_noask_kind']})"
              + (f"  oracle {r['oracle_post']:.4f} hedged-oracle {r['hedged_oracle_post']:.4f}" if "oracle_post" in r else ""),
              flush=True)
    s = summarize(rows)
    s.update({"split": a.split, "first": a.first, "seconds": round(time.time() - t0, 1),
              "note": "development evidence (validation split); diagnostic reference row, not an arm"})
    print(json.dumps({k: v for k, v in s.items() if k != "groups"}, indent=1))
    vtag = "" if VERSION == "v1" else f"-{VERSION}"
    p = OUT / f"hedged{vtag}-{a.split}-{a.first}-{a.first + len(rows)}-{time.strftime('%Y%m%d-%H%M%S')}.json"
    p.write_text(json.dumps({"summary": s, "rows": rows}, indent=1, default=float), encoding="utf-8")
    print("wrote", p)


if __name__ == "__main__":
    main()
