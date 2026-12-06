"""Diagnostic: the oracle's exact expected cost per scenario three ways.
(a) given the scenario's realized opener (ia_decomp ladder: -Oracle.value(K0));
(b) averaged over the generator's openers for the same base (ia_rules.scen_eval, closed form);
(c) averaged over openers by enumerating hints and j with ia_checks.joint_given_opener (first n_enum scenarios only).
(b) and (c) must agree per scenario; the mean of (a) must agree with (b) up to sampling of the openers.
Also (a) vs (b) for or_noask and b2, split by claim / hints and by scenario index block, with standard errors.
    IA_VERSION=v2 python orcd/ladder_vs_rules.py val 500 20"""
import itertools
import os
import sys
from pathlib import Path

os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
import numpy as np  # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from ia_checks import joint_given_opener  # noqa: E402
from ia_eval import load_pairs  # noqa: E402
from ia_policies import Oracle, Problem  # noqa: E402
from ia_rules import scen_eval  # noqa: E402


def enumerated(scn, tab):
    n = len(scn["items"])
    skus = [it["sku"] for it in scn["items"]]
    tot = ptot = 0.0
    for hk, hb in itertools.product([None] + list(range(1, n + 1)), [None, "fixed", "flexible"]):
        v0 = None
        for j in range(scn["track_record_n"] + 1):
            s2 = dict(scn)
            s2["hints"] = {"key_item": skus[hk - 1] if hk else None, "budget": hb}
            s2["track_record_j"] = j
            P = Problem(s2, tab)
            po = joint_given_opener(P).sum()
            if po <= 0:
                continue
            if v0 is None or scn["claim"] is not None:          # without a claim j carries no information
                v0 = -Oracle(P).value(dict(P.K0))[0]
            ptot += po
            tot += po * v0
    return tot / ptot, ptot


split, count, n_enum = sys.argv[1], int(sys.argv[2]), int(sys.argv[3])
rows = []
for i, (scn, tab) in enumerate(load_pairs(split)[:count]):
    P = Problem(scn, tab)
    orc = Oracle(P)
    a = -orc.value(dict(P.K0))[0]
    a_noask = -orc.stop(dict(P.K0))[0]
    res = scen_eval(P)[0]
    c = enumerated(scn, tab)[0] if i < n_enum else float("nan")
    rows.append(dict(i=i, a=a, b=res["oracle"], c=c, a_noask=a_noask, b_noask=res["or_noask"], b_b2=res["b2"],
                     claim=scn["claim"] is not None, key=scn["hints"]["key_item"] is not None,
                     bud=scn["hints"]["budget"] is not None, cq=scn["costs"]["c_q"], j=scn["track_record_j"],
                     k=scn["hidden"]["k"]))


def line(name, rs):
    if not rs:
        return
    d = np.array([r["a"] - r["b"] for r in rs])
    dn = np.array([r["a_noask"] - r["b_noask"] for r in rs])
    print(f"  {name:<22} n={len(rs):4d}  oracle realized {np.mean([r['a'] for r in rs]):.4f} exact "
          f"{np.mean([r['b'] for r in rs]):.4f} diff {d.mean():+.4f} (se {d.std(ddof=1) / np.sqrt(len(rs)):.4f})   "
          f"noask realized {np.mean([r['a_noask'] for r in rs]):.4f} exact {np.mean([r['b_noask'] for r in rs]):.4f} "
          f"diff {dn.mean():+.4f} (se {dn.std(ddof=1) / np.sqrt(len(rs)):.4f})")


ce = [r for r in rows if r["c"] == r["c"]]
if ce:
    print(f"{split}: enumerated vs ia_rules on {len(ce)} scenarios: max |diff| "
          f"{max(abs(r['b'] - r['c']) for r in ce):.2e}")
print(f"{split} first {len(rows)} (b2 exact mean {np.mean([r['b_b2'] for r in rows]):.4f}):")
line("all", rows)
for lo in range(0, len(rows), 100):
    line(f"index {lo}-{lo + 99}", rows[lo:lo + 100])
for name, f in [("claim", lambda r: r["claim"]), ("no claim", lambda r: not r["claim"]),
                ("key hint", lambda r: r["key"]), ("no key hint", lambda r: not r["key"]),
                ("key item exists", lambda r: r["k"] != 0), ("no key item", lambda r: r["k"] == 0),
                ("budget hint", lambda r: r["bud"]), ("no budget hint", lambda r: not r["bud"])]:
    line(name, [r for r in rows if f(r)])
for cq in sorted({r["cq"] for r in rows}):
    line(f"c_q={cq}", [r for r in rows if r["cq"] == cq])
cl = [r for r in rows if r["claim"]]
if cl:
    print("  track record j among claims:", np.bincount([r["j"] for r in cl], minlength=11).tolist())
