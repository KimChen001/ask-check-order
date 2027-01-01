"""what-money-buys.json: the data of fig_money.py, air cargo: what an episode costs in three parts (lost by the plan, spent on answers worth their price, spent on answers not worth it), capped, from split_cargo.json
(panel-30-2026-12-27/analysis, e4ea6356 notes; the numbers of Table moneycargo)."""
import json
from pathlib import Path
NOTES = Path(r"C:\Users\chinc\AppData\Roaming\Claude\side-session-notes\local_e4ea6356-11f9-4105-a494-e2a678c3eb5a")
S = Path(__file__).resolve().parent; K = json.load(open(NOTES / "panel-30-2026-12-27/analysis/split_cargo.json", encoding="utf-8"))
ORDER = ["planner", "GPT-6.3 Astra", "GPT-6.2 Sol", "Claude Opus 5.6", "Claude Opus 5.5", "Claude Sonnet 5.5", "Gemma 4 31B", "Qwen3.6-27B", "Qwen3-4B"]
out = {"source": "split_cargo.py (12/27): percent of the best plan's cost, each episode's cost capped at 100; [lost by the plan, spent on answers worth their price, spent on answers not worth it]; planner = exact planner with the same information"}
for c in "TPF": out[c] = {m: [round(100 * x, 4) for x in (K[c][m] if m == "planner" else K[c][m]["parts"])] for m in ORDER}
(S / "what-money-buys.json").write_text(json.dumps(out, indent=1) + "\n", encoding="utf-8", newline="\n"); print({c: {m: round(sum(v), 1) for m, v in out[c].items()} for c in "TPF"})
