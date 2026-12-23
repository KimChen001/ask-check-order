"""Write byprice-test-main.json: questions and checks per episode by question price on the main test (Figure 3b).

    python byprice.py

The split by question price is planned and descriptive ("Results are split by question cost and by stakes").
Opus 5.5, Sonnet 5.5 and the reference policies are read from the frozen evaluation of 2026-12-11
(outputs/eval-runs-v2-test-main-20261211-213612.json), DeepSeek V4.1 Flash from that of 2026-12-13
(outputs/eval-runs-v2-test-main-20261213-094512.json): field summary.by_c_q. GPT-6.2 Sol was evaluated on ORCD, so
its rows are recomputed here from its local run records (runs/psol62q-test, -P, -F) with the project's own
ia_eval.model_rows and ia_eval.summarize, imported unchanged; Opus's text run is recomputed the same way and must
match the frozen file, which checks the path. The Qwen models' runs are on ORCD and are not included.
Writes only the JSON next to this script; the SHA-256 of each source is recorded in it.
"""

from __future__ import annotations

import hashlib
import json
import os
import sys
from pathlib import Path

SRC = Path(__file__).resolve().parent
IA = SRC.parents[2]                      # .../interaction-agent
OUT = SRC / "byprice-test-main.json"
FROZEN = [IA / "outputs" / "eval-runs-v2-test-main-20261211-213612.json",
          IA / "outputs" / "eval-runs-v2-test-main-20261213-094512.json",
          IA / "outputs" / "eval-runs-v2-test-main-20261220-090054.json",   # GPT-6.3 Astra (frozen, 12/20)
          IA / "outputs" / "eval-runs-v2-test-main-20261223-012138.json"]   # Claude Opus 5.6 (frozen, 12/23)
KEEP = ["B5", "OracleTextPrior", "OracleNoAsk", "opus-test", "opus-test-P", "opus-test-F", "sonnet-test",
        "sonnet-test-P", "sonnet-test-F", "dsf41-test", "dsf41-test-P", "dsf41-test-F",
        "astra-test", "astra-test-P", "astra-test-F", "opus56-test", "opus56-test-P", "opus56-test-F"]
SOL = ["psol62q-test", "psol62q-test-P", "psol62q-test-F"]
FIELDS = ["episodes", "asks_per_ep", "checks_per_ep", "rb_cost_mean"]


def main() -> None:
    out = {"note": "Questions and checks per episode by question price c_q, main test (planned descriptive split). "
                   "B5 is the oracle.", "split": "test-main", "sources": {}, "by_c_q": {}}
    for f in FROZEN:
        raw = f.read_bytes()
        out["sources"][f.name] = hashlib.sha256(raw).hexdigest()
        s = json.loads(raw.decode("utf-8"))["summary"]
        assert s["split"] == "test-main"
        for key, v in s["by_c_q"].items():
            m, c = key.split(" | ")
            if m in KEEP and key not in out["by_c_q"]:
                out["by_c_q"][key] = {k: v[k] for k in FIELDS}
    os.environ["IA_VERSION"] = "v2"
    sys.path.insert(0, str(IA))
    cwd = os.getcwd()
    os.chdir(IA)
    try:
        from ia_eval import load_pairs, model_rows, summarize
        pairs = {s["scenario_id"]: (s, t) for s, t in load_pairs("test-main")}
        rows = model_rows("test-main", ["opus-test"] + SOL, pairs)
    finally:
        os.chdir(cwd)
    by = summarize(rows, by="c_q")
    for key, v in by.items():
        m = key.split(" | ")[0]
        if m == "opus-test":                 # path check against the frozen evaluation
            for k in FIELDS:
                assert abs(v[k] - out["by_c_q"][key][k]) < 1e-9, (key, k, v[k], out["by_c_q"][key][k])
        else:
            out["by_c_q"][key] = {k: v[k] for k in FIELDS}
    runs = sorted(p for m in SOL for p in (IA / "runs" / m).glob("*.json"))
    h = hashlib.sha256()
    for p in runs:
        h.update(p.name.encode()); h.update(p.read_bytes())
    out["sources"]["runs/psol62q-test{,-P,-F}/*.json (%d files)" % len(runs)] = h.hexdigest()
    OUT.write_text(json.dumps(out, indent=1, sort_keys=True), encoding="utf-8")
    print("wrote", OUT, len(out["by_c_q"]), "rows")


if __name__ == "__main__":
    main()
