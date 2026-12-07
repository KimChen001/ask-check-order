"""Numbers for fig-episode and fig-table-heatmap, all read from one v2 validation scenario (scenarios-v2/, tables-v2/).

    python figdata.py            # prints the record and writes figdata-val-00234.json next to this file

Read only: imports the environment's own code (ia_env, ia_policies, ia_table, ia_gen) and runs the No-ask rule and the
oracle exactly as ia_eval.py does. No model, no solver call (the table is precomputed), no test split. Validation data
are development data; the figures use them only to illustrate the environment.

Why val-00234 (12/07, v2 environment). The v1 example, val-00091, no longer shows the story under v2: a stock check now
costs 1.5 c_q = 0.075, more than the check is worth there (0.034), so the oracle adopts the claim like the No-ask rule.
A scan of the 500 v2 validation scenarios found 42 where the claim is false and the oracle checks it; ten have three
items (a 16 x 16 table). val-00234 is the one among them with the most plausible claim:
  - the buyer has 10 of 10 past corrections confirmed (posterior 0.93 that the claim is true), yet the claim is false:
    PO-2484 is still due 2014-09-23, after the protection interval ends (2014-09-13), not "as soon as 9/9";
  - adopting it (the No-ask rule) counts 90 + 60 units that will not arrive in time and orders almost nothing:
    regret 5.20;
  - the oracle pays one purchase-order check (0.25 c_q = 0.0375 at the training price c_q = 0.15), learns the true
    date, and does not ask for the priority item, whose answer is worth less than the 0.15 a question costs; it
    places (none, flexible, snapshot) with regret 0.085, total cost 0.122;
  - the budget is stated in the message ("stretch the budget a little": flexible), so it is known;
  - no overspend charge applies to either order under the true state, and regrets lie in [0, 5.25].
"""

from __future__ import annotations

import json
import os
import sys
from datetime import date, timedelta
from pathlib import Path

os.environ["IA_VERSION"] = "v2"                    # the v2 scenarios-v2/ and tables-v2/, whatever the shell has set
os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
SRC = Path(__file__).resolve().parent
IA = SRC.parents[2]                                 # .local/research/interaction-agent
if str(IA) not in sys.path:
    sys.path.insert(0, str(IA))

SID = "val-00234"


def load(sid: str = SID) -> dict:
    cwd = os.getcwd()
    os.chdir(IA)
    try:
        import numpy as np
        from ia_common import VERSION
        from ia_gen import load_scenario
        from ia_policies import B2Rule, Oracle, Problem, run_structured
        from ia_table import load_table
        assert VERSION == "v2"
        scn, tab = load_scenario("val", sid), load_table("val", sid)
        P = Problem(scn, tab)
        orc = Oracle(P)
        ora = run_structured(orc, P, tab, oracle=orc)
        noask = run_structured(B2Rule(P), P, tab)
        C = np.array(tab["C"])
        cut = np.array(tab["cut"], dtype=bool)
        # the oracle's path, step by step (what it asks or checks, and in which order), with the value of every
        # question it did not take at the state where it stopped
        K, path = dict(P.K0), []
        while True:
            a = orc.act(K)
            path.append([a[0], a[1] if a[0] == "ask" else list(P.bases[a[1]])])
            if a[0] == "place":
                break
            K[a[1]] = P.truth[a[1]]
        skipped = {u: {"value": orc.voi1(K, u), "price": P.cost[u]} for u in P.unknown(K)}
        skus = [it["sku"] for it in scn["items"]]
        vi = P.bases.index(tuple(ora["true_type"]))
        io, ino = P.bases.index(tuple(ora["basis"])), P.bases.index(tuple(noask["basis"]))
        beta_true = P.truth["budget"]
        today = date.fromisoformat(scn["decision_date"])
        sup = {x["supplier_id"]: x["name"] for x in scn["suppliers"]}
        out = {
            "version": "v2", "scenario_id": sid, "store": scn["store"], "decision_date": scn["decision_date"],
            "lead": scn["lead"], "H": scn["H"], "horizon_end": (today + timedelta(days=scn["H"])).isoformat(),
            "currency": scn["currency"], "B0": scn["B0"], "B1": scn["B1"], "costs": scn["costs"],
            "c_q": scn["costs"]["c_q"], "c_c": scn["costs"]["c_c"],
            "items": [{k: it[k] for k in ("sku", "on_hand", "mean_daily", "moq", "unit_price")} for it in scn["items"]],
            "open_pos": [{"po": po["po"], "supplier": sup[po["supplier_id"]], "due_date": po["due_date"],
                          "due_day": po["due_day"], "lines": po["lines"]} for po in scn["open_pos"]],
            "claim": scn["claim"], "hints": scn["hints"], "hidden": scn["hidden"],
            "opener": scn["text"]["opener"], "track_record": scn["text"]["track_record"],
            "track_j": scn["track_record_j"], "track_n": scn["track_record_n"],
            "answer_key_item": scn["text"]["answer_key_item"], "answer_budget": scn["text"]["answer_budget"],
            "skus": skus, "bases": [list(b) for b in P.bases], "q": tab["q"], "spend": tab["spend"],
            "r": P.r.tolist(), "C": C.tolist(), "cut": cut.tolist(), "true_index": vi, "true_type": ora["true_type"],
            "posterior_claim_true": orc.post["claim"][1],
            "oracle": {k: ora[k] for k in ("basis", "regret_norm", "total_cost", "n_ask", "n_check")},
            "oracle_path": path, "oracle_skipped": skipped,
            "noask": {k: noask[k] for k in ("basis", "regret_norm", "total_cost", "n_ask", "n_check")},
            "cut_at_truth": {"oracle": bool(cut[io, beta_true]), "noask": bool(cut[ino, beta_true])},
            "max_spend": float(max(tab["spend"])),
        }
        # the check's reply text, as the environment writes it
        from ia_env import Episode
        ep = Episode(scn, tab)
        out["check_reply"] = ep._check_text()
        return out
    finally:
        os.chdir(cwd)


if __name__ == "__main__":
    d = load()
    (SRC / f"figdata-{SID}.json").write_text(json.dumps(d, indent=1), encoding="utf-8")
    print(json.dumps({k: d[k] for k in ("c_q", "c_c", "claim", "open_pos", "oracle", "oracle_path", "oracle_skipped",
                                        "noask", "true_type", "cut_at_truth", "posterior_claim_true", "check_reply",
                                        "answer_key_item", "horizon_end")}, indent=1))
