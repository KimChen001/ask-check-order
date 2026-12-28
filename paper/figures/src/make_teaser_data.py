"""Adds to teaser-test-main.json what Figure 1(b) draws: each method's spending on answers not worth their price when bought, in the three runs (text, + odds, + costs), from split.json (panel-30-2026-12-27/analysis, e4ea6356 notes)."""
import json
from pathlib import Path
NOTES = Path(r"C:\Users\chinc\AppData\Roaming\Claude\side-session-notes\local_e4ea6356-11f9-4105-a494-e2a678c3eb5a")
S = Path(__file__).resolve().parent; D = json.loads((S / "teaser-test-main.json").read_text(encoding="utf-8")); A = json.load(open(NOTES / "panel-30-2026-12-27/analysis/split.json", encoding="utf-8")); T = {c: A[f"replenishment|{c}"] for c in "TPF"}
D["not_worth"] = [{"label": n, "group": g, **{c: (T[c][m][2] if m == "planner" else T[c][m]["parts"][2]) for c in "TPF"}} for n, m, g in [("Exact planner", "planner", 0)] + [(b["label"], b["label"], b["group"]) for b in D["bought"] if b["group"] > 0]]
D["not_worth_source"] = "main test: mean spending per request on questions and checks whose answer is worth less than its price at the moment it is bought (classes a and b), share of the best order's cost; T text, P + odds, F + costs; split_read.py, 12/27"
(S / "teaser-test-main.json").write_text(json.dumps(D, indent=1, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n"); print([(r["label"], *(round(100 * r[c], 2) for c in "TPF")) for r in D["not_worth"]])
