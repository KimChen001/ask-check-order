"""Generate scenario files that do not exist yet (no tables).

    python ia_gen_missing.py --split val --first 0 --count 500
"""

from __future__ import annotations

import os

os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")

import argparse

from ia_gen import generate, get_data, scenario_path, write_scenario

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--split", required=True, choices=["train", "val"])
    ap.add_argument("--first", type=int, default=0)
    ap.add_argument("--count", type=int, default=10)
    a = ap.parse_args()
    data = get_data("m5")
    made = 0
    for i in range(a.first, a.first + a.count):
        sid = f"{a.split}-{i:05d}"
        if not scenario_path(a.split, sid).exists():
            write_scenario(generate(data, a.split, i))
            made += 1
    print(f"{made} scenarios written")
