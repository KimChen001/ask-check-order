#!/bin/bash -l
# Information-condition pilot (owner 12/05 "那就加两种信息条件吧"; ia_info.py): prompted Qwen3-4B-Instruct-2507 and
# Qwen3.6-27B on v2 val-00000..00099, agent mode, condition T (prompt unchanged) and F (plus the posteriors and the
# outcome table). Development evidence only. Same models, weights (bf16) and decoding settings as job_gap.sbatch, but
# on two L40S (the H200 queue starts ~Dec 10): the 4B on one GPU, the 27B split over both (tensor parallel). T and F
# share this setup. ia_run_llm.py skips scenarios already written, so a requeue resumes.
#SBATCH -J ia-info
#SBATCH -p mit_normal_gpu
#SBATCH --gres=gpu:l40s:2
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
export IA_VERSION=v2
module load cuda/13.0.1
export CUDA_HOME=$(dirname $(dirname $(which nvcc)))
export PATH=$ENV/bin:$CUDA_HOME/bin:$PATH
export VLLM_USE_FLASHINFER_SAMPLER=0
PORT=$((20000 + SLURM_JOB_ID % 20000))
ss -ltn | grep -q ":$PORT " && { echo "port $PORT busy"; exit 1; }
N=${N:-100}
# Reply budgets (pilot 1 used the job_gap.sbatch values). Pilot 2 (12/05): SFX=-L MT4=4096 MT27=32000 ML27=131072,
# because 3 of the 27B's F episodes and 2 of the 4B's hit the reply limit. Same budget in T, P and F. Pilot 2 adds
# condition P (posteriors only; owner 12/05 ~15:05 "加，变三种").
SFX=${SFX:-}; MT4=${MT4:-2048}; MT27=${MT27:-16000}; ML27=${ML27:-65536}
TAUS=$(cat $IA/outputs/b3-tau-v2.json 2>/dev/null || echo '{}')
cd "$IA"
echo "job $SLURM_JOB_ID on $(hostname) port $PORT"; nvidia-smi --query-gpu=name,memory.total --format=csv
NG=$(nvidia-smi -L | wc -l)

serve () {   # $1 model dir, $2 served name, extra vLLM args...
  # 12/05: pilot 2's first try (31801006, node4202) took >40 min to start the 4B; the old code gave up without
  # stopping it, so the 27B then failed for lack of GPU memory. Now: wait up to 90 min, and stop vLLM on any failure.
  local dir=$1 name=$2; shift 2
  $ENV/bin/vllm serve "$dir" --served-model-name "$name" --host 127.0.0.1 --port $PORT --gpu-memory-utilization 0.90 \
      --enable-auto-tool-choice "$@" > "$L/vllm-$name-$SLURM_JOB_ID.log" 2>&1 &
  VPID=$!
  local t0=$(date +%s)
  until curl -sf "http://127.0.0.1:$PORT/v1/models" | grep -q "$name"; do
    sleep 5
    kill -0 $VPID 2>/dev/null || { echo "vllm $name exited"; tail -40 "$L/vllm-$name-$SLURM_JOB_ID.log"; stop; return 1; }
    [ $(( $(date +%s) - t0 )) -lt 5400 ] || { echo "vllm $name not ready after 90 min"; stop; return 1; }
  done
  echo "vllm $name ready after $(( $(date +%s) - t0 )) s"
}
stop () { kill $VPID 2>/dev/null; wait $VPID 2>/dev/null; pkill -u $USER -f "vllm serve.*--port $PORT" 2>/dev/null; sleep 15; }
run () {  # tag model extra-args...
  local tag=$1 model=$2; shift 2
  local t0=$(date +%s)
  $ENV/bin/python ia_run_llm.py --split val --first 0 --count $N --model "$model" --base-url http://127.0.0.1:$PORT/v1 \
      --tag "$tag" --mode agent "$@" > "$L/run-$tag-$SLURM_JOB_ID.log" 2>&1
  echo "$tag: $(ls runs/$tag | wc -l) runs in $(( $(date +%s) - t0 )) s"
}

# 4B: non-thinking instruct model, greedy (as job_gap.sbatch)
if serve "$SCR/models/Qwen3-4B-Instruct-2507" Qwen3-4B-Instruct-2507 --tool-call-parser hermes --max-model-len 32768; then
  run pre4b-v2$SFX Qwen3-4B-Instruct-2507 --workers 32 --max-tokens $MT4 --temperature 0
  [ -n "$SFX" ] && run pre4b-v2-P$SFX Qwen3-4B-Instruct-2507 --workers 32 --max-tokens $MT4 --temperature 0 --info prob
  run pre4b-v2-F$SFX Qwen3-4B-Instruct-2507 --workers 32 --max-tokens $MT4 --temperature 0 --info full
  stop
fi
# 27B: thinking on, the model's thinking-mode sampling, reasoning sent back between tool turns (as job_gap.sbatch)
if serve "$SCR/models/Qwen3.6-27B" Qwen3.6-27B --max-model-len $ML27 --reasoning-parser qwen3 --tool-call-parser qwen3_coder \
      --language-model-only --gdn-prefill-backend triton --tensor-parallel-size $NG; then
  run pre27b-v2$SFX Qwen3.6-27B --workers 24 --max-tokens $MT27 --temperature 0.6 --top-p 0.95 --send-reasoning
  [ -n "$SFX" ] && run pre27b-v2-P$SFX Qwen3.6-27B --workers 24 --max-tokens $MT27 --temperature 0.6 --top-p 0.95 \
      --send-reasoning --info prob
  run pre27b-v2-F$SFX Qwen3.6-27B --workers 24 --max-tokens $MT27 --temperature 0.6 --top-p 0.95 --send-reasoning --info full
  stop
fi
TAGS=pre4b-v2$SFX,pre4b-v2-F$SFX,pre27b-v2$SFX,pre27b-v2-F$SFX
PAIRS=pre4b-v2$SFX:pre4b-v2-F$SFX,pre27b-v2$SFX:pre27b-v2-F$SFX
if [ -n "$SFX" ]; then   # condition P (owner 12/05 ~15:05), from pilot 2 on
  TAGS=$TAGS,pre4b-v2-P$SFX,pre27b-v2-P$SFX
  PAIRS=$PAIRS,pre4b-v2$SFX:pre4b-v2-P$SFX,pre4b-v2-P$SFX:pre4b-v2-F$SFX,pre27b-v2$SFX:pre27b-v2-P$SFX,pre27b-v2-P$SFX:pre27b-v2-F$SFX
fi
$ENV/bin/python ia_eval.py runs --split val --tags $TAGS --taus "$TAUS" > "$L/eval-info-pilot$SFX-$SLURM_JOB_ID.txt" 2>&1
IA_VERSION=v2 $ENV/bin/python ia_info_report.py --split val --pairs $PAIRS > "$L/info-report$SFX-$SLURM_JOB_ID.txt" 2>&1
echo "done $(date)"
