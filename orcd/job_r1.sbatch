#!/bin/bash -l
# Reference R1, parse-then-solve (owner approved 12/04): the prompted Qwen3-4B-Instruct-2507 only reads the text
# (opener fields, then each answer) and a fixed decider acts on what it read: the oracle with probabilities counted on
# the training split (outputs/r1-probs-<v>.json, ia_r1.py estimate) and the minimax-regret rule B4. Same validation
# scenarios as the gap runs (val-00000..00099). Development evidence only.
#   IA_VERSION=v2 sbatch --exclude=node4500 orcd/job_r1.sbatch
#SBATCH -J ia-r1
#SBATCH -p mit_normal_gpu,mit_preemptable
#SBATCH --gres=gpu:1
#SBATCH -c 16
#SBATCH --mem=96G
#SBATCH -t 03:00:00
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
export IA_VERSION=${IA_VERSION:-v2}
if [ "$IA_VERSION" = v1 ]; then SFX=; TAUS=; else SFX=-$IA_VERSION; TAUS=$(cat $IA/outputs/b3-tau-$IA_VERSION.json 2>/dev/null || echo '{}'); fi
cd "$IA"
echo "job $SLURM_JOB_ID on $(hostname) port $PORT IA_VERSION=$IA_VERSION"; nvidia-smi --query-gpu=name,memory.total --format=csv
[ -f outputs/r1-probs-$IA_VERSION.json ] || { echo "missing outputs/r1-probs-$IA_VERSION.json (run ia_r1.py estimate --split train)"; exit 1; }

NAME=Qwen3-4B-Instruct-2507
$ENV/bin/vllm serve "$SCR/models/$NAME" --served-model-name $NAME --host 127.0.0.1 --port $PORT \
    --gpu-memory-utilization 0.90 --max-model-len 32768 > "$L/vllm-r1-$SLURM_JOB_ID.log" 2>&1 &
VPID=$!
t0=$(date +%s)
until curl -sf "http://127.0.0.1:$PORT/v1/models" | grep -q "$NAME"; do
  sleep 5
  kill -0 $VPID 2>/dev/null || { echo "vllm exited"; tail -40 "$L/vllm-r1-$SLURM_JOB_ID.log"; exit 1; }
  [ $(( $(date +%s) - t0 )) -lt 2400 ] || { echo "vllm not ready after 40 min"; exit 1; }
done
echo "vllm ready after $(( $(date +%s) - t0 )) s"

for dec in oracle minimax; do
  tag=r1-$dec-4b$SFX
  $ENV/bin/python ia_r1.py run --split val --first 0 --count $N --model $NAME --base-url http://127.0.0.1:$PORT/v1 \
      --tag $tag --decider $dec --workers 32 --max-tokens 512 > "$L/run-$tag-$SLURM_JOB_ID.log" 2>&1
  echo "$tag: $(ls runs/$tag | wc -l) runs"
  tail -40 "$L/run-$tag-$SLURM_JOB_ID.log"
done
kill $VPID 2>/dev/null; wait $VPID 2>/dev/null

TAGS=r1-oracle-4b$SFX,r1-minimax-4b$SFX
[ "$IA_VERSION" != v1 ] && TAGS=$TAGS,warm4b$SFX
if [ -n "$TAUS" ]; then
  $ENV/bin/python ia_eval.py runs --split val --tags $TAGS --taus "$TAUS" > "$L/eval-r1$SFX-$SLURM_JOB_ID.txt" 2>&1
else
  $ENV/bin/python ia_eval.py runs --split val --tags $TAGS > "$L/eval-r1$SFX-$SLURM_JOB_ID.txt" 2>&1
fi
echo "done $(date)"
