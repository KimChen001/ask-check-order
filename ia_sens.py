"""How the v2 reference rows move with the overspend charge psi and with the ask / check prices (panel item 2, 12/04).
Validation numbers are development evidence.

    IA_VERSION=v2 python ia_sens.py --split val

Settings: psi in {0, 0.25 (as built), 0.5} at the built prices, and the price scale s in {0.5, 2} at psi = 0.25 (c_q,
c_c, c_c_stock and c_c_po all times s). The solve tables (orders, C, cut flags) do not depend on psi or the prices, so
only each scenario's costs block changes. The rows are ia_eval.baseline_rows unchanged: B5, B4 and OracleNoAsk read the
new costs; B3's tau and the Fixed / Track rules stay as chosen on train at the built settings (not re-tuned). Reported
per setting: mean total cost by method, the B2rule - B5 gap and each method's share of it, asks and checks per
episode, and the cut rate.
"""
from __future__ import annotations

import os

os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")

import argparse
import copy
import json
import time

import ia_eval
from ia_common import OUT, VERSION
from ia_eval import baseline_rows, load_pairs, summarize
from ia_rules import rule_for as _rule_for

SCALE = {"s": 1.0}


def _built_price_rule_for(P, choice, kind):
    """The Fixed / Track rules are keyed by the built c_q: look them up at the unscaled price (not re-tuned)."""
    saved = P.cost
    P.cost = {k: round(v / SCALE["s"], 9) for k, v in saved.items()}
    try:
        return _rule_for(P, choice, kind)
    finally:
        P.cost = saved


ia_eval.rule_for = _built_price_rule_for

SETTINGS = [("psi=0", 0.0, 1.0), ("psi=0.25 (built)", 0.25, 1.0), ("psi=0.5", 0.5, 1.0),
            ("prices x0.5", 0.25, 0.5), ("prices x2", 0.25, 2.0)]
PRICE_KEYS = ("c_q", "c_c", "c_c_stock", "c_c_po")


def variant(pairs, taus: dict, psi: float, scale: float):
    out, t2 = [], {}
    for scn, tab in pairs:
        s2 = copy.deepcopy(scn)
        old_cq = scn["costs"]["c_q"]
        for k in PRICE_KEYS:
            if k in s2["costs"]:
                s2["costs"][k] = round(s2["costs"][k] * scale, 9)
        s2["costs"]["psi"] = psi
        t2[str(s2["costs"]["c_q"])] = taus.get(str(old_cq), taus.get("default", 0.1))
        out.append((s2, tab))
    return out, t2


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--split", default="val")
    ap.add_argument("--max", type=int, default=0)
    a = ap.parse_args()
    if VERSION == "v1":
        raise SystemExit("v2 only: set IA_VERSION=v2")
    pairs = load_pairs(a.split)
    if a.max:
        pairs = pairs[:a.max]
    tau_file = OUT / f"b3-tau-{VERSION}.json"
    taus = json.loads(tau_file.read_text()) if tau_file.exists() else {}
    res = {"split": a.split, "scenarios": len(pairs), "taus": taus,
           "note": "development evidence (validation split); B3 tau and Fixed/Track rules not re-tuned", "settings": {}}
    for name, psi, scale in SETTINGS:
        t0 = time.time()
        SCALE["s"] = scale
        vp, t2 = variant(pairs, taus, psi, scale)
        summ = summarize(baseline_rows(vp, t2))
        b2, b5 = summ["B2rule"]["total_cost_mean"], summ["B5"]["total_cost_mean"]
        res["settings"][name] = {
            "psi": psi, "price_scale": scale, "gap_B2rule_B5": b2 - b5,
            "methods": {m: {"total_cost_mean": s["total_cost_mean"], "total_cost_se": s["total_cost_se"],
                            "share_of_gap_closed": (b2 - s["total_cost_mean"]) / (b2 - b5) if b2 != b5 else None,
                            "asks_per_ep": s["asks_per_ep"], "checks_per_ep": s["checks_per_ep"],
                            "cut_rate": s["cut_rate"]} for m, s in summ.items()}}
        print(f"{name:18s} gap B2rule-B5 {b2 - b5:.4f}  ({time.time() - t0:.0f}s)")
        for m, s in sorted(res["settings"][name]["methods"].items(), key=lambda kv: kv[1]["total_cost_mean"]):
            g = s["share_of_gap_closed"]
            print(f"   {m:12s} cost {s['total_cost_mean']:.4f} +- {s['total_cost_se']:.4f}  gap closed "
                  f"{'' if g is None else f'{g:6.2f}'}  asks {s['asks_per_ep']:.2f} checks {s['checks_per_ep']:.2f} "
                  f"cut {s['cut_rate'] if s['cut_rate'] is None else round(s['cut_rate'], 3)}")
    p = OUT / f"sens-{VERSION}-{a.split}-{time.strftime('%Y%m%d-%H%M%S')}.json"
    p.write_text(json.dumps(res, indent=1), encoding="utf-8")
    print("wrote", p)


if __name__ == "__main__":
    main()
