"""Data of Figure loss from the package's full-precision tables (decisions.csv, decisions_air_cargo.csv).   python make_loss_data.py TABLES_DIR"""
import csv, json, re, sys
from pathlib import Path
T = Path(sys.argv[1]); num = lambda s: [float(x) for x in re.findall(r"-?\d*\.?\d+(?:e-?\d+)?", s)]
read = lambda f: {r[0]: r for r in csv.reader(open(T / f, encoding="utf-8"))}
R, C = read("decisions.csv"), read("decisions_air_cargo.csv"); order = ["GPT-6.3 Astra", "GPT-6.2 Sol", "Claude Opus 5.6", "Claude Opus 5.5", "Claude Sonnet 5.5"]
rep = [{"label": m, "share": [round(100 * num(R[m][k])[0] / sum(num(R[m][j])[0] for j in (3, 4, 5, 6)), 4) for k in (3, 4, 5, 6)]} for m in order]
car = [{"label": m, "share": [round(100 * x, 4) for x in num(C[m][6])[:3]] + [round(100 * (1 - sum(num(C[m][6])[:3])), 4)]} for m in order if m in C]
out = {"note": "Share (percent) of a model's expected excess cost over the oracle by decision (Proposition prop:decomp), text condition: decisions.csv (1,000 main-test scenarios) and decisions_air_cargo.csv (500 test scenarios, uncapped cost) of the package.",
           "parts": ["questions and checks", "ordering too early", "wrong basis", "no order"], "domains": [{"label": "Replenishment", "models": rep}, {"label": "Air cargo", "models": car}]}
Path(__file__).with_name("loss-by-decision.json").write_text(json.dumps(out, indent=1) + "\n", encoding="utf-8", newline="\n")
for d in (rep, car): print(*[(m["label"], m["share"]) for m in d], sep="\n")
