"""Fingerprint of scenarios and tables, to check that two machines hold the same environment data (12/05).

    IA_VERSION=v2 python ia_fingerprint.py --split val --first 0 --count 100

Scenario files are hashed as bytes. Tables are hashed on their content without timings: bases, q, spend, cut, and
C, Z0, own_cost rounded to 9 significant digits (held-out costs can differ in the last bits between BLAS builds).
Prints one line per block of 25 and one overall line.
"""

from __future__ import annotations

import os

os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")

import argparse
import hashlib
import json

from ia_common import SCEN, TABLES, VERSION


def _round(x):
    if isinstance(x, list):
        return [_round(v) for v in x]
    if isinstance(x, float):
        return float(f"{x:.9g}")
    return x


def table_digest(path) -> str:
    t = json.loads(path.read_text(encoding="utf-8"))
    keep = {k: _round(t[k]) for k in ("bases", "q", "spend", "cut", "C", "Z0", "own_cost")}
    return hashlib.sha256(json.dumps(keep, sort_keys=True).encode()).hexdigest()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--split", default="val")
    ap.add_argument("--first", type=int, default=0)
    ap.add_argument("--count", type=int, default=100)
    ap.add_argument("--detail", type=int, default=0, help="also print per-part digests for the first N scenarios")
    a = ap.parse_args()
    allh = hashlib.sha256()
    block = hashlib.sha256()
    parts = {"scn_bytes": hashlib.sha256(), "scn_content": hashlib.sha256(), "table": hashlib.sha256()}
    for n, i in enumerate(range(a.first, a.first + a.count), 1):
        sid = f"{a.split}-{i:05d}"
        raw = (SCEN / a.split / f"{sid}.json").read_bytes()
        s = hashlib.sha256(raw).hexdigest()
        scn = json.loads(raw)
        cv = scn.pop("code_version", None)
        sc = hashlib.sha256(json.dumps(_round(scn), sort_keys=True).encode()).hexdigest()
        t = table_digest(TABLES / a.split / f"{sid}.json")
        for h in (allh, block):
            h.update(f"{sid} {s} {t}\n".encode())
        parts["scn_bytes"].update(s.encode())
        parts["scn_content"].update(sc.encode())
        parts["table"].update(t.encode())
        if n <= a.detail:
            keys = {k: hashlib.sha256(json.dumps(_round(v), sort_keys=True).encode()).hexdigest()[:6]
                    for k, v in sorted(scn.items())}
            print(sid, "content", sc[:12], "table", t[:12], "code_version", cv, "keys", keys)
        if n % 25 == 0:
            print(f"{VERSION} {a.split} up to {sid}: {block.hexdigest()[:16]}")
            block = hashlib.sha256()
    print(f"{VERSION} {a.split} {a.first}..{a.first + a.count - 1} all: {allh.hexdigest()[:16]}",
          {k: h.hexdigest()[:16] for k, h in parts.items()})


if __name__ == "__main__":
    main()
