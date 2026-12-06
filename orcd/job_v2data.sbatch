#!/bin/bash -l
# v2 environment data (owner 12/03, writing-session spec S12), CPU only. IA_VERSION=v2: S12 prices and overspend
# charge, widened M5 pool (zero-sales days <= 20% of open days in d_848..d_1211, all departments), split by item id
# (test items are used only by the main test after the freeze). Builds the pool cache, val 0-499 and train 0-3999
# scenarios and tables (scenarios-v2/, tables-v2/), the reference rules (chosen on train), B3's tau, the val
# baselines, the cold-start data (random legal policy with random previews, review I8) and the verl parquet files
# (orcd/data-v2/). Validation numbers are development evidence. The test splits are not generated here.
#SBATCH -J ia-v2data
#SBATCH -p mit_normal
#SBATCH -c 32
#SBATCH --mem=128G
#SBATCH -t 06:00:00
#SBATCH -o /orcd/pool/007/zhixin/ia/logs/%x-%j.out
set -u
export OPENBLAS_NUM_THREADS=1
export IA_VERSION=v2
POOL=/orcd/pool/007/zhixin
IA=$POOL/ia/research/interaction-agent
PY=$POOL/ia/verl-venv/bin/python        # pandas lives in the verl venv
D=orcd/data-v2
cd "$IA"
echo "start $(date) on $(hostname)"
[ -f cache/ia_m5_pool_v2.json ] || $PY ia_m5pool.py --widened || exit 1
$PY ia_table.py --split val --first 0 --count 500 --workers 30 --log outputs/timing-v2-val-0-499.json | tail -1
$PY ia_table.py --split train --first 0 --count 4000 --workers 30 --highs-check 0.01 \
    --log outputs/timing-v2-train-0-3999.json | tail -1
$PY ia_checks.py table --split val | tail -2
$PY ia_checks.py table --split train | tail -2
$PY ia_rules.py choose --train-count 4000 --val-count 100
$PY ia_eval.py tune-b3 --split train | tail -3
mkdir -p $D
[ -s $D/warm.jsonl ] || $PY ia_warm_data.py --split train --first 0 --count 1000 --per-scenario 2 --out $D/warm.jsonl
[ -f $D/train.parquet ] || $PY ia_verl_data.py --split train --out $D/train.parquet
[ -f $D/val100.parquet ] || $PY ia_verl_data.py --split val --count 100 --out $D/val100.parquet
[ -f $D/train-nopreview.parquet ] || $PY ia_verl_data.py --split train --no-preview --out $D/train-nopreview.parquet
[ -f $D/val100-nopreview.parquet ] || $PY ia_verl_data.py --split val --count 100 --no-preview --out $D/val100-nopreview.parquet
$PY - <<'PY'
import glob, hashlib, json
import numpy as np
s = np.load("cache/ia_m5_pool_v2.npz")["series"]
m = json.load(open("cache/ia_m5_pool_v2.json"))
roles = {}
for p in m["pool"]:
    roles.setdefault(p["role"], set()).add(p["item"])
print("pool v2 series", s.shape, "items by role", {k: len(v) for k, v in roles.items()},
      "series by role", {k: sum(p["role"] == k for p in m["pool"]) for k in roles},
      "fingerprint", hashlib.sha256(np.ascontiguousarray(s).tobytes()).hexdigest()[:16])
print("scenarios", {sp: len(glob.glob(f"scenarios-v2/{sp}/*.json")) for sp in ("train", "val")},
      "tables", {sp: len(glob.glob(f"tables-v2/{sp}/*.json")) for sp in ("train", "val")})
PY
$PY ia_eval.py baselines --split val > outputs/baselines-v2-val-orcd.txt 2>&1
tail -5 outputs/baselines-v2-val-orcd.txt
echo "done $(date)"
