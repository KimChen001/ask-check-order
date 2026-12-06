"""Dump per-scenario total cost (val-00000..00099, in order) and failure indices for some methods of an ia_eval runs
file, in the orcd-totals format that ia_import_rows.py reads, plus each method's overall summary.

usage: python ia_dump_totals.py outputs/eval-runs-val-XXXX.json warm4b [more tags] > out.json
"""
from __future__ import annotations

import json
import sys


def main():
    ev = json.load(open(sys.argv[1], encoding="utf-8"))
    ids = [f"val-{i:05d}" for i in range(100)]
    out = {"source": sys.argv[1], "methods": {}, "summary": {}}
    for m in sys.argv[2:]:
        by = {r["scenario_id"]: r for r in ev["rows"] if r["method"] == m}
        missing = [i for i in ids if i not in by]
        if missing:
            raise SystemExit(f"{m}: {len(missing)} of val 0..99 missing, e.g. {missing[:3]}")
        out["methods"][m] = {"total_cost": [round(by[i]["total_cost"], 6) for i in ids],
                             "failed": [k for k, i in enumerate(ids) if by[i]["failure"] is not None]}
        out["summary"][m] = ev["summary"]["overall"].get(m)
    print(json.dumps(out, separators=(",", ":")))


if __name__ == "__main__":
    main()
