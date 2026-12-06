#!/bin/bash -l
# RL checkpoint slimming (12/04). A verl checkpoint here is 18 GB: two fp32 FSDP shards of the whole model (the frozen
# base included) plus the LoRA optimizer state. What training changes is the LoRA adapter (~0.26 GB). For every
# global_step_N of each run: write global_step_N/lora_adapter (verl.model_merger, PEFT format) if missing and check it
# (ia_ckpt_check.py). With DELETE=1, a step below the run's latest_checkpointed_iteration (never the one the next segment
# resumes from) loses its model / optim / extra_state shards once its adapter checks out. Checkpoint choice by validation
# and the later evaluation need only the adapters. EVERY=<hours> resubmits the job, to keep scratch under the 1 TB
# quota while the seeds train.
#   RUNS="rl4b-v2-s1" DELETE=0 sbatch orcd/job_slim.sbatch
#   DELETE=1 EVERY=6 sbatch orcd/job_slim.sbatch
#SBATCH -J ia-slim
#SBATCH -p mit_normal
#SBATCH -c 8
#SBATCH --mem=96G
#SBATCH -t 03:00:00
#SBATCH -o /orcd/pool/007/zhixin/ia/logs/%x-%j.out
set -u
POOL=/orcd/pool/007/zhixin
SCR=/orcd/scratch/orcd/012/zhixin
IA=$POOL/ia/research/interaction-agent
PY=$POOL/ia/verl-venv/bin/python
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=8
RUNS=${RUNS:-"rl4b-v2-s1 rl4b-v2-s2 rl4b-v2-s3"}
DELETE=${DELETE:-0}
EVERY=${EVERY:-0}
cd "$IA"
echo "job $SLURM_JOB_ID on $(hostname) $(date) RUNS=$RUNS DELETE=$DELETE EVERY=$EVERY"
for run in $RUNS; do
  D=$SCR/ia-ckpt/$run
  [ -d "$D" ] || { echo "$run: no checkpoints yet"; continue; }
  latest=$(cat "$D/latest_checkpointed_iteration.txt" 2>/dev/null || echo 0)
  for g in $(ls -d "$D"/global_step_* 2>/dev/null | sort -t_ -k3 -n); do
    n=${g##*_}
    [ "$n" -gt "$latest" ] && { echo "$run step $n: newer than latest ($latest), skipped"; continue; }
    A=$g/lora_adapter
    if [ ! -f "$A/adapter_model.safetensors" ] && [ -f "$g/actor/model_world_size_2_rank_0.pt" ]; then
      T=$SCR/ia-merge-tmp/$run-$n; rm -rf "$T"; mkdir -p "$(dirname "$T")"
      if $PY -m verl.model_merger merge --backend fsdp --local_dir "$g/actor" --target_dir "$T" \
           > "$POOL/ia/logs/slim-$run-$n-$SLURM_JOB_ID.log" 2>&1 && [ -d "$T/lora_adapter" ]; then
        mv "$T/lora_adapter" "$A"
      else
        echo "$run step $n: merge failed, see slim-$run-$n-$SLURM_JOB_ID.log"; tail -5 "$POOL/ia/logs/slim-$run-$n-$SLURM_JOB_ID.log"
      fi
      rm -rf "$T"
    fi
    ok=$($PY ia_ckpt_check.py "$A" 2>&1 | tail -1)
    echo "$run step $n (latest $latest): $ok"
    if [ "$DELETE" = 1 ] && [ "$n" -lt "$latest" ] && [[ "$ok" == OK* ]]; then
      rm -f "$g"/actor/model_world_size_*_rank_*.pt "$g"/actor/optim_world_size_*_rank_*.pt \
            "$g"/actor/extra_state_world_size_*_rank_*.pt
      echo "  shards removed"
    fi
  done
  du -sh "$D"
done
du -sh "$SCR" 2>/dev/null
if [ "$EVERY" != 0 ]; then
  RUNS="$RUNS" DELETE=$DELETE EVERY=$EVERY sbatch --begin=now+${EVERY}hours orcd/job_slim.sbatch
fi
echo "done $(date)"
