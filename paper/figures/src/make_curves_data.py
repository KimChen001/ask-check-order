"""worth-curves.json: the data of fig_curves.py (share of facts paid for by worth over price, and the AUC: among facts of the same kind at the same price, how often the one paid for is worth more), from curves.py and picks.py
(panel-30-2026-12-27/analysis, e4ea6356 notes)."""
import json
from pathlib import Path
NOTES = Path(r"C:\Users\chinc\AppData\Roaming\Claude\side-session-notes\local_e4ea6356-11f9-4105-a494-e2a678c3eb5a")
S = Path(__file__).resolve().parent; A = NOTES / "panel-30-2026-12-27/analysis"; C, P = [json.load(open(A / f, encoding="utf-8")) for f in ("worth-curves.json", "picks.json")]
out = {"bins": C["bins"], "note": "percent of the facts open at the opening message that a method ever pays for, by worth over price; auc: percent, pairs of facts of the same kind at the same price"}
for d in ("replenishment", "air cargo"): out[d] = {c: {"facts": C[d][c]["facts"], "paid": {m: v for m, v in C[d][c].items() if m != "facts"}, "auc": {m: round(100 * v["same kind and price"][0], 2) for m, v in P[f"{d}|{c}"].items()}} for c in "TPF"}
(S / "worth-curves.json").write_text(json.dumps(out, indent=1) + "\n", encoding="utf-8", newline="\n"); print({c: out["replenishment"][c]["auc"] for c in "TPF"})
