"""Shared settings for the interaction-agent environment (design-zh.md).

Read-only reuse (design section 14): the exact-solve wrapper solve_exact and the test-window guard come from
../misread-or-miscalc/common.py, and the solver itself is ../interactive-optimization/saa.py, loaded by file path
through that module. Neither folder is modified. Files here are named ia_*.py so they never shadow the harness's
modules (common, scenarios, guards, ...) on sys.path.

Windows (design section 8). The harness's locked test windows are never read: M5 d_1758.., UCI 2011-06-11...
This project splits the harness's training window by time:
  train       M5, protection interval ends on or before d_1211 (2014-05-23); decision days from d_848
  val         M5, protection interval within d_1212 .. d_1393 (2014-05-24 .. 2014-11-21)
  test-*      M5, protection interval within d_1394 .. d_1757; generated once after the freeze (refused before)
  uci-test    UCI, transfer test; generated once after the freeze (refused before)
"""

from __future__ import annotations

import os

os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")

import hashlib
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
MOM = HERE.parent / "misread-or-miscalc"
if str(MOM) not in sys.path:
    sys.path.append(str(MOM))          # appended, so this folder's own modules win any name clash

import common as mom                    # noqa: E402  (harness common.py: saa, solve_exact, guards; read only)

saa = mom.saa
solve_exact = mom.solve_exact
TestWindowLocked = mom.TestWindowLocked

CACHE = HERE / "cache"
# Environment version (owner 12/03, writing-session spec S12). IA_VERSION picks the scenario and table folders, the
# generator settings (ia_gen.params_for) and the M5 pool (ia_gen.get_data); unset means v1, so v1 runs are unchanged.
#   v1   scenarios/, tables/: GenParams() and the 140-series FOODS pool
#   s12  scenarios-s12/ on the v1 tables: v1 bases (same seeds) under the S12 settings; environment check only
#   v2   scenarios-v2/, tables-v2/: S12 settings on the widened pool (<= 20% zero-sales days), split by item
VERSION = os.environ.get("IA_VERSION", "v1")
VERSION_DIRS = {"v1": ("scenarios", "tables"), "s12": ("scenarios-s12", "tables"), "v2": ("scenarios-v2", "tables-v2")}
SCEN = HERE / VERSION_DIRS[VERSION][0]
TABLES = HERE / VERSION_DIRS[VERSION][1]
RUNS = HERE / "runs"
OUT = HERE / "outputs"

# ---- M5 windows for this project (d_<k>, 1-based)
M5_LAST_READ = 1757                 # last day ever read; d_1758.. is the harness's locked test window
SEL_FIRST, SEL_LAST = 848, 1211     # item pool: last 52 weeks of this project's training period
TRAIN_LAST = 1211
VAL_FIRST, VAL_LAST = 1212, 1393
TEST_FIRST, TEST_LAST = 1394, 1757
HISTORY_DAYS = 90
REVIEW = saa.REVIEW_DAYS            # 7
N_SAMPLES = saa.N_SAMPLES           # 200
N_HELDOUT = saa.N_HELDOUT           # 20,000
ANNUAL_HOLDING = saa.ANNUAL_HOLDING  # 0.25
PI_OVER_H = saa.PI_OVER_H           # 5

MASTER_SEED = 20261202


class FrozenSplitRefused(TestWindowLocked):
    """Raised when code asks for a test split (or the test phrase bank) before the freeze."""


TEST_SPLITS_UNLOCKED = False        # set only by the frozen run plan; nothing before the freeze can unlock it


def decision_days(split: str, H: int) -> tuple[int, int]:
    """Decision day range for a split so that the protection interval t .. t + H - 1 lies inside it."""
    if split == "train":
        return SEL_FIRST, TRAIN_LAST - H + 1
    if split == "val":
        return VAL_FIRST, VAL_LAST - H + 1
    if split.startswith("test"):
        if not TEST_SPLITS_UNLOCKED:
            raise FrozenSplitRefused(f"split {split!r}: test scenarios are generated once, after the freeze")
        return TEST_FIRST, TEST_LAST - H + 1
    raise ValueError(f"unknown split {split!r}")


def guard_day(day: int) -> None:
    """This project never reads past d_1757 (the harness's locked window starts at d_1758)."""
    if day > M5_LAST_READ:
        raise TestWindowLocked(f"d_{day} is in the harness's locked test window (d_1758..)")
    if day > TEST_FIRST - 1 and not TEST_SPLITS_UNLOCKED:
        raise FrozenSplitRefused(f"d_{day} is in this project's test period (d_{TEST_FIRST}..d_{TEST_LAST}); "
                                 "it is read only after the freeze")


def code_version(files=("ia_common.py", "ia_m5pool.py", "ia_phrases.py", "ia_gen.py", "ia_table.py", "ia_exact.py",
                        "ia_env.py", "ia_policies.py")) -> dict:
    out = {}
    for name in files:
        p = HERE / name
        if p.exists():
            out[name] = hashlib.sha256(p.read_bytes()).hexdigest()[:12]
    out["saa.py"] = hashlib.sha256((mom.PROTO / "saa.py").read_bytes()).hexdigest()[:12]
    return out
