"""Write restraint-test-main.json: how often each method pays for a question or check, by whether anything is worth
its price at the opening message (exploratory; Appendix app:voi, Table tab:restraint).

    python restraint.py

V_s is the value of the chance to ask and check in scenario s (Appendix app:choice), read from the freeze file
outputs/route-H-test-main.json (SHA-256 f934a7b2..., written on 2026-12-08 before any test run). The oracle orders at
once exactly when V_s = 0. A method "pays" in a scenario if it buys at least one question or check there. This split
was chosen after the results were read: it is exploratory and has no test.

Per-episode rows come from the frozen evaluations of 2026-12-11 and 2026-12-13 (field rows); GPT-6.2 Sol's rows are
recomputed from its local run records with the project's own ia_eval.model_rows, imported unchanged, and Opus's text
run is recomputed the same way and must match the frozen rows, which checks the path. The Qwen models' runs are on
ORCD and are not included. Writes only the JSON next to this script; the SHA-256 of each source is recorded in it.
"""

from __future__ import annotations

import hashlib
import json
import os
import sys
from collections import defaultdict
from pathlib import Path

SRC = Path(__file__).resolve().parent
IA = SRC.parents[2]                      # .../interaction-agent
OUT = SRC / "restraint-test-main.json"
ROUTE = IA / "outputs" / "route-H-test-main.json"
FROZEN = [IA / "outputs" / "eval-runs-v2-test-main-20261211-213612.json",
          IA / "outputs" / "eval-runs-v2-test-main-20261213-094512.json",
          IA / "outputs" / "eval-runs-v2-test-main-20261220-090054.json",   # GPT-6.3 Astra (frozen, 12/20)
          IA / "outputs" / "eval-runs-v2-test-main-20261223-012138.json"]   # Claude Opus 5.6 (frozen, 12/23)
KEEP = ["B5", "OracleTextPrior", "B4", "B3", "opus-test", "opus-test-P", "opus-test-F", "sonnet-test",
        "sonnet-test-P", "sonnet-test-F", "dsf41-test", "dsf41-test-P", "dsf41-test-F",
        "astra-test", "astra-test-P", "astra-test-F", "opus56-test", "opus56-test-P", "opus56-test-F"]
SOL = ["psol62q-test", "psol62q-test-P", "psol62q-test-F"]
PRICES = ["0.05", "0.15", "0.4"]


def sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def tally(rows, vmap) -> dict:
    stat = defaultdict(lambda: [0, 0])
    for r in rows:
        grp = "restraint" if vmap[r["scenario_id"]] <= 1e-12 else "pursuit"
        paid = int(r["n_ask"] + r["n_check"] > 0)
        for g in (grp, f"{grp} | {r['c_q']}"):
            stat[g][0] += paid
            stat[g][1] += 1
    return {g: {"paid": p, "scenarios": n, "pay_rate": p / n} for g, (p, n) in sorted(stat.items())}


def main() -> None:
    out = {"note": "Share of scenarios in which a method pays for at least one question or check, main test, split by "
                   "V_s = 0 (restraint: nothing is worth its price at the opening message; the oracle orders at once) "
                   "and V_s > 0 (pursuit), overall and by question price. Exploratory: chosen after the results "
                   "were read. B5 = oracle, B4 = Minimax regret, B3 = Solver impact.",
           "split": "test-main", "sources": {ROUTE.name: sha(ROUTE)}, "methods": {}}
    vmap = json.loads(ROUTE.read_text(encoding="utf-8"))["V"]
    assert len(vmap) == 1000
    frozen = {}
    for f in FROZEN:
        out["sources"][f.name] = sha(f)
        d = json.loads(f.read_text(encoding="utf-8"))
        assert d["summary"]["split"] == "test-main"
        for r in d["rows"]:
            if r["method"] in KEEP:
                frozen.setdefault(r["method"], {})[r["scenario_id"]] = r
    for m in KEEP:
        assert len(frozen[m]) == 1000, (m, len(frozen[m]))
        out["methods"][m] = tally(frozen[m].values(), vmap)
    os.environ["IA_VERSION"] = "v2"
    sys.path.insert(0, str(IA))
    cwd = os.getcwd()
    os.chdir(IA)
    try:
        from ia_eval import load_pairs, model_rows
        pairs = {s["scenario_id"]: (s, t) for s, t in load_pairs("test-main")}
        rows = model_rows("test-main", ["opus-test"] + SOL, pairs)
    finally:
        os.chdir(cwd)
    by = defaultdict(dict)
    for r in rows:
        by[r["method"]][r["scenario_id"]] = r
    for sid, r in by["opus-test"].items():          # path check against the frozen evaluation
        f = frozen["opus-test"][sid]
        assert (r["n_ask"], r["n_check"], r["c_q"]) == (f["n_ask"], f["n_check"], f["c_q"]), sid
    for m in SOL:
        assert len(by[m]) == 1000, (m, len(by[m]))
        out["methods"][m] = tally(by[m].values(), vmap)
    runs = sorted(p for m in SOL for p in (IA / "runs" / m).glob("*.json"))
    h = hashlib.sha256()
    for p in runs:
        h.update(p.name.encode()); h.update(p.read_bytes())
    out["sources"]["runs/psol62q-test{,-P,-F}/*.json (%d files)" % len(runs)] = h.hexdigest()
    OUT.write_text(json.dumps(out, indent=1, sort_keys=True), encoding="utf-8")
    print("wrote", OUT)
    for m, s in out["methods"].items():
        print("%-16s" % m, " ".join("%s %.3f (%d)" % (g, v["pay_rate"], v["scenarios"]) for g, v in s.items()
                                    if g in ("restraint", "pursuit") or g.startswith("restraint |")))


if __name__ == "__main__":
    main()
