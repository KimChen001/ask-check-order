"""Pair the prompted-model runs scored on ORCD with the local runs and baselines on the same validation scenarios.

Input: a compact per-scenario file copied from ORCD (outputs/orcd-totals-val-*.json: for each method, total cost for
val-00000..00099 in order and the indices of format failures) and a local eval file (ia_eval.py runs ...). Both
machines score on byte-identical tables (val 0..99 q + C fingerprint 5e4bd37c312b0ba8). Development evidence only.

usage: python ia_import_rows.py --orcd outputs/orcd-totals-val-20261203.json --local outputs/eval-runs-val-XXXX.json
"""
from __future__ import annotations

import argparse
import json
import time
from pathlib import Path

import numpy as np

from ia_eval import OUT


def boot_ci(d: np.ndarray, seed: int = 0, n: int = 4000) -> list[float]:
    rng = np.random.default_rng(seed)
    bs = [rng.choice(d, len(d)).mean() for _ in range(n)]
    return [float(np.percentile(bs, 2.5)), float(np.percentile(bs, 97.5))]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--orcd", required=True)
    ap.add_argument("--local", required=True)
    a = ap.parse_args()
    ext = json.loads(Path(a.orcd).read_text(encoding="utf-8"))
    loc = json.loads(Path(a.local).read_text(encoding="utf-8"))
    ids = [f"val-{i:05d}" for i in range(100)]
    cost: dict[str, np.ndarray] = {}
    failed: dict[str, set] = {}
    for m in sorted({r["method"] for r in loc["rows"]}):
        by = {r["scenario_id"]: r for r in loc["rows"] if r["method"] == m}
        if all(i in by for i in ids):
            cost[m] = np.array([by[i]["total_cost"] for i in ids])
            failed[m] = {k for k, i in enumerate(ids) if by[i]["failure"] is not None}
    for m, v in ext["methods"].items():
        assert len(v["total_cost"]) == 100, m
        cost[m] = np.array(v["total_cost"], dtype=float)
        failed[m] = set(v["failed"])
    b2, b5 = cost["B2rule"].mean(), cost["B5"].mean()
    order = ["B2rule", "B3", "B4", "B5", "b2-4b", "pre4b", "warm4b", "b2-27b", "pre27b", "dsflash-agent", "dsflash-agent-32k",
             "gpt6-agent", "opus-b2", "opus-agent"]
    out = {"note": "development evidence (validation val-00000..00099); paired by scenario", "methods": {}, "paired": []}
    for m in [x for x in order if x in cost]:
        c = cost[m]
        ok = np.array([k not in failed[m] for k in range(100)])
        out["methods"][m] = {
            "mean": float(c.mean()), "se": float(c.std(ddof=1) / 10), "median": float(np.median(c)),
            "gap_closed": float((b2 - c.mean()) / (b2 - b5)), "failures": int((~ok).sum()),
            "completed_mean": float(c[ok].mean()), "B5_on_completed": float(cost["B5"][ok].mean()),
            "share_of_cost_from_failures": float(c[~ok].sum() / c.sum()) if c.sum() > 0 else 0.0,
            "worst": [[ids[k], float(c[k])] for k in np.argsort(-c)[:3]]}
    for m, ref in [("pre4b", "B5"), ("pre27b", "B5"), ("opus-agent", "B5"), ("pre27b", "B4"), ("pre27b", "B3"),
                   ("pre27b", "opus-agent"), ("pre4b", "pre27b"), ("pre4b", "opus-agent"),
                   ("pre27b", "b2-27b"), ("pre4b", "b2-4b"), ("opus-agent", "opus-b2"),
                   ("gpt6-agent", "B5"), ("dsflash-agent", "B5"), ("gpt6-agent", "opus-agent"),
                   ("dsflash-agent", "opus-agent"), ("pre27b", "gpt6-agent"), ("pre27b", "dsflash-agent"),
                   ("dsflash-agent", "gpt6-agent"), ("dsflash-agent-32k", "B5"), ("dsflash-agent-32k", "opus-agent"),
                   ("dsflash-agent-32k", "gpt6-agent"), ("pre27b", "dsflash-agent-32k"),
                   ("warm4b", "pre4b"), ("warm4b", "B2rule"), ("warm4b", "B5"), ("warm4b", "pre27b")]:
        if m in cost and ref in cost:
            d = cost[m] - cost[ref]
            out["paired"].append({"a": m, "b": ref, "mean_diff": float(d.mean()), "ci95": boot_ci(d),
                                  "a_better": int((d < -1e-9).sum()), "b_better": int((d > 1e-9).sum())})
    stamp = time.strftime("%Y%m%d-%H%M%S")
    fp = OUT / f"eval-combined-val-{stamp}.json"
    fp.write_text(json.dumps(out, indent=1), encoding="utf-8")
    for m, s in out["methods"].items():
        print(f"{m:11s} mean {s['mean']:.3f} ±{s['se']:.3f}  median {s['median']:.3f}  gap closed {s['gap_closed']:+.2f}  "
              f"fail {s['failures']:2d}  completed {s['completed_mean']:.3f} (B5 same {s['B5_on_completed']:.3f})  "
              f"from failures {s['share_of_cost_from_failures']:.2f}  worst {s['worst'][0]}")
    for p in out["paired"]:
        print(f"  {p['a']:10s} - {p['b']:10s} {p['mean_diff']:+.3f} [{p['ci95'][0]:+.3f}, {p['ci95'][1]:+.3f}]  "
              f"a better {p['a_better']}, b better {p['b_better']}")
    print("wrote", fp)


if __name__ == "__main__":
    main()
