"""Paired excess over the oracle B5, realized and in expectation (writing-session check, 12/05; dev evidence).

For each run episode and the oracle B5 on the same scenario (v2 val):
  realized       total cost on the scenario's one hidden draw (as in every table so far)
  path-expected  prices paid + E[r(placed basis) | K], K = opener + the answers this path bought. This integrates out
                 whatever the agent did not learn; only the answers it bought still depend on the draw.
  B5 value       the oracle's expected cost from the opener (Oracle.value(K0)), fully over the hidden draw.
Reports mean (se) of: realized model - realized B5; path-expected model - path-expected B5; path-expected model -
B5 value. The last is unbiased for the model's expected excess over the oracle and is >= 0 in expectation (Prop. 1).
"""
import json
import sys

import numpy as np

sys.path.insert(0, sys.argv[1])
import ia_eval  # noqa: E402
from ia_common import RUNS  # noqa: E402
from ia_gen import load_scenario  # noqa: E402
from ia_policies import Oracle, Problem  # noqa: E402
from ia_table import load_table  # noqa: E402


def known_after(P, n_ask_key, n_ask_budget, n_check):
    K = dict(P.K0)
    if n_ask_key:
        K["key"] = P.truth["key"]
    if n_ask_budget:
        K["budget"] = P.truth["budget"]
    if n_check and P.has_claim:
        K["claim"] = P.truth["claim"]
    return K


def path_expected(P, res, K):
    prices = res["n_ask"] * res["c_q"] + res["n_check"] * res["c_c"]
    if res.get("basis") is None:
        return None, prices
    pv = P.type_probs(K)
    exp = P.r @ (pv / pv.sum())
    b = P.idx[tuple(res["basis"])]
    realized_r = P.r[b, P.idx[tuple(res["true_type"])]]
    return prices + float(exp[b]), prices + float(realized_r)


ref = {}
for i in range(100):
    sid = f"val-{i:05d}"
    scn, tab = load_scenario("val", sid), load_table("val", sid)
    P = Problem(scn, tab)
    orc = Oracle(P)
    res = ia_eval.run_structured(orc, P, tab)
    calls = ia_eval._calls_of(orc, P, tab)
    K = known_after(P, any(c.get("args", {}).get("topic") == "key_item" for c in calls),
                    any(c.get("args", {}).get("topic") == "budget" for c in calls),
                    any(c["tool"] == "check_records" for c in calls))
    pe, recon = path_expected(P, res, K)
    assert abs(recon - res["total_cost"]) < 1e-9, (sid, recon, res["total_cost"])
    ref[sid] = {"P": P, "real": res["total_cost"], "pe": pe, "value": -orc.value(dict(P.K0))[0]}   # value() is a reward (minus expected cost)

b5 = np.array([ref[s]["real"] for s in sorted(ref)])
print(f"B5 realized mean {b5.mean():.3f}; path-expected {np.mean([ref[s]['pe'] for s in ref]):.3f}; "
      f"value (expected from the opener) {np.mean([ref[s]['value'] for s in ref]):.3f}")


def se(x):
    return x.std(ddof=1) / np.sqrt(len(x))


for tag in sys.argv[2:]:
    d_real, d_pe, d_val, worst = [], [], [], []
    bad = 0
    for sid, R in sorted(ref.items()):
        rec = json.loads((RUNS / tag / f"{sid}.json").read_text(encoding="utf-8"))
        res = rec["result"]
        P = R["P"]
        K = known_after(P, res.get("n_ask_key"), res.get("n_ask_budget"), res.get("n_check"))
        pe, recon = path_expected(P, res, K)
        if pe is None:                                  # failure: no order; its cost is already "expected" (Z0)
            pe = res["total_cost"]
        elif abs(recon - res["total_cost"]) > 1e-6:
            bad += 1
        d_real.append(res["total_cost"] - R["real"])
        d_pe.append(pe - R["pe"])
        d_val.append(pe - R["value"])
        worst.append((res["total_cost"] - R["real"], sid, res["total_cost"], R["real"], pe, R["pe"]))
    d_real, d_pe, d_val = map(np.array, (d_real, d_pe, d_val))
    worst.sort(reverse=True)
    print(f"{tag}: realized - B5 {d_real.mean():+.3f} ({se(d_real):.3f}) | path-expected - B5 path-expected "
          f"{d_pe.mean():+.3f} ({se(d_pe):.3f}) | path-expected - B5 value {d_val.mean():+.3f} ({se(d_val):.3f})"
          + (f" | {bad} cost reconstructions off" if bad else ""))
    w = worst[0]
    print(f"   largest realized excess {w[1]}: model {w[2]:.3f} vs B5 {w[3]:.3f}; path-expected model {w[4]:.3f} vs "
          f"B5 {w[5]:.3f}")
