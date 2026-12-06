"""SAA quality check (panel P6; Mak, Morton & Wood 1999). CPU only; validation scenarios = development evidence.

The block bootstrap of a scenario's history is the demand law (the table's 20,000 held-out samples are drawn from it).
For each true type v = (k, beta, u), the table's own order q_v minimizes the 200-sample SAA cost (ia_exact, saa.py's
model, unchanged). Per (scenario, type):
  upper  U = cost of q_v on the table's 20,000 held-out samples (unbiased for its true cost; equals C[v, v]);
  lower  L = mean of M independent 200-sample SAA optimal values (fresh bootstrap seeds); E[L] <= the true optimum;
  gap    G = U - L, with the one-sided 95% bound G + 1.645 sqrt(se_U^2 + se_L^2), reported relative to U.
Re-solve check: every basis is re-solved on an independent 200-sample draw and scored on independent held-out samples
(C'), as the table does (cut to the true budget, true position and shortage costs). Reports, per type, whether the
best basis on held-out samples is still the type's own basis, the Spearman correlation of C[:, v] and C'[:, v], and
the change in regret r[b, v] = (C[b, v] - C[v, v]) / C[v, v] off the diagonal.

    IA_VERSION=v2 python ia_saa_check.py --split val --count 40 --batches 10
"""
from __future__ import annotations

import os

os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")

import argparse
import json
import time
import zlib

import numpy as np

import ia_exact
from ia_common import N_HELDOUT, N_SAMPLES, OUT, SCEN, TABLES, VERSION, saa
from ia_table import Arrays, bases_of, cut


def _per_sample(A: Arrays, I, pi, q, D) -> np.ndarray:
    pos = (I + q)[:, None]
    return A.h @ np.maximum(pos - D, 0) + pi @ np.maximum(D - pos, 0)


def _spearman(x, y) -> float:
    rx, ry = np.argsort(np.argsort(x)), np.argsort(np.argsort(y))
    if rx.std() == 0 or ry.std() == 0:
        return float("nan")
    return float(np.corrcoef(rx, ry)[0, 1])


def check_scenario(scn: dict, tab: dict, M: int) -> dict:
    A = Arrays(scn)
    bases = bases_of(scn)
    nb = len(bases)
    q = np.array(tab["q"], dtype=float)
    C = np.array(tab["C"], dtype=float)
    hist = np.array(scn["model"]["history"], dtype=float)
    hz = np.full(A.n, A.H)
    rng = np.random.default_rng([20261204, zlib.crc32(scn["scenario_id"].encode())])
    seeds = [int(s) for s in rng.integers(0, 2**31, size=M + 2)]
    Ds = [saa.bootstrap(hist, hz, N_SAMPLES, s) for s in seeds[:M]]
    types = []
    for vi, (k, b, u) in enumerate(bases):
        I, pi, B = A.I[u], A.pi(k), A.B[b]
        per = _per_sample(A, I, pi, q[vi], A.D_out)
        U, seU = float(per.mean()), float(per.std(ddof=1) / np.sqrt(per.size))
        if abs(U - C[vi, vi]) > 1e-7 * max(1.0, U):
            raise RuntimeError(f"{scn['scenario_id']} {bases[vi]}: held-out cost {U} vs table {C[vi, vi]}")
        lows = np.array([ia_exact.solve(A.c, A.h, pi, I, A.qmin, D, B)["Z"] for D in Ds])
        L, seL = float(lows.mean()), float(lows.std(ddof=1) / np.sqrt(M))
        G = U - L
        types.append({"type": list(bases[vi]), "U": U, "se_U": seU, "L": L, "se_L": seL, "gap": G,
                      "gap_rel": G / U if U > 0 else 0.0,
                      "gap_rel_ub95": (G + 1.645 * np.hypot(seU, seL)) / U if U > 0 else 0.0,
                      "own_basis_best_heldout": bool(C[vi, vi] <= C[:, vi].min() + 1e-12)})
    # independent re-solve and re-score
    D2 = saa.bootstrap(hist, hz, N_SAMPLES, seeds[M])
    D2_out = saa.bootstrap(hist, hz, N_HELDOUT, seeds[M + 1])
    q2 = np.array([ia_exact.solve(A.c, A.h, A.pi(k), A.I[u], A.qmin, D2, A.B[b])["q"] for (k, b, u) in bases])
    C2 = np.zeros((nb, nb))
    for vi, (kv, bv, uv) in enumerate(bases):
        piv = A.pi(kv)
        for bi in range(nb):
            qc, _ = cut(q2[bi], A.c, A.qmin, A.B[bv])
            C2[bi, vi] = float(_per_sample(A, A.I[uv], piv, qc, D2_out).mean())
    R = (C - np.diag(C)[None, :]) / np.diag(C)[None, :]
    R2 = (C2 - np.diag(C2)[None, :]) / np.diag(C2)[None, :]
    off = ~np.eye(nb, dtype=bool)
    for vi, t in enumerate(types):
        t["spearman_C_resolve"] = _spearman(C[:, vi], C2[:, vi])
        t["own_basis_best_resolve"] = bool(C2[vi, vi] <= C2[:, vi].min() + 1e-12)
        t["best_basis_same"] = bool(int(np.argmin(C[:, vi])) == int(np.argmin(C2[:, vi])))
    return {"scenario_id": scn["scenario_id"], "n": A.n, "bases": nb, "types": types,
            "regret_offdiag_mean": float(R[off].mean()), "regret_offdiag_mean_resolve": float(R2[off].mean()),
            "regret_abs_change_mean": float(np.abs(R - R2)[off].mean()),
            "regret_abs_change_max": float(np.abs(R - R2)[off].max()),
            "regret_rel_change": [float(x) for x in (np.abs(R - R2) / R)[off & (R > 0.01)]]}


def summarize(rows: list[dict]) -> dict:
    T = [t for r in rows for t in r["types"]]
    g = np.array([t["gap_rel"] for t in T])
    gu = np.array([t["gap_rel_ub95"] for t in T])
    sp = np.array([t["spearman_C_resolve"] for t in T])
    rel = [x for r in rows for x in r["regret_rel_change"]]
    return {"scenarios": len(rows), "types": len(T),
            "gap_rel_mean": float(g.mean()), "gap_rel_median": float(np.median(g)), "gap_rel_p90": float(np.quantile(g, 0.9)),
            "gap_rel_max": float(g.max()), "gap_rel_ub95_mean": float(gu.mean()), "gap_rel_ub95_max": float(gu.max()),
            "share_types_ub95_below_1pct": float(np.mean(gu < 0.01)),
            "own_basis_best_heldout": float(np.mean([t["own_basis_best_heldout"] for t in T])),
            "own_basis_best_resolve": float(np.mean([t["own_basis_best_resolve"] for t in T])),
            "best_basis_same_after_resolve": float(np.mean([t["best_basis_same"] for t in T])),
            "spearman_C_resolve_mean": float(np.nanmean(sp)), "spearman_C_resolve_p10": float(np.nanquantile(sp, 0.1)),
            "regret_offdiag_mean": float(np.mean([r["regret_offdiag_mean"] for r in rows])),
            "regret_abs_change_mean": float(np.mean([r["regret_abs_change_mean"] for r in rows])),
            "regret_abs_change_max": float(max(r["regret_abs_change_max"] for r in rows)),
            "regret_rel_change_median_if_regret_over_1pct": float(np.median(rel)) if rel else None,
            "regret_rel_change_p90_if_regret_over_1pct": float(np.quantile(rel, 0.9)) if rel else None}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--split", default="val")
    ap.add_argument("--first", type=int, default=0)
    ap.add_argument("--count", type=int, default=40)
    ap.add_argument("--batches", type=int, default=10)
    a = ap.parse_args()
    t0 = time.time()
    paths = sorted((TABLES / a.split).glob("*.json"))[a.first:a.first + a.count]
    rows = []
    for tp in paths:
        scn = json.loads((SCEN / a.split / tp.name).read_text(encoding="utf-8"))
        tab = json.loads(tp.read_text(encoding="utf-8"))
        rows.append(check_scenario(scn, tab, a.batches))
        print(f"{scn['scenario_id']}: max gap_rel {max(t['gap_rel'] for t in rows[-1]['types']):.5f}  "
              f"regret change mean {rows[-1]['regret_abs_change_mean']:.4f}", flush=True)
    s = summarize(rows)
    s.update({"split": a.split, "batches": a.batches, "n_samples": N_SAMPLES, "n_heldout": N_HELDOUT,
              "seconds": round(time.time() - t0, 1), "note": "development evidence (validation split)"})
    print(json.dumps(s, indent=1))
    vtag = "" if VERSION == "v1" else f"-{VERSION}"
    p = OUT / f"saa-check{vtag}-{a.split}-{time.strftime('%Y%m%d-%H%M%S')}.json"
    p.write_text(json.dumps({"summary": s, "rows": rows}, indent=1), encoding="utf-8")
    print("wrote", p)


if __name__ == "__main__":
    main()
