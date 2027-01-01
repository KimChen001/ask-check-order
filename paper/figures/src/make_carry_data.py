"""steepness-and-bar.json: the data of fig_carry.py, from paycurve.py (panel-30-2026-12-27/analysis, e4ea6356 notes): the steepness and the bar of every pay curve divided by the planner's in the same run, both domains."""
import json
from pathlib import Path
NOTES = Path(r"C:\Users\chinc\AppData\Roaming\Claude\side-session-notes\local_e4ea6356-11f9-4105-a494-e2a678c3eb5a")
S = Path(__file__).resolve().parent; P = json.load(open(NOTES / "panel-30-2026-12-27/analysis/paycurve.json", encoding="utf-8")); M = ["GPT-6.3 Astra", "GPT-6.2 Sol", "Claude Opus 5.6", "Claude Opus 5.5", "Claude Sonnet 5.5", "Gemma 4 31B", "Qwen3.6-27B", "Qwen3-4B"]
out = {"note": "each pair: replenishment, air cargo; relative to the planner in the same run; bar only for models whose curve is steep enough to have one inside the range of worths"}
for k, key in (("steepness", "slope ratio"), ("bar", "bar ratio")): out[k] = {c: {m: [round(P[f"{d}|{c}"][m][key][0], 4) for d in ("replenishment", "air cargo")] for m in (M if k == "steepness" else M[:6])} for c in "TPF"}
(S / "steepness-and-bar.json").write_text(json.dumps(out, indent=1) + "\n", encoding="utf-8", newline="\n"); print(json.dumps(out)[:600])
