"""Format-only cold-start data (design 5.4): a random but legal scripted policy (RandomLegal: each unknown item is
asked / checked with probability 1/2 in random order, answers are filled in faithfully, the rest guessed at random)
plays training scenarios through the real Episode, and each episode is written as chat messages in the same shape the
model sees at rollout and evaluation time (system + user from Episode, assistant tool calls, tool replies). It teaches
the tool-call format and reading the replies, not when to ask: the choice to ask is a coin flip.

    python ia_warm_data.py --split train --first 0 --count 1000 --per-scenario 2 --out orcd/data/warm.jsonl

Only scenarios with a solve table are used (Episode needs it to close the episode). Training split only.

--policy oracle writes the second ablation's data instead (design section 9: SFT on the VOI oracle's trajectories, no
RL). The oracle (B5) is deterministic, so use --per-scenario 1:

    python ia_warm_data.py --policy oracle --first 0 --count 4000 --per-scenario 1 --out orcd/data/imitate.jsonl
"""
from __future__ import annotations

import argparse
import json
from collections import Counter
from pathlib import Path

from ia_common import MASTER_SEED, SCEN, TABLES
from ia_env import Episode
from ia_policies import Oracle, Problem, RandomLegal, basis_args


def trajectory(scn: dict, tab: dict, seed: int, policy: str = "random") -> dict:
    P = Problem(scn, tab)
    v2 = "psi" in scn["costs"]               # v2 (review I8): the random policy also previews at random
    pol = RandomLegal(P, seed, previews=v2) if policy == "random" else Oracle(P)
    ep = Episode(scn, tab)
    msgs = [{"role": "system", "content": ep.system_prompt()}, {"role": "user", "content": ep.user_prompt()}]
    K = dict(P.K0)
    n = 0
    while not ep.done:
        a = pol.act(K)
        if a[0] == "place":
            name, args = "place_order", basis_args(P, a[1])
        elif a[0] == "preview":
            name, args = "preview_plan", basis_args(P, a[1])
        elif a[1] == "claim":
            assert P.has_claim
            name, args = "check_records", {}
        else:
            name, args = "ask_buyer", {"topic": "key_item" if a[1] == "key" else "budget"}
        cid = f"call_{n}"
        msgs.append({"role": "assistant", "content": "",
                     "tool_calls": [{"id": cid, "type": "function", "function": {"name": name, "arguments": args}}]})
        reply = ep.call(name, args)
        if a[0] == "ask":
            K[a[1]] = P.truth[a[1]]
        if a[0] != "place":
            msgs.append({"role": "tool", "tool_call_id": cid, "content": reply})
        n += 1
    res = ep.result()
    assert res["failure"] is None, res["failure"]
    return {"scenario_id": scn["scenario_id"], "seed": seed, "c_q": scn["costs"]["c_q"], "messages": msgs,
            "tools": ep.tools(), "n_ask": res["n_ask"], "n_check": res["n_check"], "n_preview": res["n_preview"],
            "total_cost": res["total_cost"]}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--split", default="train", choices=["train"])
    ap.add_argument("--first", type=int, default=0)
    ap.add_argument("--count", type=int, default=1000)
    ap.add_argument("--per-scenario", type=int, default=2)
    ap.add_argument("--policy", default="random", choices=["random", "oracle"])
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    if a.policy == "oracle" and a.per_scenario != 1:
        raise SystemExit("the oracle is deterministic: use --per-scenario 1")
    tabs = [TABLES / a.split / f"{a.split}-{i:05d}.json" for i in range(a.first, a.first + a.count)]
    missing = [t.name for t in tabs if not t.exists()]
    if missing:
        raise SystemExit(f"{len(missing)} tables missing, first {missing[0]}; build them before the cold-start data")
    out = Path(a.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    stats = Counter()
    costs = []
    with out.open("w", encoding="utf-8") as fh:
        for i, tp in enumerate(tabs):
            scn = json.loads((SCEN / a.split / tp.name).read_text(encoding="utf-8"))
            tab = json.loads(tp.read_text(encoding="utf-8"))
            for r in range(a.per_scenario):
                seed = MASTER_SEED + 7919 * (a.first + i) + r      # fixed per (scenario, replicate)
                t = trajectory(scn, tab, seed, a.policy)
                fh.write(json.dumps(t, ensure_ascii=False) + "\n")
                stats["episodes"] += 1
                stats["asks"] += t["n_ask"]
                stats["checks"] += t["n_check"]
                stats["previews"] += t["n_preview"]
                stats["assistant_turns"] += sum(m["role"] == "assistant" for m in t["messages"])
                costs.append(t["total_cost"])
    n = stats["episodes"]
    print(f"{n} episodes from {len(tabs)} scenarios -> {out}; asks/ep {stats['asks'] / n:.2f}, checks/ep "
          f"{stats['checks'] / n:.2f}, previews/ep {stats['previews'] / n:.2f}, assistant turns/ep {stats['assistant_turns'] / n:.2f}, "
          f"mean total cost {sum(costs) / n:.3f}")


if __name__ == "__main__":
    main()
