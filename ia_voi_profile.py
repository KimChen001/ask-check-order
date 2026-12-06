"""Which unknowns matter? One-step VOI (oracle) of each unknown at the start of the episode, on scenarios with tables.

    python ia_voi_profile.py --split val

Development evidence. Used to judge whether a part of the setting can be cut (abstract draft, progress report).
"""

from __future__ import annotations

import os

os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")

import argparse
import json
from collections import defaultdict

import numpy as np

from ia_common import OUT
from ia_eval import load_pairs, stakes, stakes_group
from ia_policies import B2Rule, Oracle, Problem


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--split", default="val")
    a = ap.parse_args()
    pairs = load_pairs(a.split)
    rows = []
    for scn, tab in pairs:
        P = Problem(scn, tab)
        orc = Oracle(P)
        K = dict(P.K0)
        r = {"sid": scn["scenario_id"], "c_q": P.cost["key"], "has_claim": P.has_claim,
             "stakes": stakes(P, orc), "oracle_value": orc.value(K)[0],
             "b2_expected": -stakes(P, orc), "unknown": P.unknown(K)}
        for u in ("key", "budget", "claim"):
            if K[u] is None:
                v = orc.voi1(K, u)
                r[f"voi_{u}"] = v
                r[f"worth_{u}"] = v > P.cost[u]
        # the oracle's first action
        r["oracle_first"] = orc.act(K)[0] if orc.act(K)[0] == "place" else orc.act(K)[1]
        rows.append(r)
    out = {"scenarios": len(rows)}
    for u in ("key", "budget", "claim"):
        have = [r for r in rows if f"voi_{u}" in r]
        v = np.array([r[f"voi_{u}"] for r in have])
        out[u] = {"unknown_in": len(have), "voi_mean": float(v.mean()) if len(v) else None,
                  "voi_zero_share": float((v <= 1e-9).mean()) if len(v) else None,
                  "worth_asking_share": float(np.mean([r[f"worth_{u}"] for r in have])) if have else None,
                  "voi_p50_p90": [float(np.percentile(v, 50)), float(np.percentile(v, 90))] if len(v) else None}
    g = defaultdict(int)
    for r in rows:
        g[stakes_group(r["stakes"])] += 1
    out["stakes_groups"] = dict(g)
    f = defaultdict(int)
    for r in rows:
        f[r["oracle_first"]] += 1
    out["oracle_first_action"] = dict(f)
    out["expected_cost_B2rule_mean"] = float(np.mean([r["stakes"] for r in rows]))
    out["expected_cost_oracle_mean"] = float(np.mean([-r["oracle_value"] for r in rows]))
    print(json.dumps(out, indent=1))
    (OUT / f"voi-profile-{a.split}.json").write_text(json.dumps({"summary": out, "rows": rows}, indent=1), encoding="utf-8")


if __name__ == "__main__":
    main()
