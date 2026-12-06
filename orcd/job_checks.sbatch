#!/bin/bash -l
# Environment checks on v2 (panel items 1 and 2, 12/04), CPU only, validation split = development evidence:
#   table invariants; exhaustive policy-tree check of B5 (n <= 4); Monte Carlo against the generator (first 4 scenarios,
#   20,000 draws, as for v1); leak check (6,000 claims); reference rows under psi {0, 0.25, 0.5} and prices x{0.5, 2}.
#   IA_VERSION=v2 sbatch orcd/job_checks.sbatch
#SBATCH -J ia-checks
#SBATCH -p mit_normal
#SBATCH -c 8
#SBATCH --mem=64G
#SBATCH -t 04:00:00
#SBATCH -o /orcd/pool/007/zhixin/ia/logs/%x-%j.out
set -u
POOL=/orcd/pool/007/zhixin
IA=$POOL/ia/research/interaction-agent
export OPENBLAS_NUM_THREADS=1
export IA_VERSION=${IA_VERSION:-v2}
# 12/04: neither ORCD environment has scikit-learn (the first submission failed on that), so the leak checks run on
# the local machine (ia_checks.py leak / leakfull); everything here needs only numpy and scipy.
PY=""
for cand in $POOL/ia/verl-venv/bin/python $POOL/mom/env/bin/python; do
  if $cand -c "import numpy, scipy" 2>/dev/null; then PY=$cand; break; fi
done
[ -z "$PY" ] && { echo "no python with numpy and scipy"; exit 1; }
cd "$IA"
echo "IA_VERSION=$IA_VERSION job $SLURM_JOB_ID on $(hostname) python $PY $(date)"
echo "== table";  $PY ia_checks.py table --split val | tail -2
echo "== oracle"; $PY ia_checks.py oracle --split val | tail -1
echo "== mc";     $PY ia_checks.py mc --split val --max 4 --draws 20000 | tail -5
if $PY -c "import sklearn" 2>/dev/null; then echo "== leak"; $PY ia_checks.py leak --count 6000 | tail -14; fi
echo "== sens";   $PY ia_sens.py --split val
echo "done $(date)"
