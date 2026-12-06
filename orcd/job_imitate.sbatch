#!/bin/bash -l
# Ablation 2 (design section 9): SFT on the VOI oracle's (B5) trajectories, no RL. Same base model and the same SFT
# recipe as the format-only cold start (job_warm.sbatch: LoRA r32, one epoch, merge); only the trajectories differ:
# the deterministic oracle on all 4,000 training scenarios (train-00000..03999, the scenarios RL trains on), one
# trajectory each. Then the merged model on val-00000..00099 in agent mode with the same settings as pre4b / warm4b
# (greedy, hermes parser). Validation numbers are development evidence; the locked test windows are never touched.
#   sbatch --exclude=node4500 orcd/job_imitate.sbatch
#SBATCH -J ia-imit
#SBATCH -p mit_preemptable,mit_normal_gpu
#SBATCH --gres=gpu:h200:1
#SBATCH -c 16
#SBATCH --mem=160G
#SBATCH -t 04:00:00
#SBATCH --requeue
#SBATCH -o /orcd/pool/007/zhixin/ia/logs/%x-%j.out
set -u
POOL=/orcd/pool/007/zhixin
SCR=/orcd/scratch/orcd/012/zhixin
IA=$POOL/ia/research/interaction-agent
ENV=$POOL/mom/env
PY=$POOL/ia/verl-venv/bin/python        # peft and pandas live in the verl venv (on top of the vLLM env)
L=$POOL/ia/logs
export OPENBLAS_NUM_THREADS=1
export HF_HUB_OFFLINE=1
module load cuda/13.0.1
export CUDA_HOME=$(dirname $(dirname $(which nvcc)))
export PATH=$ENV/bin:$CUDA_HOME/bin:$PATH
export VLLM_USE_FLASHINFER_SAMPLER=0
PORT=$((20000 + SLURM_JOB_ID % 20000))
ss -ltn | grep -q ":$PORT " && { echo "port $PORT busy"; exit 1; }
BASE=$SCR/models/Qwen3-4B-Instruct-2507
IMIT=$SCR/models/Qwen3-4B-ia-imitate
cd "$IA"
echo "job $SLURM_JOB_ID on $(hostname) port $PORT"; nvidia-smi --query-gpu=name,memory.total --format=csv

[ -s orcd/data/imitate.jsonl ] || $PY ia_warm_data.py --policy oracle --split train --first 0 --count 4000 \
    --per-scenario 1 --out orcd/data/imitate.jsonl || exit 1
[ -f $IMIT/DONE ] || $PY ia_sft.py --model $BASE --data orcd/data/imitate.jsonl --out $IMIT \
    --log outputs/sft-imitate-$SLURM_JOB_ID.json || exit 1

$ENV/bin/vllm serve $IMIT --served-model-name Qwen3-4B-ia-imitate --host 127.0.0.1 --port $PORT \
    --gpu-memory-utilization 0.90 --enable-auto-tool-choice --tool-call-parser hermes --max-model-len 32768 \
    > "$L/vllm-imit-$SLURM_JOB_ID.log" 2>&1 &
VPID=$!
t0=$(date +%s)
until curl -sf "http://127.0.0.1:$PORT/v1/models" | grep -q Qwen3-4B-ia-imitate; do
  sleep 5
  kill -0 $VPID 2>/dev/null || { echo "vllm exited"; tail -40 "$L/vllm-imit-$SLURM_JOB_ID.log"; exit 1; }
  [ $(( $(date +%s) - t0 )) -lt 2400 ] || { echo "vllm not ready after 40 min"; exit 1; }
done
echo "vllm ready after $(( $(date +%s) - t0 )) s"
$ENV/bin/python ia_run_llm.py --split val --first 0 --count 100 --model Qwen3-4B-ia-imitate \
    --base-url http://127.0.0.1:$PORT/v1 --tag imit4b --mode agent --workers 32 --max-tokens 2048 --temperature 0 \
    > "$L/run-imit4b-$SLURM_JOB_ID.log" 2>&1
echo "imit4b: $(ls runs/imit4b | wc -l) runs"
kill $VPID 2>/dev/null; wait $VPID 2>/dev/null
$PY ia_eval.py runs --split val --tags warm4b,imit4b --taus '{"0.02": 0.01, "0.05": 0.0, "0.15": 0.3}' \
    > "$L/eval-imit-$SLURM_JOB_ID.txt" 2>&1
$PY ia_dump_totals.py "$(ls -t outputs/eval-runs-val-*.json | head -1)" imit4b > "$L/totals-imit-$SLURM_JOB_ID.json" 2>&1
echo "done $(date)"
