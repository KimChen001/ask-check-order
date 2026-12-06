#!/bin/bash -l
# Pre-training gap (design sections 30/31): prompted Qwen3-4B-Instruct-2507 and Qwen3.6-27B on validation scenarios
# val-00000..00099, agent mode (all four tools), B2 mode (preview + place only) and B1 mode (no tools, the model writes
# the quantities). Development evidence only.
# Conventions from the 11/08 smoke (mom/smoke.sbatch): env binaries called directly, CUDA 13 module, FlashInfer
# sampler off, triton GDN prefill for Qwen3.6, job-specific port, offline weights.
#SBATCH -J ia-gap
#SBATCH -p mit_preemptable,mit_normal_gpu
#SBATCH --gres=gpu:h200:1
#SBATCH -c 16
#SBATCH --mem=160G
#SBATCH -t 06:00:00
#SBATCH --requeue
#SBATCH -o /orcd/pool/007/zhixin/ia/logs/%x-%j.out
set -u
POOL=/orcd/pool/007/zhixin
SCR=/orcd/scratch/orcd/012/zhixin
IA=$POOL/ia/research/interaction-agent
ENV=$POOL/mom/env
L=$POOL/ia/logs
export OPENBLAS_NUM_THREADS=1
export HF_HUB_OFFLINE=1
module load cuda/13.0.1
export CUDA_HOME=$(dirname $(dirname $(which nvcc)))
export PATH=$ENV/bin:$CUDA_HOME/bin:$PATH
export VLLM_USE_FLASHINFER_SAMPLER=0
PORT=$((20000 + SLURM_JOB_ID % 20000))
ss -ltn | grep -q ":$PORT " && { echo "port $PORT busy"; exit 1; }
N=${N:-100}
# v2 (12/04): IA_VERSION=v2 sbatch ... runs the same methods on the v2 validation scenarios with tags ending in -v2
# (runs/ is shared by all versions), and adds design B1 (b1 mode: one call, no tools, the model writes the quantities;
# ia_b1.py). Unset means v1 with the original tags.
export IA_VERSION=${IA_VERSION:-v1}
if [ "$IA_VERSION" = v1 ]; then SFX=; TAUS=; else SFX=-$IA_VERSION; TAUS=$(cat $IA/outputs/b3-tau-$IA_VERSION.json 2>/dev/null || echo '{}'); fi
cd "$IA"
echo "job $SLURM_JOB_ID on $(hostname) port $PORT"; nvidia-smi --query-gpu=name,memory.total --format=csv

serve () {   # $1 model dir, $2 served name, extra vLLM args...
  local dir=$1 name=$2; shift 2
  $ENV/bin/vllm serve "$dir" --served-model-name "$name" --host 127.0.0.1 --port $PORT --gpu-memory-utilization 0.90 \
      --enable-auto-tool-choice "$@" > "$L/vllm-$name-$SLURM_JOB_ID.log" 2>&1 &
  VPID=$!
  local t0=$(date +%s)
  until curl -sf "http://127.0.0.1:$PORT/v1/models" | grep -q "$name"; do
    sleep 5
    kill -0 $VPID 2>/dev/null || { echo "vllm $name exited"; tail -40 "$L/vllm-$name-$SLURM_JOB_ID.log"; return 1; }
    [ $(( $(date +%s) - t0 )) -lt 2400 ] || { echo "vllm $name not ready after 40 min"; return 1; }
  done
  echo "vllm $name ready after $(( $(date +%s) - t0 )) s"
}
stop () { kill $VPID 2>/dev/null; wait $VPID 2>/dev/null; sleep 10; }
run () {  # tag mode model extra-args...
  local tag=$1 mode=$2 model=$3; shift 3
  $ENV/bin/python ia_run_llm.py --split val --first 0 --count $N --model "$model" --base-url http://127.0.0.1:$PORT/v1 \
      --tag "$tag" --mode "$mode" "$@" > "$L/run-$tag-$SLURM_JOB_ID.log" 2>&1
  echo "$tag: $(ls runs/$tag | wc -l) runs"
}

# 4B: non-thinking instruct model, greedy
if serve "$SCR/models/Qwen3-4B-Instruct-2507" Qwen3-4B-Instruct-2507 --tool-call-parser hermes --max-model-len 32768; then
  run pre4b$SFX agent Qwen3-4B-Instruct-2507 --workers 32 --max-tokens 2048 --temperature 0
  run b2-4b$SFX b2 Qwen3-4B-Instruct-2507 --workers 32 --max-tokens 2048 --temperature 0
  run b1-4b$SFX b1 Qwen3-4B-Instruct-2507 --workers 32 --max-tokens 4096 --temperature 0
  stop
fi
# 27B: thinking on, the model's thinking-mode sampling, reasoning sent back between tool turns
if serve "$SCR/models/Qwen3.6-27B" Qwen3.6-27B --max-model-len 65536 --reasoning-parser qwen3 --tool-call-parser qwen3_coder \
      --language-model-only --gdn-prefill-backend triton; then
  run pre27b$SFX agent Qwen3.6-27B --workers 24 --max-tokens 16000 --temperature 0.6 --top-p 0.95 --send-reasoning
  run b2-27b$SFX b2 Qwen3.6-27B --workers 24 --max-tokens 16000 --temperature 0.6 --top-p 0.95 --send-reasoning
  run b1-27b$SFX b1 Qwen3.6-27B --workers 24 --max-tokens 16000 --temperature 0.6 --top-p 0.95
  stop
fi
TAGS=pre4b$SFX,b2-4b$SFX,b1-4b$SFX,pre27b$SFX,b2-27b$SFX,b1-27b$SFX
[ "$IA_VERSION" != v1 ] && TAGS=$TAGS,warm4b$SFX
if [ -n "$TAUS" ]; then
  $ENV/bin/python ia_eval.py runs --split val --tags $TAGS --taus "$TAUS" > "$L/eval-gap$SFX-$SLURM_JOB_ID.txt" 2>&1
else
  $ENV/bin/python ia_eval.py runs --split val --tags $TAGS > "$L/eval-gap$SFX-$SLURM_JOB_ID.txt" 2>&1
fi
echo "done $(date)"
