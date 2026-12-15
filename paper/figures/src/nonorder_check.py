"""Write nonorder-check.json: does restricting the oracle's terminal actions to orders on a basis cost anything?
(Appendix app:proofs: "it attains V* on every state where ending without an order is not better than the best basis,
which we check on every test scenario".)

    python nonorder_check.py

Three steps per test scenario, all on frozen inputs:
1. Dominance (no states needed): if one basis b has r(b, v) <= r_none(v) in every true situation v, then for every
   posterior E[r(b)] <= E[r_none], so ending without an order never beats the best basis in any state.
2. Where no basis dominates, every knowledge state is enumerated (each of key item, budget, claim unknown or known at
   each of its values; states of positive probability under the oracle's posterior) and the states in which ending
   without an order beats the best basis are counted.
3. For those scenarios, the oracle's value at the opening state is compared with V*(K_0), the value of the same
   backward induction with ending without an order added as a terminal action.

r_none(v) = (Z0[v] - opt[v]) / opt[v], exactly as the frozen ia_eval.rb_cost and ia_decomp score a no-order end; r is
ia_policies.Problem.r. The frozen ia_eval.load_pairs and ia_policies (Problem, Oracle, ITEMS) are imported unchanged.
Run on 2026-12-14 by the writing session. Writes only the JSON next to this script.
"""

from __future__ import annotations

import hashlib
import itertools
import json
import os
import sys
from pathlib import Path

import numpy as np

SRC = Path(__file__).resolve().parent
IA = SRC.parents[2]
OUT = SRC / "nonorder-check.json"
SPLITS = ["test-main", "test-phrase", "test-shift", "uci-test", "test-price"]


def main() -> None:
    os.environ["IA_VERSION"] = "v2"
    sys.path.insert(0, str(IA))
    os.chdir(IA)
    from ia_eval import load_pairs
    from ia_policies import ITEMS, Oracle, Problem

    class OracleWithNone(Oracle):
        """The same backward induction with ending without an order added as a terminal action."""
        r0 = None

        def stop(self, K):
            v, b = super().stop(K)
            pv = self.P.type_probs(K, self.post)
            vn = -float(self.r0 @ (pv / pv.sum()))
            return (vn, b) if vn > v + 1e-12 else (v, b)

    out = {"note": __doc__.split("\n\n")[0], "splits": {}}
    for split in SPLITS:
        pairs = load_pairs(split)
        h = hashlib.sha256()
        rec = {"scenarios": len(pairs), "dominated": 0, "not_dominated": []}
        for scn, tab in pairs:
            h.update(json.dumps(tab, sort_keys=True).encode())
            P = Problem(scn, tab)
            r = np.asarray(P.r, dtype=float)
            r0 = (np.array(tab["Z0"], dtype=float) - P.opt) / P.opt
            if (r0[None, :] >= r - 1e-12).all(axis=1).any():
                rec["dominated"] += 1
                continue
            orc = Oracle(P)
            vals = [sorted({b[j] for b in P.bases}, key=str) for j in range(len(ITEMS))]
            states = wins = 0
            for combo in itertools.product(*[[None] + v for v in vals]):
                K = dict(zip(ITEMS, combo))
                pv = P.type_probs(K, orc.post)
                if pv.sum() <= 0:
                    continue
                pv = pv / pv.sum()
                states += 1
                wins += int(float(r0 @ pv) < float((r @ pv).min()) - 1e-12)
            o2 = OracleWithNone(P)
            o2.r0 = r0
            v_or, v_star = orc.value(P.K0)[0], o2.value(P.K0)[0]
            rec["not_dominated"].append({"scenario_id": scn["scenario_id"], "c_q": scn["costs"]["c_q"],
                                         "states": states, "states_where_no_order_beats_best_basis": wins,
                                         "oracle_value_K0": v_or, "V_star_K0": v_star, "V_star_minus_oracle": v_star - v_or})
        rec["tables_sha256"] = h.hexdigest()
        rec["max_V_star_minus_oracle"] = max([d["V_star_minus_oracle"] for d in rec["not_dominated"]], default=0.0)
        out["splits"][split] = rec
        print(split, rec["scenarios"], "dominated", rec["dominated"], "not dominated", len(rec["not_dominated"]),
              "max V*-oracle %.2e" % rec["max_V_star_minus_oracle"])
    OUT.write_text(json.dumps(out, indent=1, sort_keys=True), encoding="utf-8")
    print("wrote", OUT)


if __name__ == "__main__":
    main()
