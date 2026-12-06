"""Precomputed solve table (design-zh.md section 4.7).

    python ia_table.py --split val --first 0 --count 50 --workers 6     # scenarios + tables, prints solve times

A basis b = (k_hat, beta_hat, u): k_hat in 0..n (0 = no key item, i = item i), beta_hat in {0 fixed, 1 flexible},
u in {0 snapshot, 1 the buyer's number} (only u = 0 when there is no claim). The true types v = (k, beta, t) range
over the same tuples, with t = 1 when the claim is true. For every basis the order q_b = q*(x_hat, theta_hat) is
the exact optimum of saa.py's model (gap 0), found by ia_exact.py and checked here with saa.feasible and saa.Z.
C[b, v] = held-out expected cost (20,000 samples) of cut_v(q_b) under the true position, shortage costs and budget of
type v. When b = v the order is q*(x, theta), so the diagonal is the optimal expected cost. Z0[v] is the cost of
ordering nothing (the score of an episode that ends without a valid order).

Solver (2026-12-02; progress report section 2). Budget-binding instances are tie-heavy integer knapsacks on which
HiGHS (saa.solve) finds a near-optimal order fast but can take minutes to prove optimality: on the first 50 val
scenarios, 61 CPU-s per scenario on average, p90 116 s, max 833 s, and 69 of 890 solves still unproven at the gap
HiGHS could reach (up to 0.2%). ia_exact.py solves the same model exactly in 0.12 s on average (max 4 s). On those
890 solves it matched HiGHS to 2e-16 wherever HiGHS proved optimality and beat HiGHS's incumbent (by up to 0.15%)
elsewhere; never worse, every order feasible. --highs-check re-solves a share of bases with saa.solve as a spot check.
solve_bounded (HiGHS with short limits) is kept for that check.

cut_v (design 3.4) is the harness's A1 repair (../misread-or-miscalc/arms.py run_a1), applied only when the spend
exceeds the true budget: scale down proportionally (floored), drop items pushed below their minimum, then restore
dropped items at their minimum, largest wanted quantity per dollar first, while the budget lasts. A1 ranks by the
base-stock shortfall (S - I) / c; for a solver order the shortfall it wanted is q_b itself, so the rank is q_b / c.
"""

from __future__ import annotations

import os

os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")

import argparse
import json
import time
from pathlib import Path

import numpy as np

from ia_common import N_HELDOUT, N_SAMPLES, TABLES, code_version, saa

TARGET_GAP = 1e-6
ACCEPT_GAP = 2e-3
LIMITS = (5, 30, 300)


def solve_bounded(inst, B) -> dict:
    """saa.solve (unchanged model) with short limits; see the module note for the acceptance rule."""
    attempts = []
    for lim in LIMITS:
        t0 = time.perf_counter()
        sol = saa.solve(inst, B, gap=TARGET_GAP, time_limit=lim)
        dt = time.perf_counter() - t0
        gap = sol.get("mip_gap")
        attempts.append({"limit": lim, "seconds": round(dt, 4), "status": sol["status"], "mip_gap": gap})
        ok = sol.get("q") is not None and (
            (sol["status"] == "optimal" and gap is not None and gap <= TARGET_GAP + 1e-12)
            or (gap is not None and gap <= ACCEPT_GAP))
        if ok:
            sol["attempts"] = attempts
            sol["proven_optimal"] = bool(sol["status"] == "optimal" and gap <= TARGET_GAP + 1e-12)
            sol["seconds"] = round(sum(a["seconds"] for a in attempts), 4)
            return sol
    raise RuntimeError(f"no acceptable solution after {LIMITS}: {attempts}")


def bases_of(scn: dict) -> list[tuple[int, int, int]]:
    n = len(scn["items"])
    uses = (0, 1) if scn["claim"] is not None else (0,)
    return [(k, b, u) for k in range(n + 1) for b in (0, 1) for u in uses]


class Arrays:
    """Solver inputs of one scenario, rebuilt from its seeds (same samples every time)."""

    def __init__(self, scn: dict):
        m = scn["model"]
        self.skus = m["skus"]
        self.n = len(self.skus)
        self.c = np.array(m["c"], dtype=float)
        self.h = np.array(m["h"], dtype=float)
        self.pi0 = np.array(m["pi0"], dtype=float)
        self.qmin = np.array(m["moq"], dtype=float)
        self.H = int(scn["H"])
        self.lead = int(scn["lead"])
        self.kappa = float(scn["kappa"])
        self.B = (float(scn["B0"]), float(scn["B0"]) * (1 + float(scn["phi"])))
        hist = np.array(m["history"], dtype=float)
        hz = np.full(self.n, self.H)
        self.D = saa.bootstrap(hist, hz, N_SAMPLES, m["seed_D"])
        self.D_out = saa.bootstrap(hist, hz, N_HELDOUT, m["seed_out"])
        self.I = (np.array(m["I_snapshot"], dtype=float),
                  None if m["I_claim"] is None else np.array(m["I_claim"], dtype=float))

    def pi(self, k: int) -> np.ndarray:
        p = self.pi0.copy()
        if k:
            p[k - 1] *= self.kappa
        return p

    def instance(self, k: int, u: int) -> saa.Instance:
        return saa.Instance(self.skus, [""] * self.n, self.c, self.I[u], self.qmin, np.full(self.n, self.lead),
                            self.h, self.pi(k), self.D, self.D_out)

    def parts(self, I: np.ndarray, q: np.ndarray, D: np.ndarray | None = None) -> tuple[np.ndarray, np.ndarray]:
        """Per item: E[(I + q - D)^+] and E[(D - I - q)^+] on the held-out samples (or D)."""
        D = self.D_out if D is None else D
        pos = (I + q)[:, None]
        return np.maximum(pos - D, 0).mean(axis=1), np.maximum(D - pos, 0).mean(axis=1)


def cut(q: np.ndarray, c: np.ndarray, qmin: np.ndarray, B: float) -> tuple[np.ndarray, bool]:
    q = np.asarray(q, dtype=float)
    spend = float(c @ q)
    if spend <= B + 1e-6:
        return q.copy(), False
    want = q.copy()
    q = np.floor(q * B / spend + 1e-9)
    below = ((q > 0) & (q < qmin)) | ((q == 0) & (want > 0))
    q = np.where(below, 0.0, q)
    left = B - float(c @ q)
    for k in sorted(np.flatnonzero(below), key=lambda k: -want[k] / c[k]):
        if c[k] * qmin[k] <= left + 1e-9:
            q[k] = qmin[k]
            left -= c[k] * qmin[k]
    return q, True


def build_table(scn: dict, highs_check: float = 0.0) -> dict:
    import ia_exact
    A = Arrays(scn)
    bases = bases_of(scn)
    nb = len(bases)
    q, spend, solves = [], [], []
    import zlib
    rng = np.random.default_rng(zlib.crc32(scn["scenario_id"].encode()))
    for (k, b, u) in bases:
        t0 = time.perf_counter()
        ex = ia_exact.solve(A.c, A.h, A.pi(k), A.I[u], A.qmin, A.D, A.B[b])
        dt = time.perf_counter() - t0
        inst = A.instance(k, u)
        bad = saa.feasible(inst, ex["q"], A.B[b])
        z = saa.Z(inst, ex["q"])
        if bad or abs(z - ex["Z"]) > 1e-9 * max(1.0, z):
            raise RuntimeError(f"{scn['scenario_id']} {(k, b, u)}: exact order fails saa checks: {bad}, Z {z} vs {ex['Z']}")
        rec = {"seconds": round(dt, 4), "solver": "ia_exact", "proven_optimal": True, "mip_gap": 0.0, "states": ex["nodes"]}
        if highs_check and rng.random() < highs_check:
            hs = solve_bounded(inst, A.B[b])
            zh = saa.Z(inst, hs["q"])
            rec["highs"] = {"Z_rel_minus_exact": (zh - z) / z, "proven": hs["proven_optimal"], "seconds": hs["seconds"]}
            # only HiGHS beating the exact order is an error; HiGHS "proven" means within its own MIP gap
            # (ACCEPT_GAP), so a HiGHS cost slightly above the exact one is expected (train-01072: +3e-7 relative)
            if zh < z - 1e-9 * max(1.0, z):
                raise RuntimeError(f"{scn['scenario_id']} {(k, b, u)}: HiGHS {zh} vs exact {z}")
        q.append(ex["q"])
        spend.append(float(ex["spend"]))
        solves.append(rec)
    q = np.array(q)
    # expected over/under per (basis, true position u_t, true budget beta_t), then cost per true type
    C = np.zeros((nb, nb))
    cut_flag = np.zeros((nb, 2), dtype=bool)
    q_cut = {}
    for bi in range(nb):
        for bt in (0, 1):
            qc, flag = cut(q[bi], A.c, A.qmin, A.B[bt])
            cut_flag[bi, bt] = flag
            q_cut[(bi, bt)] = qc
    parts = {}
    for bi in range(nb):
        for bt in (0, 1):
            for ut in ((0, 1) if A.I[1] is not None else (0,)):
                parts[(bi, bt, ut)] = A.parts(A.I[ut], q_cut[(bi, bt)])
    for vi, (kv, bv, uv) in enumerate(bases):
        piv = A.pi(kv)
        for bi in range(nb):
            over, under = parts[(bi, bv, uv)]
            C[bi, vi] = float(A.h @ over + piv @ under)
    Z0 = np.zeros(nb)
    for vi, (kv, bv, uv) in enumerate(bases):
        over, under = A.parts(A.I[uv], np.zeros(A.n))
        Z0[vi] = float(A.h @ over + A.pi(kv) @ under)
    own = np.diag(C).copy()            # basis b judged as if b were the truth: the preview's "expected cost"
    return {"scenario_id": scn["scenario_id"], "split": scn["split"], "bases": [list(x) for x in bases],
            "q": q.tolist(), "spend": spend, "C": C.tolist(), "Z0": Z0.tolist(), "own_cost": own.tolist(),
            "cut": cut_flag.tolist(), "solves": solves,
            "solve_seconds_total": round(sum(s["seconds"] for s in solves), 3), "code_version": code_version()}


def table_path(split: str, sid: str) -> Path:
    return TABLES / split / f"{sid}.json"


def load_table(split: str, sid: str) -> dict:
    return json.loads(table_path(split, sid).read_text(encoding="utf-8"))


def write_table(tab: dict) -> None:
    p = table_path(tab["split"], tab["scenario_id"])
    p.parent.mkdir(parents=True, exist_ok=True)
    with open(p, "x", encoding="utf-8") as f:
        json.dump(tab, f)


_DATA = {}


def _job(args) -> dict:
    split, idx, highs_check = args
    from ia_gen import generate, get_data, load_scenario, scenario_path, write_scenario
    if "m5" not in _DATA:
        _DATA["m5"] = get_data("m5")
    sid = f"{split}-{idx:05d}"
    t0 = time.perf_counter()
    if scenario_path(split, sid).exists():
        scn = load_scenario(split, sid)
    else:
        scn = generate(_DATA["m5"], split, idx)
        write_scenario(scn)
    t1 = time.perf_counter()
    if table_path(split, sid).exists():
        tab = load_table(split, sid)
    else:
        tab = build_table(scn, highs_check)
        write_table(tab)
    t2 = time.perf_counter()
    return {"sid": sid, "n": len(scn["items"]), "claim": scn["claim"] is not None, "lead": scn["lead"],
            "n_solves": len(tab["solves"]), "solve_s": tab["solve_seconds_total"], "gen_s": round(t1 - t0, 3),
            "wall_s": round(t2 - t0, 3), "max_solve_s": max(s["seconds"] for s in tab["solves"]),
            "highs_checked": sum("highs" in s for s in tab["solves"]),
            "highs_max_rel_above_exact": max([s["highs"]["Z_rel_minus_exact"] for s in tab["solves"] if "highs" in s] or [0.0])}


if __name__ == "__main__":
    from concurrent.futures import ProcessPoolExecutor
    ap = argparse.ArgumentParser()
    ap.add_argument("--split", required=True, choices=["train", "val"])
    ap.add_argument("--first", type=int, default=0)
    ap.add_argument("--count", type=int, default=10)
    ap.add_argument("--workers", type=int, default=4)
    ap.add_argument("--log", default="")
    ap.add_argument("--highs-check", type=float, default=0.0, help="share of bases re-solved with saa.solve (HiGHS)")
    a = ap.parse_args()
    jobs = [(a.split, i, a.highs_check) for i in range(a.first, a.first + a.count)]
    t0 = time.perf_counter()
    rows = []
    with ProcessPoolExecutor(max_workers=a.workers) as ex:
        for r in ex.map(_job, jobs):
            rows.append(r)
            print(json.dumps(r), flush=True)
    wall = time.perf_counter() - t0
    solves = sum(r["n_solves"] for r in rows)
    ss = sum(r["solve_s"] for r in rows)
    summary = {"split": a.split, "scenarios": len(rows), "workers": a.workers, "wall_s": round(wall, 1),
               "milp_solves": solves, "milp_seconds_total": round(ss, 1), "sec_per_milp": round(ss / max(solves, 1), 3),
               "sec_per_scenario_cpu": round(ss / max(len(rows), 1), 2),
               "max_single_solve_s": max(r["max_solve_s"] for r in rows),
               "highs_checked": sum(r["highs_checked"] for r in rows),
               "highs_max_rel_above_exact": max(r["highs_max_rel_above_exact"] for r in rows),
               "scenario_cpu_s_p50_p90_max": [float(np.percentile([r["solve_s"] for r in rows], x)) for x in (50, 90, 100)]}
    print("SUMMARY", json.dumps(summary))
    if a.log:
        Path(a.log).parent.mkdir(parents=True, exist_ok=True)
        Path(a.log).write_text(json.dumps({"summary": summary, "rows": rows}, indent=1), encoding="utf-8")
