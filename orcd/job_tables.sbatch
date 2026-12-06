#!/bin/bash -l
# Solve tables on the CPU partition (design 4.7 / 5.5): val 0-499 (bundled scenarios) and train 0-3999 (generated
# here from the bundled M5 cache, same code and seeds), then B3's tau on the training split and the checks. No GPU.
#SBATCH -J ia-tables
#SBATCH -p mit_normal
#SBATCH -c 32
#SBATCH --mem=128G
#SBATCH -t 04:00:00
#SBATCH -o /orcd/pool/007/zhixin/ia/logs/%x-%j.out
set -u
POOL=/orcd/pool/007/zhixin
IA=$POOL/ia/research/interaction-agent
PY=$POOL/ia/verl-venv/bin/python        # pandas (cache rebuild if needed) lives in the verl venv
export OPENBLAS_NUM_THREADS=1
cd "$IA"
$PY ia_table.py --split val --first 100 --count 400 --workers 30 --log outputs/timing-val-100-499-orcd.json | tail -1
$PY ia_table.py --split train --first 0 --count 4000 --workers 30 --highs-check 0.01 --log outputs/timing-train-0-3999-orcd.json | tail -1
$PY ia_checks.py table --split val | tail -2
$PY ia_checks.py table --split train | tail -2
$PY ia_eval.py tune-b3 --split train
$PY ia_eval.py baselines --split val > outputs/baselines-val-orcd.txt 2>&1
$PY ia_voi_profile.py --split val > outputs/voi-profile-val-orcd.txt 2>&1
echo "done $(date)"
