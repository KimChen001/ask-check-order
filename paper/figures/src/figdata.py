"""Numbers for fig-episode and fig-table-heatmap, all read from one v2 validation scenario (scenarios-v2/, tables-v2/).

    python figdata.py            # prints the record and writes figdata-<SID>.json next to this file

Read only: imports the environment's own code (ia_env, ia_policies, ia_table, ia_gen) and runs the No-ask rule and the
oracle exactly as ia_eval.py does. No model, no solver call (the table is precomputed), no test split. Validation data
are development data; the figures use them only to illustrate the environment.

Why val-00038 (12/13, v2 environment). The 12/07 example, val-00234, used the template claim_po_early[18] ("can ship
PO-2484 as soon as 9/9"), a ship date that the generator treats as the arrival date (an outside reader found it; see
the paper's release appendix). The experiment session's scan (outputs/fig2/scan_fig2.py, validation only) kept the
false purchase-order claims that the oracle checks and the No-ask rule adopts, with three items (a 16 x 16 table),
neither order cut at the true state, and a claim that names an arrival date: eight qualify. val-00038 keeps the old
example's point, a claim that is probably true but false and is checked anyway:
  - the buyer has 7 of 10 past corrections confirmed (posterior 0.67 that the claim is true) and writes "Note PO-2269
    moved out to Sep 12." (claim_po_late[17]); the snapshot has PO-2269 (50 x FOODS_3_534) due 2014-09-02, inside the
    cover period that ends 2014-09-07, and the snapshot is right;
  - adopting the claim (the No-ask rule) orders the 50 units again; with the budget it assumes fixed ($290) nothing
    is left for the stated priority item FOODS_3_755: regret 3.615;
  - the oracle pays one purchase-order check (0.25 c_q = 0.0125 at c_q = 0.05), learns the true date, does not ask
    about the budget, whose answer is then worth 0, and places (FOODS_3_755, fixed, snapshot): regret 0, total 0.0125;
  - the priority item is stated in the message; the budget is not (it is flexible, up to $377);
  - no overspend charge applies to either order under the true state; regrets lie in [0, 14.6].
The alternative val-00469 (early claim, but a 2-of-10 buyer, posterior 0.28) loses that point.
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

SID = "val-00038"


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
