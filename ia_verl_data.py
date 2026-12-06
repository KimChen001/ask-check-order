"""Parquet datasets for verl (one row per scenario; GRPO samples rollout.n trajectories per row).

    python ia_verl_data.py --split train --out orcd/data/train.parquet
    python ia_verl_data.py --split val --count 100 --out orcd/data/val100.parquet

Columns follow verl's RLHFDataset: data_source, prompt (chat messages), ability, reward_model, extra_info,
agent_name. The prompt is Episode's own system + user text, so the dataset and the environment cannot drift apart.
Only scenarios with a solve table are included.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from ia_common import SCEN, TABLES
from ia_env import Episode


def rows(split: str, first: int, count: int | None, preview: bool = True) -> list[dict]:
    out = []
    tabs = sorted((TABLES / split).glob("*.json"))
    tabs = tabs[first:] if count is None else tabs[first:first + count]
    for tp in tabs:
        scn = json.loads((SCEN / split / tp.name).read_text(encoding="utf-8"))
        tab = json.loads(tp.read_text(encoding="utf-8"))
        ep = Episode(scn, tab, preview=preview)
        out.append({
            "data_source": "ia_replenish",
            "prompt": [{"role": "system", "content": ep.system_prompt()}, {"role": "user", "content": ep.user_prompt()}],
            "ability": "interactive_replenishment",
            "reward_model": {"style": "rule", "ground_truth": ""},
            "extra_info": {"split": split, "scenario_id": scn["scenario_id"], "preview": preview,
                           "c_q": scn["costs"]["c_q"], "n_items": len(scn["items"]),
                           # v2 / s12: where ia_verl reads the scenario and table (v1 rows keep the default folders)
                           **({"scen_dir": SCEN.name, "tab_dir": TABLES.name} if SCEN.name != "scenarios" else {})},
            "agent_name": "ia_agent",
        })
    return out


if __name__ == "__main__":
    import pandas as pd
    ap = argparse.ArgumentParser()
    ap.add_argument("--split", required=True)
    ap.add_argument("--first", type=int, default=0)
    ap.add_argument("--count", type=int, default=None)
    ap.add_argument("--no-preview", action="store_true")
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    r = rows(a.split, a.first, a.count, preview=not a.no_preview)
    Path(a.out).parent.mkdir(parents=True, exist_ok=True)
    pd.DataFrame(r).to_parquet(a.out)
    print(f"{len(r)} rows -> {a.out}")
