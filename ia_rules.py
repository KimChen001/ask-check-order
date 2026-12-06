"""Exact expectations over the hidden draws and the simple reference rules (v2 reference rows, CPU only).

Ported from the writing session's v2 feasibility check (12/03, scratchpad v2check/feas.py, which matched
ia_policies.Oracle to 1e-16 on 60 training scenarios); here it reads each scenario's own generator settings and
prices and the regret matrix of ia_policies.Problem (which already carries the v2 overspend charge).

For one scenario's base (items, table, claim type, c_q) the expectation runs over everything hidden: the openers
(hints), rho, the track record j, the claim's truth and the buyer's type. Policies:
  oracle    Bayes-optimal ask / check / stop (backward induction; conditions on the opener incl. j)
  or_noask  the oracle forced to stop at the opener (second anchor)
  b2        no questions: hints, claim adopted, budget fixed, key none
  askall    ask every unknown, check the claim
  fixed     best of 18 rules (key ask / none; budget ask / fixed / flexible; claim check / adopt / keep snapshot),
            one per c_q, chosen on train
  track     per (c_q, claim type): key mode, budget mode and a claim action per track record j, chosen on train
The chosen rules are then run through ia_env.Episode as ia_policies.SimpleRule on realized draws.

    python ia_rules.py choose --train-count 4000 --out outputs/rules-<version>.json     # IA_VERSION picks the folders
"""
from __future__ import annotations

import os

os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")

import argparse
import json
from math import comb
from pathlib import Path

import numpy as np

from ia_common import OUT, SCEN, TABLES, VERSION
from ia_policies import Problem

KM = ("ask", 0)
BM = ("ask", 0, 1)
CA = ("check", 1, 0)
POLS = ("oracle", "or_noask", "b2", "askall", "fixed", "track")


def scen_eval(P: Problem) -> tuple[dict, np.ndarray]:
    """Exact expected total cost of the oracle, or_noask, askall and every simple rule for one scenario base.
    rule[a, b, c, j] = P(j) x E[cost | j] of key mode KM[a], budget mode BM[b], claim action CA[c]."""
    p = P.p
    n, has_c = P.n, P.has_claim
    T = 2 if has_c else 1
    nb = len(P.bases)
    Rt = np.zeros((nb, n + 1, 2, T))
    bidx = {}
    for vi, (k, be, t) in enumerate(P.bases):
        Rt[:, k, be, t] = P.r[:, vi]
        bidx[(k, be, t)] = vi
    cq, cc = P.cost["key"], (P.cost["claim"] if has_c else 0.0)
    TN = P.n_track
    if has_c:
        Pj = np.zeros(TN + 1)
        Pt = np.zeros((TN + 1, 2))
        for rho in p.rhos:
            w = 1.0 / len(p.rhos)
            for j in range(TN + 1):
                lk = w * comb(TN, j) * (1 - rho) ** j * rho ** (TN - j)
                Pj[j] += lk
                Pt[j, 1] += lk * (1 - rho)
                Pt[j, 0] += lk * rho
        Pt = Pt / Pj[:, None]
    else:
        Pj, Pt = np.ones(1), np.ones((1, 1))
    J = len(Pj)
    pk_unh = np.array([1 - p.p_key] + [p.p_key * (1 - p.p_hint) / n] * n)
    w_unh = 1 - p.p_key * p.p_hint
    key_op = [(p.p_key * p.p_hint / n, i, None) for i in range(1, n + 1)] + [(w_unh, None, pk_unh / w_unh)]
    pb = np.array([1 - p.p_flex, p.p_flex])
    bud_op = [(p.p_hint * pb[b], b, None) for b in (0, 1)] + [(1 - p.p_hint, None, pb)]
    one = lambda m, v: np.eye(m)[v]                                          # noqa: E731

    def stop(kd, bd, ct):
        X = np.einsum("bket,k,e->bt", Rt, kd, bd)
        if ct is not None:
            return np.full(J, X[:, ct].min())
        return (X @ Pt.T).min(axis=0)

    res = {"oracle": 0.0, "or_noask": 0.0, "askall": 0.0}
    rule = np.zeros((2, 3, 3, J))
    for wk, kv, kp in key_op:
        for wb, bv, bp in bud_op:
            w = wk * wb
            kd = one(n + 1, kv) if kv is not None else kp
            bd = one(2, bv) if bv is not None else bp
            ct0 = None if has_c else 0
            val = _value_fn(kd, bd, n, stop, Pt, cq, cc)
            res["oracle"] += w * float(Pj @ val(kv, bv, ct0))
            res["or_noask"] += w * float(Pj @ stop(kd, bd, ct0))
            res["askall"] += w * (cq * ((kv is None) + (bv is None)) + cc)
            for a, km in enumerate(KM):
                for b_, bm in enumerate(BM):
                    for c, ca in enumerate(CA):
                        cost = (cq if (kv is None and km == "ask") else 0.0) + (cq if (bv is None and bm == "ask") else 0.0)
                        cost += cc if (has_c and ca == "check") else 0.0
                        e = np.zeros(J)
                        for k in range(n + 1):
                            if kd[k] == 0:
                                continue
                            kh = k if (kv is not None or km == "ask") else 0
                            for be in (0, 1):
                                if bd[be] == 0:
                                    continue
                                bh = be if (bv is not None or bm == "ask") else bm
                                for t in range(T):
                                    th = 0 if not has_c else (t if ca == "check" else ca)
                                    e += kd[k] * bd[be] * Pt[:, t] * Rt[bidx[(kh, bh, th)], k, be, t]
                        rule[a, b_, c] += w * Pj * (e + cost)
    res["b2"] = float(rule[1, 1, 1].sum())
    return res, rule


def _value_fn(kd, bd, n, stop, Pt, cq, cc):
    memo = {}
    one = lambda m, v: np.eye(m)[v]                                          # noqa: E731

    def val(kk, bb, ct):
        key = (kk, bb, ct)
        if key in memo:
            return memo[key]
        v = stop(kd if kk is None else one(n + 1, kk), bd if bb is None else one(2, bb), ct)
        if kk is None:
            v = np.minimum(v, cq + sum(kd[w] * val(w, bb, ct) for w in range(n + 1) if kd[w] > 0))
        if bb is None:
            v = np.minimum(v, cq + sum(bd[w] * val(kk, w, ct) for w in (0, 1) if bd[w] > 0))
        if ct is None:
            v = np.minimum(v, cc + Pt[:, 0] * val(kk, bb, 0) + Pt[:, 1] * val(kk, bb, 1))
        memo[key] = v
        return v
    return val


def claim_type(P: Problem):
    return P.scn["claim"]["type"] if P.has_claim else None


def choose(train: list[Problem]) -> dict:
    """The fixed rule per c_q and the track-record rule per (c_q, claim type), by exact expected cost on train."""
    rows = [scen_eval(P)[1] for P in train]
    fixed, track = {}, {}
    for cq in sorted({P.cost["key"] for P in train}):
        A = sum(r.sum(axis=3) for P, r in zip(train, rows) if P.cost["key"] == cq)
        a, b, c = np.unravel_index(np.argmin(A), A.shape)
        fixed[str(cq)] = [KM[a], BM[b], CA[c]]
        for ty in (None, "stock", "po"):
            grp = [r for P, r in zip(train, rows) if P.cost["key"] == cq and claim_type(P) == ty]
            if not grp:
                continue
            Aj = sum(grp)
            Jn = Aj.shape[3]
            best = None
            for a in range(2):
                for b in range(3):
                    acts = Aj[a, b].argmin(axis=0)
                    tot = Aj[a, b][acts, np.arange(Jn)].sum()
                    if best is None or tot < best[0]:
                        best = (tot, a, b, acts)
            track[f"{cq}|{ty}"] = [KM[best[1]], BM[best[2]], [CA[x] for x in best[3]]]
    return {"fixed": fixed, "track": track}


def rule_for(P: Problem, choice: dict, kind: str) -> tuple:
    """(key_mode, budget_mode, claim action or per-j actions) for ia_policies.SimpleRule."""
    if kind == "fixed":
        return tuple(choice["fixed"][str(P.cost["key"])])
    km, bm, acts = choice["track"][f"{P.cost['key']}|{claim_type(P)}"]
    return km, bm, acts if P.has_claim else 0


def exact_means(probs: list[Problem], choice: dict) -> dict:
    """Mean exact expected total cost of each policy over the given scenario bases."""
    out = {k: [] for k in POLS}
    for P in probs:
        res, rule = scen_eval(P)
        for k in ("oracle", "or_noask", "b2", "askall"):
            out[k].append(res[k])
        km, bm, ca = choice["fixed"][str(P.cost["key"])]
        out["fixed"].append(float(rule[KM.index(km), BM.index(bm), CA.index(ca)].sum()))
        km, bm, acts = choice["track"][f"{P.cost['key']}|{claim_type(P)}"]
        r = rule[KM.index(km), BM.index(bm)]
        out["track"].append(float(sum(r[CA.index(acts[j] if P.has_claim else 0), j] for j in range(r.shape[1]))))
    return {k: float(np.mean(v)) for k, v in out.items()}


def load(split: str, first: int, count: int) -> list[Problem]:
    tabs = sorted((TABLES / split).glob("*.json"))[first:first + count]
    return [Problem(json.loads((SCEN / split / t.name).read_text(encoding="utf-8")),
                    json.loads(t.read_text(encoding="utf-8"))) for t in tabs]


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["choose"])
    ap.add_argument("--train-count", type=int, default=4000)
    ap.add_argument("--val-count", type=int, default=100)
    ap.add_argument("--out", default="")
    a = ap.parse_args()
    tr, va = load("train", 0, a.train_count), load("val", 0, a.val_count)
    ch = choose(tr)
    summ = {"version": VERSION, "train_n": len(tr), "val_n": len(va), "choice": ch,
            "exact_train": exact_means(tr, ch), "exact_val": exact_means(va, ch)}
    for s in ("exact_train", "exact_val"):
        m = summ[s]
        gap = m["or_noask"] - m["oracle"]
        best = min(m["fixed"], m["track"])
        print(s, " ".join(f"{k} {v:.4f}" for k, v in m.items()),
              f"| gap left after the best simple rule {(best - m['oracle']) / gap:.0%}" if gap > 0 else "")
    print("fixed rules:", ch["fixed"])
    out = Path(a.out or OUT / f"rules-{VERSION}.json")
    out.write_text(json.dumps(summ, indent=1), encoding="utf-8")
    print("->", out)
