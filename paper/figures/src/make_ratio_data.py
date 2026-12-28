"""ratio-to-planner.json: the data of fig_ratio.py, from ratio_versions.py (panel-30-2026-12-27/analysis, e4ea6356 notes): what each model spends on answers not worth their price, relative to the exact planner in the same run,
with its 95% interval, the lowest and highest ratio over the planner's versions, and against how many of them the model spends reliably more."""
import json
from pathlib import Path
NOTES = Path(r"C:\Users\chinc\AppData\Roaming\Claude\side-session-notes\local_e4ea6356-11f9-4105-a494-e2a678c3eb5a")
S = Path(__file__).resolve().parent; V = json.load(open(NOTES / "panel-30-2026-12-27/analysis/ratio_versions.json", encoding="utf-8"))
M = ["GPT-6.3 Astra", "GPT-6.2 Sol", "Claude Opus 5.6", "Claude Opus 5.5", "Claude Sonnet 5.5", "DeepSeek V4.1 Flash", "Gemma 4 31B", "GLM-4.7-Flash", "Qwen3.6-27B", "Qwen3-4B"]
out = {"note": "main test; ratio of spending on answers not worth their price to the exact planner's; T: text, P: also the probabilities", "versions": V["versions"], **{c: {m: {"ratio": [round(x, 4) for x in V[c][m]["ratio"]], "range": [round(V[c][m][k], 4) for k in ("lowest", "highest")], "above": V[c][m]["above"]} for m in M} for c in "TP"}}
(S / "ratio-to-planner.json").write_text(json.dumps(out, indent=1) + "\n", encoding="utf-8", newline="\n"); print(json.dumps(out)[:500])
