"""Report on the information-condition pilot (ia_info.py; development evidence only).

    IA_VERSION=v2 python ia_info_report.py --split val --pairs pre4b-v2:pre4b-v2-F,pre27b-v2:pre27b-v2-F

Headline (owner decision 12/05): the Rao-Blackwellized (RB) cost, ia_eval.rb_cost: prices paid + expected regret of
the placed basis under the posterior given what the agent knew when it ordered (for an episode without an order, the
expected ordering-nothing regret under what it knew at the end). Then, for each tag: mean / se / median realized total cost, the share of episodes above 1, failures and their reasons, replies cut
by the length limit, calls per episode. "Basis gap": for episodes that placed an order, the expected loss of the
placed basis minus that of the best basis, both under the posterior given what the agent knew when it ordered (the
opener plus the answers it bought); 0 means it ordered the best basis for its knowledge. Paired T-vs-F differences per
model, with and without episodes that failed in either condition, and the five worst F episodes.
"""

from __future__ import annotations

import os

os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")

import argparse
import json
from collections import Counter

import numpy as np

from ia_common import RUNS
from ia_eval import rb_cost
from ia_gen import load_scenario
from ia_policies import Problem
from ia_table import load_table


def episode_view(rec: dict, P: Problem, tab: dict) -> dict:
    res = rec["result"]
    K = dict(P.K0)
    if res.get("n_ask_key"):
        K["key"] = P.truth["key"]
    if res.get("n_ask_budget"):
        K["budget"] = P.truth["budget"]
    if res.get("n_check") and P.has_claim:
        K["claim"] = P.truth["claim"]
    gap = None
    if res.get("basis") is not None:
        pv = P.type_probs(K)
        exp = P.r @ (pv / pv.sum())
        gap = float(exp[P.idx[tuple(res["basis"])]] - exp.min())
    lengths = sum(1 for t in rec.get("turns", []) if t.get("finish_reason") == "length")
    return {"sid": rec["scenario_id"], "rb": rb_cost(P, res, P.scn, tab)[0], "cost": res["total_cost"], "regret": res["regret_norm"],
            "failure": res.get("failure"), "asks": res["n_ask"], "checks": res["n_check"], "previews": res["n_preview"],
            "calls": res["n_calls"], "basis": res.get("basis"), "true": res.get("true_type"), "gap": gap,
            "length_cut": lengths, "prompt_tokens": (rec.get("usage") or {}).get("prompt_tokens", 0),
            "completion_tokens": (rec.get("usage") or {}).get("completion_tokens", 0)}


def load_tag(tag: str, split: str, cache: dict) -> dict:
    out = {}
    for f in sorted((RUNS / tag).glob(f"{split}-*.json")):
        rec = json.load(open(f, encoding="utf-8"))
        sid = rec["scenario_id"]
        if sid not in cache:
            scn, tab = load_scenario(split, sid), load_table(split, sid)
            cache[sid] = (Problem(scn, tab), tab)
        out[sid] = episode_view(rec, *cache[sid])
    return out


def summary(tag: str, eps: dict) -> None:
    c = np.array([e["cost"] for e in eps.values()])
    rb = np.array([e["rb"] for e in eps.values()])
    gaps = np.array([e["gap"] for e in eps.values() if e["gap"] is not None])
    fails = Counter((e["failure"] or "")[:60] for e in eps.values() if e["failure"])
    print(f"== {tag}: n {len(c)}  RB cost {rb.mean():.3f} (se {rb.std(ddof=1) / np.sqrt(len(rb)):.3f})")
    print(f"   realized: mean {c.mean():.3f} (se {c.std(ddof=1) / np.sqrt(len(c)):.3f})  median {np.median(c):.3f}"
          f"  share>1 {np.mean(c > 1):.2f}  max {c.max():.2f}")
    print(f"   asks/ep {np.mean([e['asks'] for e in eps.values()]):.2f}  checks/ep "
          f"{np.mean([e['checks'] for e in eps.values()]):.2f}  previews/ep {np.mean([e['previews'] for e in eps.values()]):.2f}"
          f"  calls/ep {np.mean([e['calls'] for e in eps.values()]):.2f}")
    print(f"   basis gap (placed orders, n {len(gaps)}): mean {gaps.mean():.3f}  median {np.median(gaps):.3f}  "
          f"share 0 {np.mean(gaps < 1e-9):.2f}")
    print(f"   failures {sum(fails.values())}: {dict(fails)}")
    print(f"   replies cut by the length limit: {sum(e['length_cut'] for e in eps.values())} in "
          f"{sum(1 for e in eps.values() if e['length_cut'])} episodes")
    print(f"   tokens/ep: prompt {np.mean([e['prompt_tokens'] for e in eps.values()]):.0f}  completion "
          f"{np.mean([e['completion_tokens'] for e in eps.values()]):.0f}")


def paired(t: str, f: str, et: dict, ef: dict) -> None:
    sids = sorted(set(et) & set(ef))
    r = np.array([ef[s]["rb"] - et[s]["rb"] for s in sids])
    d = np.array([ef[s]["cost"] - et[s]["cost"] for s in sids])
    ok = [s for s in sids if not et[s]["failure"] and not ef[s]["failure"]]
    d2 = np.array([ef[s]["cost"] - et[s]["cost"] for s in ok])
    print(f"== paired F - T ({f} - {t}): n {len(r)}  RB {r.mean():+.3f} (se {r.std(ddof=1) / np.sqrt(len(r)):.3f}, "
          f"sd {r.std(ddof=1):.3f})")
    print(f"   realized: mean {d.mean():+.3f} (se {d.std(ddof=1) / np.sqrt(len(d)):.3f})  "
          f"median {np.median(d):+.3f}  F better in {np.mean(d < -1e-9):.2f}, worse in {np.mean(d > 1e-9):.2f}")
    print(f"   without failures in either (n {len(d2)}): mean {d2.mean():+.3f} (se {d2.std(ddof=1) / np.sqrt(len(d2)):.3f})")
    worst = sorted(sids, key=lambda s: -ef[s]["cost"])[:5]
    for s in worst:
        e, g = ef[s], et[s]
        print(f"   worst F {s}: F RB {e['rb']:.2f}, cost {e['cost']:.2f} (regret {e['regret']:.2f}, fail {e['failure']}, basis {e['basis']}, "
              f"true {e['true']}, asks {e['asks']}, checks {e['checks']}, gap {e['gap']}) | T cost {g['cost']:.2f}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--split", default="val")
    ap.add_argument("--pairs", required=True, help="T:F tag pairs, comma separated")
    a = ap.parse_args()
    cache = {}
    for pair in a.pairs.split(","):
        t, f = pair.split(":")
        et, ef = load_tag(t, a.split, cache), load_tag(f, a.split, cache)
        summary(t, et)
        summary(f, ef)
        paired(t, f, et, ef)
        print()


if __name__ == "__main__":
    main()
