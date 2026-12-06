"""M5 item pool for this project, re-selected on d_848 .. d_1211 (design section 4.1).

    python ia_m5pool.py          # build cache/ia_m5_pool_dev.npz/.json once and print the pool

Copied from ../misread-or-miscalc/m5data.py (build, M5) and changed in three places:
  - selection period d_848 .. d_1211 (the last 52 weeks of this project's training period), not d_1394 .. d_1757,
    which is this project's test period;
  - only days d_1 .. d_1393 are parsed (training + validation). The test period d_1394 .. d_1757 is read once, after
    the freeze, into a separate cache; the harness's locked window d_1758.. is never read;
  - price weeks are kept only when every day of the week is on or before d_1393.
The pool rules are the harness's (WINDOWS.md): 10 stores, FOODS_1..3, sales on all but at most 3 open days of the
selection period, top 20 per store by units, the six prototype demo items excluded.
The raw CSVs are untrusted data: hashed against SOURCE.json, then parsed as numbers.

Widened pool (v2, owner 12/03, writing-session spec): every department, sales on at least 80% of the open days of
the selection period (zero-sales days <= 20%), no per-store cap, the same six items excluded; cache ia_m5_pool_v2.
Items are split by item id (the same item in every store goes one way): about 20% are test items, used only by the
main test after the freeze, so the main test is on items never seen in training or validation. The split is a hash
of the item id, fixed before any scenario is drawn.
    python ia_m5pool.py --widened
"""

from __future__ import annotations

import os

os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")

import argparse
import csv
import hashlib
import json
import sys

import numpy as np

from ia_common import CACHE, HISTORY_DAYS, SEL_FIRST, SEL_LAST, VAL_LAST, guard_day, mom

M5_DIR = mom.M5_DIR
STORES, DEPTS, EXCLUDED, POOL_PER_STORE = mom.STORES, mom.DEPTS, mom.EXCLUDED, mom.POOL_PER_STORE
MAX_ZERO_DAYS = 3
LAST_DAY = VAL_LAST          # d_1393
STEM = "ia_m5_pool_dev"
STEM_V2 = "ia_m5_pool_v2"
MAX_ZERO_FRAC_V2 = 0.20
TEST_ITEM_SHARE = 0.20


def item_role(item: str) -> str:
    """v2 item split: 'test' for about 20% of item ids (hash, fixed), else 'train'."""
    u = int(hashlib.sha256(f"ia-v2-item-split|{item}".encode()).hexdigest()[:8], 16) / 2**32
    return "test" if u < TEST_ITEM_SHARE else "train"


def _sha256(path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def _calendar():
    with open(M5_DIR / "calendar.csv", newline="", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    return {int(r["d"][2:]): (r["date"], int(r["wm_yr_wk"])) for r in rows}


def build(widened: bool = False) -> dict:
    stem = STEM_V2 if widened else STEM
    for p in (CACHE / f"{stem}.npz", CACHE / f"{stem}.json"):
        if p.exists():
            raise SystemExit(f"{p} exists; caches are never overwritten")
    guard_day(LAST_DAY)
    import pandas as pd

    src = json.loads((M5_DIR / "SOURCE.json").read_text(encoding="utf-8"))
    for name, meta in src["files"].items():
        if _sha256(M5_DIR / name) != meta["sha256"]:
            raise RuntimeError(f"{name}: sha256 differs from SOURCE.json")
    cal_all = _calendar()
    days = list(range(1, LAST_DAY + 1))
    cal = {d: cal_all[d] for d in days}
    # the last price week kept: every day of it on or before LAST_DAY
    week_days: dict[int, list[int]] = {}
    for d, (_, wk) in cal_all.items():
        week_days.setdefault(wk, []).append(d)
    max_week = max(wk for wk, ds in week_days.items() if max(ds) <= LAST_DAY)
    del cal_all
    cols = ["item_id", "dept_id", "store_id"] + [f"d_{d}" for d in days]
    df = pd.read_csv(M5_DIR / "sales_train_evaluation.csv", usecols=cols,
                     dtype={**{c: "string" for c in cols[:3]}, **{f"d_{d}": "int32" for d in days}})
    X = df[[f"d_{d}" for d in days]].to_numpy(dtype=np.int32)
    store, dept, item = df["store_id"].to_numpy(str), df["dept_id"].to_numpy(str), df["item_id"].to_numpy(str)
    del df
    s0, s1 = SEL_FIRST - 1, SEL_LAST
    sel = X[:, s0:s1]
    christmas = np.array([cal[d][0].endswith("-12-25") for d in range(SEL_FIRST, SEL_LAST + 1)])
    pool, report = [], {}
    for st in STORES:
        in_store = store == st
        open_days = (sel[in_store].sum(axis=0) > 0) & ~christmas
        foods = in_store & (True if widened else np.isin(dept, DEPTS))
        idx = np.flatnonzero(foods)
        zero_days = (sel[idx][:, open_days] == 0).sum(axis=1)
        max_zero = int(MAX_ZERO_FRAC_V2 * open_days.sum()) if widened else MAX_ZERO_DAYS
        elig = idx[zero_days <= max_zero]
        elig = np.array([k for k in elig if (st, item[k]) not in EXCLUDED], dtype=int)
        units = sel[elig].sum(axis=1)
        order = sorted(range(len(elig)), key=lambda j: (-int(units[j]), item[elig[j]]))
        order = order if widened else order[:POOL_PER_STORE]
        for rank, j in enumerate(order, 1):
            k = elig[j]
            pool.append({"store": st, "item": item[k], "dept": dept[k], "units_sel": int(units[j]), "rank": rank, "row": int(k),
                         **({"role": item_role(item[k])} if widened else {})})
        report[st] = {"open_days": int(open_days.sum()), "foods_items": int(foods.sum()), "eligible": int(len(elig)),
                      "taken": len(order), "max_zero_days": max_zero}
    series = np.stack([X[p["row"]] for p in pool]).astype(np.int32)
    del X
    wanted = {(p["store"], p["item"]) for p in pool}
    prices: dict[str, dict[int, float]] = {}
    for chunk in pd.read_csv(M5_DIR / "sell_prices.csv", chunksize=1_000_000,
                             dtype={"store_id": "string", "item_id": "string", "wm_yr_wk": "int32", "sell_price": "float64"}):
        chunk = chunk[(chunk["wm_yr_wk"] <= max_week) & (True if widened else chunk["item_id"].str.startswith("FOODS"))]
        for st, it, wk, pr in zip(chunk["store_id"], chunk["item_id"], chunk["wm_yr_wk"], chunk["sell_price"]):
            if (st, it) in wanted:
                prices.setdefault(f"{st}|{it}", {})[int(wk)] = float(pr)
    meta = {"note": "Interaction-agent M5 pool (design-zh.md 4.1); owner's local M5 copy; local research use only."
                    + (" Widened v2 pool: zero-sales days <= 20% of open days, all departments, split by item id."
                       if widened else ""),
            "days": [1, LAST_DAY], "selection_days": [SEL_FIRST, SEL_LAST], "max_price_week": int(max_week),
            "pool": [{k: v for k, v in p.items() if k != "row"} for p in pool], "stores": report,
            "calendar": {str(d): cal[d] for d in days}, "prices": prices,
            "source_sha256": {n: m["sha256"] for n, m in src["files"].items()}}
    CACHE.mkdir(parents=True, exist_ok=True)
    with open(CACHE / f"{stem}.npz", "xb") as f:
        np.savez_compressed(f, series=series)
    with open(CACHE / f"{stem}.json", "x", encoding="utf-8") as f:
        json.dump(meta, f)
    return meta


class M5Pool:
    """Read access to the pool; every day read is checked (never past d_1393 before the freeze)."""
    name = "m5"
    currency = "USD"

    def __init__(self, widened: bool = False):
        self.widened = widened
        stem = STEM_V2 if widened else STEM
        if not (CACHE / f"{stem}.json").exists():
            build(widened)
        self.meta = json.loads((CACHE / f"{stem}.json").read_text(encoding="utf-8"))
        self.series = np.load(CACHE / f"{stem}.npz")["series"]
        assert self.series.shape[1] == self.meta["days"][1], "cache holds days past its stated range"
        self.pool = self.meta["pool"]
        self.stores = sorted({p["store"] for p in self.pool})
        self._row = {(p["store"], p["item"]): k for k, p in enumerate(self.pool)}
        self.cal = {int(d): (v[0], int(v[1])) for d, v in self.meta["calendar"].items()}

    def items_in(self, store: str, split: str | None = None) -> list[str]:
        """The store's pool items. Widened pool: test splits draw only test items, every other split only train items."""
        if not self.widened:
            return [p["item"] for p in self.pool if p["store"] == store]
        role = "test" if (split or "").startswith("test") else "train"
        return [p["item"] for p in self.pool if p["store"] == store and p["role"] == role]

    def sales(self, store: str, item: str, first: int, last: int) -> np.ndarray:
        guard_day(last)
        if first < 1 or last > self.meta["days"][1]:
            raise ValueError(f"d_{first}..d_{last} is outside the cache")
        k = self._row[(store, item)]
        return self.series[k, first - 1:last].astype(float)

    def date(self, day: int) -> str:
        guard_day(day)
        return self.cal[day][0]

    def history(self, store: str, item: str, t: int) -> np.ndarray:
        return self.sales(store, item, t - HISTORY_DAYS, t - 1)

    def realized(self, store: str, item: str, t: int, H: int) -> np.ndarray:
        return self.sales(store, item, t, t + H - 1)

    def price(self, store: str, item: str, t: int) -> float | None:
        """Shelf price of the Walmart week of day t - 1, else the latest earlier week with a price (harness rule)."""
        day = t - 1
        guard_day(day)
        week = self.cal[day][1]
        weeks = self.meta["prices"].get(f"{store}|{item}", {})
        known = sorted(int(w) for w in weeks if int(w) <= week)
        return weeks[str(known[-1])] if known else None


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--widened", action="store_true")
    a = ap.parse_args()
    stem = STEM_V2 if a.widened else STEM
    if (CACHE / f"{stem}.json").exists():
        sys.exit(f"cache/{stem}.json exists; caches are never overwritten")
    meta = build(a.widened)
    print(f"days d_1..d_{meta['days'][1]}; selection d_{SEL_FIRST}..d_{SEL_LAST}; pool {len(meta['pool'])} store-items; "
          f"price weeks <= {meta['max_price_week']}")
    for st, r in meta["stores"].items():
        print(f"  {st}: open {r['open_days']} days; items {r['foods_items']}, eligible {r['eligible']}, taken {r['taken']}")
    if a.widened:
        roles = {}
        for p in meta["pool"]:
            roles.setdefault(p["role"], set()).add(p["item"])
        print("  items by role:", {k: len(v) for k, v in roles.items()},
              "series by role:", {k: sum(p["role"] == k for p in meta["pool"]) for k in roles})
