#!/bin/bash -l
# Format-only cold start (design 5.4; the owner's 12/03 main comparison starts from this model): 2,000 random-legal
# trajectories on train-00000..00999, one epoch of LoRA SFT on Qwen3-4B-Instruct-2507, merge, then the merged model on
# val-00000..00099 in agent mode with the same settings as pre4b (greedy, hermes parser). Development evidence only.
# Needs the train tables (job_tables.sbatch); submit with --dependency=afterany:<tables job>.
#SBATCH -J ia-warm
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
# v2 (owner 12/03, spec S12): IA_VERSION=v2 sbatch ... uses orcd/data-v2 (built by job_v2data.sbatch, with random
# previews in the cold-start data) and writes Qwen3-4B-ia-warm-v2; tag warm4b-v2.
export IA_VERSION=${IA_VERSION:-v1}
if [ "$IA_VERSION" = v1 ]; then D=orcd/data; SFX=; TAUS='{"0.02": 0.01, "0.05": 0.0, "0.15": 0.3}'; TAGS=pre4b,warm4b
else D=orcd/data-$IA_VERSION; SFX=-$IA_VERSION; TAUS=$(cat $IA/outputs/b3-tau-$IA_VERSION.json 2>/dev/null || echo '{}'); TAGS=warm4b$SFX; fi
WARM=$SCR/models/Qwen3-4B-ia-warm$SFX
NAME=Qwen3-4B-ia-warm$SFX
cd "$IA"
echo "job $SLURM_JOB_ID on $(hostname) port $PORT version $IA_VERSION"; nvidia-smi --query-gpu=name,memory.total --format=csv

[ -s $D/warm.jsonl ] || $PY ia_warm_data.py --split train --first 0 --count 1000 --per-scenario 2 \
    --out $D/warm.jsonl || exit 1
[ -f $WARM/DONE ] || $PY ia_sft.py --model $BASE --data $D/warm.jsonl --out $WARM \
    --log outputs/sft-warm$SFX-$SLURM_JOB_ID.json || exit 1

$ENV/bin/vllm serve $WARM --served-model-name $NAME --host 127.0.0.1 --port $PORT \
    --gpu-memory-utilization 0.90 --enable-auto-tool-choice --tool-call-parser hermes --max-model-len 32768 \
    > "$L/vllm-warm-$SLURM_JOB_ID.log" 2>&1 &
VPID=$!
t0=$(date +%s)
until curl -sf "http://127.0.0.1:$PORT/v1/models" | grep -q $NAME; do
  sleep 5
  kill -0 $VPID 2>/dev/null || { echo "vllm exited"; tail -40 "$L/vllm-warm-$SLURM_JOB_ID.log"; exit 1; }
  [ $(( $(date +%s) - t0 )) -lt 2400 ] || { echo "vllm not ready after 40 min"; exit 1; }
done
echo "vllm ready after $(( $(date +%s) - t0 )) s"
$ENV/bin/python ia_run_llm.py --split val --first 0 --count 100 --model $NAME \
    --base-url http://127.0.0.1:$PORT/v1 --tag warm4b$SFX --mode agent --workers 32 --max-tokens 2048 --temperature 0 \
    > "$L/run-warm4b$SFX-$SLURM_JOB_ID.log" 2>&1
echo "warm4b$SFX: $(ls runs/warm4b$SFX | wc -l) runs"
kill $VPID 2>/dev/null; wait $VPID 2>/dev/null
$PY ia_eval.py runs --split val --tags $TAGS --taus "$TAUS" > "$L/eval-warm$SFX-$SLURM_JOB_ID.txt" 2>&1
echo "done $(date)"
