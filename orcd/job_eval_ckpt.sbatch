#!/bin/bash -l
# Evaluate one GRPO checkpoint outside verl (12/04): serve the cold-start model with the checkpoint's LoRA adapter in
# vLLM and run the same agent harness as the cold-start evaluation (ia_run_llm.py agent mode, greedy, hermes parser),
# then ia_eval.py runs. Use: a consistency check that this harness reproduces verl's in-training validation for the
# same checkpoint, and later (after the freeze) the test runs. Validation numbers are development evidence; the
# locked test windows are never touched here (ia_run_llm.py has no test split).
#   IA_VERSION=v2 RUN=rl4b-v2-s1 STEP=20 sbatch --exclude=node4500 orcd/job_eval_ckpt.sbatch
#   optional: SPLIT=val FIRST=0 COUNT=100 NOPREVIEW=1 (ablation runs)
#SBATCH -J ia-evalckpt
#SBATCH -p mit_normal_gpu,mit_preemptable
#SBATCH --gres=gpu:1
#SBATCH -c 16
#SBATCH --mem=96G
#SBATCH -t 02:00:00
#SBATCH --requeue
#SBATCH -o /orcd/pool/007/zhixin/ia/logs/%x-%j.out
set -u
POOL=/orcd/pool/007/zhixin
SCR=/orcd/scratch/orcd/012/zhixin
IA=$POOL/ia/research/interaction-agent
ENV=$POOL/mom/env
PY=$POOL/ia/verl-venv/bin/python        # pandas lives in the verl venv
L=$POOL/ia/logs
export OPENBLAS_NUM_THREADS=1
export HF_HUB_OFFLINE=1
module load cuda/13.0.1
export CUDA_HOME=$(dirname $(dirname $(which nvcc)))
export PATH=$ENV/bin:$CUDA_HOME/bin:$PATH
export VLLM_USE_FLASHINFER_SAMPLER=0
export IA_VERSION=${IA_VERSION:-v2}
if [ "$IA_VERSION" = v1 ]; then SFX=; TAUS='{"0.02": 0.01, "0.05": 0.0, "0.15": 0.3}'
else SFX=-$IA_VERSION; TAUS=$(cat $IA/outputs/b3-tau-$IA_VERSION.json 2>/dev/null || echo '{}'); fi
RUN=${RUN:?set RUN, e.g. rl4b-v2-s1}
STEP=${STEP:?set STEP, e.g. 20}
SPLIT=${SPLIT:-val}; FIRST=${FIRST:-0}; COUNT=${COUNT:-100}
MODE=agent; [ "${NOPREVIEW:-0}" = 1 ] && MODE=agent-nopreview
BASE=$SCR/models/Qwen3-4B-ia-warm$SFX
CK=$SCR/ia-ckpt/$RUN/global_step_$STEP
AD=$(dirname "$(find "$CK" -name adapter_config.json 2>/dev/null | head -1)")
[ -f "$AD/adapter_config.json" ] || { echo "no LoRA adapter under $CK"; find "$CK" -maxdepth 3 | head -40; exit 1; }
RANK=$($PY -c "import json,sys; print(json.load(open(sys.argv[1]))['r'])" "$AD/adapter_config.json")
TAG=$RUN-step$STEP
PORT=$((20000 + SLURM_JOB_ID % 20000))
ss -ltn | grep -q ":$PORT " && { echo "port $PORT busy"; exit 1; }
cd "$IA"
echo "job $SLURM_JOB_ID on $(hostname) port $PORT version $IA_VERSION tag $TAG adapter $AD rank $RANK mode $MODE"
nvidia-smi --query-gpu=name,memory.total --format=csv
rm -rf "runs/$TAG"     # a requeued job starts its runs again
$ENV/bin/vllm serve $BASE --served-model-name base --host 127.0.0.1 --port $PORT \
    --enable-lora --max-lora-rank $RANK --lora-modules "$TAG=$AD" \
    --gpu-memory-utilization 0.90 --enable-auto-tool-choice --tool-call-parser hermes --max-model-len 32768 \
    > "$L/vllm-evalckpt-$SLURM_JOB_ID.log" 2>&1 &
VPID=$!
t0=$(date +%s)
until curl -sf "http://127.0.0.1:$PORT/v1/models" | grep -q "$TAG"; do
  sleep 5
  kill -0 $VPID 2>/dev/null || { echo "vllm exited"; tail -40 "$L/vllm-evalckpt-$SLURM_JOB_ID.log"; exit 1; }
  [ $(( $(date +%s) - t0 )) -lt 2400 ] || { echo "vllm not ready after 40 min"; exit 1; }
done
echo "vllm ready after $(( $(date +%s) - t0 )) s"
$ENV/bin/python ia_run_llm.py --split $SPLIT --first $FIRST --count $COUNT --model $TAG \
    --base-url http://127.0.0.1:$PORT/v1 --tag $TAG --mode $MODE --workers 32 --max-tokens 2048 --temperature 0 \
    > "$L/run-$TAG-$SLURM_JOB_ID.log" 2>&1
echo "$TAG: $(ls runs/$TAG | wc -l) runs"
kill $VPID 2>/dev/null; wait $VPID 2>/dev/null
$PY ia_eval.py runs --split $SPLIT --tags warm4b$SFX,$TAG --taus "$TAUS" > "$L/eval-$TAG-$SLURM_JOB_ID.txt" 2>&1
tail -25 "$L/eval-$TAG-$SLURM_JOB_ID.txt"
echo "done $(date)"
