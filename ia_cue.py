"""Option B, step 0 (writing-session spec interaction-agent-parse-breaks-test-spec-2026-12-04.md; owner 12/04 evening
"等步骤 0 再定"): the exact value of a reliability cue on the claim, CPU only. Development evidence; stays out of the
paper text.

v2c would draw a cue class c in {firm, hedged, plain} for the claim, given the claim's truth, with likelihoods L[t][c].
The cue depends only on the truth, so it is one more observed signal at the opener: the oracle's signal on the claim
becomes (j, c) instead of the track record j alone. No new scenarios or text are needed: everything is computed on the
v2 scenario bases and tables.

scen_cue below is ia_rules.scen_eval (read only, unchanged) with one change: the opener distribution of the claim's
signal (Pj) and the truth given the signal (Pt) run over the 3 (n_track + 1) pairs (j, c). With lik=None it is
scen_eval exactly, which the script checks.
  oracle       v2 oracle; ignoring the cue gives exactly this cost
  oracle_cue   backward induction with P(true | j, c)
  V_cue        oracle - oracle_cue: the most any reader of the cue can gain
  or_noask(_cue), and the track rule fitted on train per (c_q, claim type): key mode, budget mode and a claim action
  per j (no cue) or per (j, c) (cue), evaluated on val.

    IA_VERSION=v2 python ia_cue.py --train-count 4000 --val-count 500
"""
from __future__ import annotations

import os

os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")

import argparse
import json
import time
from math import comb
from pathlib import Path

import numpy as np

from ia_common import OUT, VERSION
from ia_policies import Problem
from ia_rules import BM, CA, KM, _value_fn, claim_type, load, scen_eval

CUES = ("firm", "hedged", "plain")
LIKS = {  # L[truth][cue class]; truth 1 = the claim is true
    "spec": {1: (0.5, 0.2, 0.3), 0: (0.2, 0.5, 0.3)},          # spec proposal, LR 2.5
    "strong": {1: (0.6, 0.15, 0.25), 0: (0.15, 0.6, 0.25)},    # sensitivity, LR 4
    "ceiling": {1: (0.999, 0.001), 0: (0.001, 0.999)},         # bound: a cue that all but states the truth
}


def signal_dist(P: Problem, lik: dict | None) -> tuple[np.ndarray, np.ndarray]:
    """Opener distribution of the claim's signal s and P(truth | s); s = j (lik None) or j * 3 + c."""
    p, TN = P.p, P.n_track
    L = lik or {1: (1.0,), 0: (1.0,)}
    m = len(L[1])
    joint = np.zeros(((TN + 1) * m, 2))
    for rho in p.rhos:
        w = 1.0 / len(p.rhos)
        for j in range(TN + 1):
            lk = w * comb(TN, j) * (1 - rho) ** j * rho ** (TN - j)
            for c in range(m):
                joint[j * m + c, 1] += lk * (1 - rho) * L[1][c]
                joint[j * m + c, 0] += lk * rho * L[0][c]
    Ps = joint.sum(axis=1)
    return Ps, joint / Ps[:, None]


def scen_cue(P: Problem, lik: dict | None) -> tuple[dict, np.ndarray]:
    """ia_rules.scen_eval with the claim's signal (j, c); rule[a, b, c, s] = P(s) x E[cost | s]."""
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
    if has_c:
        Pj, Pt = signal_dist(P, lik)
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

    res = {"oracle": 0.0, "or_noask": 0.0}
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
    return res, rule


def fit_track(probs: list[Problem], rules: list[np.ndarray]) -> dict:
    """Per (c_q, claim type): key mode, budget mode and a claim action per signal value (ia_rules.choose's track)."""
    out = {}
    for cq in sorted({P.cost["key"] for P in probs}):
        for ty in (None, "stock", "po"):
            grp = [r for P, r in zip(probs, rules) if P.cost["key"] == cq and claim_type(P) == ty]
            if not grp:
                continue
            A = sum(grp)
            S = A.shape[3]
            best = None
            for a in range(2):
                for b in range(3):
                    acts = A[a, b].argmin(axis=0)
                    tot = A[a, b][acts, np.arange(S)].sum()
                    if best is None or tot < best[0]:
                        best = (tot, a, b, acts)
            out[(cq, ty)] = (best[1], best[2], [int(x) for x in best[3]])
    return out


def track_cost(P: Problem, rule: np.ndarray, fit: dict) -> float:
    a, b, acts = fit[(P.cost["key"], claim_type(P))]
    r = rule[a, b]
    return float(sum(r[acts[s] if P.has_claim else 0, s] for s in range(r.shape[1])))


def evaluate(probs: list[Problem], liks: dict, check: bool) -> tuple[dict, dict]:
    """Per scenario: v2 rows and, per likelihood setting, the cue rows. Returns (rows, rule arrays)."""
    rows = {"cq": [], "type": [], "oracle": [], "or_noask": []}
    arrs = {"v2": []}
    for name in liks:
        rows[f"oracle_cue_{name}"] = []
        rows[f"or_noask_cue_{name}"] = []
        arrs[name] = []
    for i, P in enumerate(probs):
        r0, a0 = scen_cue(P, None)
        if check and i < 200:                       # scen_cue(lik None) is scen_eval
            rr, ar = scen_eval(P)
            assert abs(rr["oracle"] - r0["oracle"]) < 1e-12 and abs(rr["or_noask"] - r0["or_noask"]) < 1e-12
            assert np.allclose(ar, a0, atol=1e-13, rtol=0)
        rows["cq"].append(P.cost["key"])
        rows["type"].append(claim_type(P) or "none")
        rows["oracle"].append(r0["oracle"])
        rows["or_noask"].append(r0["or_noask"])
        arrs["v2"].append(a0)
        for name, lik in liks.items():
            r1, a1 = scen_cue(P, lik)
            if check and i < 200:
                # a rule that ignores the cue costs the same as in v2 (no claim: no cue, same arrays)
                m = len(lik[1]) if P.has_claim else 1
                assert np.allclose(a1.reshape(*a1.shape[:3], -1, m).sum(axis=-1), a0, atol=1e-12, rtol=0)
                assert r1["oracle"] <= r0["oracle"] + 1e-12
            rows[f"oracle_cue_{name}"].append(r1["oracle"])
            rows[f"or_noask_cue_{name}"].append(r1["or_noask"])
            arrs[name].append(a1)
    return rows, arrs


def summarize(rows: dict, liks: dict) -> dict:
    cq = np.array(rows["cq"])
    ty = np.array(rows["type"])
    groups = {"all": np.ones(len(cq), bool)}
    for v in sorted(set(cq)):
        groups[f"c_q={v}"] = cq == v
    for v in ("stock", "po", "none"):
        groups[f"claim={v}"] = ty == v
    out = {}
    for g, m in groups.items():
        if not m.any():
            continue
        d = {"n": int(m.sum())}
        for k in rows:
            if k not in ("cq", "type"):
                d[k] = float(np.mean(np.array(rows[k])[m]))
        for name in liks:
            for base, cue, lab in (("oracle", f"oracle_cue_{name}", "V_cue"),
                                   ("or_noask", f"or_noask_cue_{name}", "V_cue_noask"),
                                   ("track", f"track_cue_{name}", "V_cue_track")):
                if base not in rows:
                    continue
                x = np.array(rows[base])[m] - np.array(rows[cue])[m]
                d[f"{lab}_{name}"] = float(x.mean())
                d[f"{lab}_{name}_se"] = float(x.std(ddof=1) / np.sqrt(len(x))) if len(x) > 1 else 0.0
        out[g] = d
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--train-count", type=int, default=4000)
    ap.add_argument("--val-first", type=int, default=0)
    ap.add_argument("--val-count", type=int, default=500)
    ap.add_argument("--no-check", action="store_true")
    ap.add_argument("--liks", default="spec,strong", help="comma list of LIKS names")
    a = ap.parse_args()
    liks = {k: LIKS[k] for k in a.liks.split(",")}
    t0 = time.time()
    tr = load("train", 0, a.train_count)
    va = load("val", a.val_first, a.val_count)
    print(f"loaded train {len(tr)} val {len(va)} in {time.time() - t0:.0f}s", flush=True)
    rows_tr, arr_tr = evaluate(tr, liks, not a.no_check)
    print(f"train done {time.time() - t0:.0f}s", flush=True)
    rows_va, arr_va = evaluate(va, liks, not a.no_check)
    print(f"val done {time.time() - t0:.0f}s", flush=True)
    fits = {"v2": fit_track(tr, arr_tr["v2"])}
    for name in liks:
        fits[name] = fit_track(tr, arr_tr[name])
    for rows, arrs, probs in ((rows_tr, arr_tr, tr), (rows_va, arr_va, va)):
        rows["track"] = [track_cost(P, r, fits["v2"]) for P, r in zip(probs, arrs["v2"])]
        for name in liks:
            rows[f"track_cue_{name}"] = [track_cost(P, r, fits[name]) for P, r in zip(probs, arrs[name])]
    summ = {"version": VERSION, "liks": {k: {str(t): v for t, v in L.items()} for k, L in liks.items()},
            "cue_classes": CUES, "train_n": len(tr), "val_first": a.val_first, "val_n": len(va),
            "train": summarize(rows_tr, liks), "val": summarize(rows_va, liks),
            "track_fits": {name: {f"{cq}|{ty}": [KM[f[0]], BM[f[1]], [CA[x] for x in f[2]]] for (cq, ty), f in fit.items()}
                           for name, fit in fits.items()},
            "per_scenario_val": rows_va, "seconds": time.time() - t0}
    for split in ("train", "val"):
        print(f"== {split} (exact expectations; dev evidence)")
        for g, d in summ[split].items():
            line = f"{g:14s} n={d['n']:4d} oracle {d['oracle']:.4f} or_noask {d['or_noask']:.4f} track {d['track']:.4f}"
            for name in liks:
                line += (f" | {name}: oracle_cue {d[f'oracle_cue_{name}']:.4f} V_cue {d[f'V_cue_{name}']:.4f}"
                         f"±{d[f'V_cue_{name}_se']:.4f} noask {d[f'V_cue_noask_{name}']:.4f}"
                         f" track {d[f'V_cue_track_{name}']:.4f}±{d[f'V_cue_track_{name}_se']:.4f}")
            print(line)
    stamp = time.strftime("%Y%m%d-%H%M%S")
    out = Path(OUT / f"cue-step0-{VERSION}-{stamp}.json")
    out.write_text(json.dumps(summ, indent=1), encoding="utf-8")
    print("->", out)


if __name__ == "__main__":
    main()
