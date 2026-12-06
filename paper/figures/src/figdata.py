"""Numbers for fig-episode and fig-table-heatmap, all read from one validation scenario (v1 scenarios/ and tables/).

    python figdata.py            # prints the record and writes figdata-val-00091.json next to this file

Read only: imports the environment's own code (ia_env, ia_policies, ia_table, ia_gen) and runs the No-ask rule and the
oracle through ia_env.Episode exactly as ia_eval.py does. No model, no solver call (the table is precomputed), no
test split. Validation data are development data; the figures use them only to illustrate the environment.

Why val-00091 (chosen from the 100 validation scenarios with tables): three items and a stock claim, so the table is
16 x 16 with all three unknowns; nothing is hinted; the claim is false although the track record (7 of 10) says it is
probably true, so believing it has a price (No-ask regret 0.25); the budget never binds (every basis spends at most
$2,845 of $4,120), so the budget question cannot change the order and the oracle skips it; regrets lie in [0, 1.55],
so one square-root colour scale shows the whole table; and the table check (outputs/check-table-val-*.json)
reports no problem for it.
"""

from __future__ import annotations

import json
import os
import sys
from pathlib import Path

os.environ["IA_VERSION"] = "v1"                    # the v1 scenarios/ and tables/, whatever the shell has set
os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
SRC = Path(__file__).resolve().parent
IA = SRC.parents[2]                                 # .local/research/interaction-agent
if str(IA) not in sys.path:
    sys.path.insert(0, str(IA))

SID = "val-00091"


def load(sid: str = SID) -> dict:
    cwd = os.getcwd()
    os.chdir(IA)
    try:
        import numpy as np
        from ia_gen import load_scenario
        from ia_policies import B2Rule, Oracle, Problem, run_structured
        from ia_table import load_table
        scn, tab = load_scenario("val", sid), load_table("val", sid)
        P = Problem(scn, tab)
        orc = Oracle(P)
        ora = run_structured(orc, P, tab, oracle=orc)
        noask = run_structured(B2Rule(P), P, tab)
        C = np.array(tab["C"])
        # the oracle's path, step by step (what it asks and in which order)
        K, path = dict(P.K0), []
        while True:
            a = orc.act(K)
            path.append([a[0], a[1] if a[0] == "ask" else list(P.bases[a[1]])])
            if a[0] == "place":
                break
            K[a[1]] = P.truth[a[1]]
        skus = [it["sku"] for it in scn["items"]]
        vi = P.bases.index(tuple(ora["true_type"]))
        out = {
            "scenario_id": sid, "store": scn["store"], "decision_date": scn["decision_date"], "lead": scn["lead"],
            "H": scn["H"], "currency": scn["currency"], "B0": scn["B0"], "B1": scn["B1"],
            "c_q": scn["costs"]["c_q"], "c_c": scn["costs"]["c_c"],
            "items": [{k: it[k] for k in ("sku", "on_hand", "mean_daily", "moq", "unit_price")} for it in scn["items"]],
            "claim": scn["claim"], "hints": scn["hints"], "hidden": scn["hidden"],
            "opener": scn["text"]["opener"], "track_record": scn["text"]["track_record"],
            "track_j": scn["track_record_j"], "track_n": scn["track_record_n"],
            "answer_key_item": scn["text"]["answer_key_item"], "answer_budget": scn["text"]["answer_budget"],
            "skus": skus, "bases": [list(b) for b in P.bases], "q": tab["q"], "spend": tab["spend"],
            "r": P.r.tolist(), "C": C.tolist(), "true_index": vi, "true_type": ora["true_type"],
            "posterior_claim_true": orc.post["claim"][1],
            "oracle": {k: ora[k] for k in ("basis", "regret_norm", "total_cost", "n_ask", "n_check")},
            "oracle_path": path,
            "noask": {k: noask[k] for k in ("basis", "regret_norm", "total_cost", "n_ask", "n_check")},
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
    print(json.dumps({k: d[k] for k in ("oracle", "oracle_path", "noask", "true_type", "max_spend",
                                        "posterior_claim_true", "check_reply")}, indent=1))
