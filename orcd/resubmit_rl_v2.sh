#!/bin/bash
# 12/04: replace every queued v2 RL job (all but the running seed-1 segment 31561238) with the updated job_rl.sbatch
# (unbuffered output; a checkpoint just before each segment's time limit). Same resources as the 12/03 submission,
# longer chains: a v2 step takes ~9 min on 2 H200s (310 steps ~ 48 h); A100 speed is not measured yet. Unused
# segments are cancelled when a run finishes. Run from anywhere: bash orcd/resubmit_rl_v2.sh
set -u
cd /orcd/pool/007/zhixin/ia/research/interaction-agent || exit 1
OUT=/orcd/pool/007/zhixin/ia/logs/submit-rl-v2-20261204.txt
echo "$(date) job_rl.sbatch hash $(sha256sum orcd/job_rl.sbatch | cut -c1-12)" > $OUT
scancel 31561240 31561241 31561242 31561243 31561244 31561245 31561246 31561247 31561248 \
        31561249 31561250 31561251 31561252 31561253
echo "cancelled 31561240-43 (seed 1 chain), 31561244-48 (seed 2), 31561249-53 (seed 3)" >> $OUT
chain() {  # seed, job to follow ("" = none), segments, partitions, gres
  local seed=$1 prev=$2 n=$3 part=$4 gres=$5 i j dep
  for i in $(seq 1 "$n"); do
    dep=; [ -n "$prev" ] && dep=--dependency=afterany:$prev
    j=$(IA_VERSION=v2 RUN=rl4b-v2-s$seed SEED=$seed sbatch --parsable -p "$part" --gres="$gres" --mem=256G \
        -t 6:00:00 --exclude=node4500 $dep orcd/job_rl.sbatch) || { echo "seed $seed seg $i sbatch failed" >> $OUT; return 1; }
    echo "seed $seed seg $i $j $dep" >> $OUT
    prev=$j
  done
}
chain 1 31561238 10 mit_normal_gpu,mit_preemptable gpu:h200:2
chain 2 "" 16 mit_preemptable gpu:a100:2
chain 3 "" 16 mit_preemptable gpu:a100:2
squeue -u zhixin -h -o '%i %T %P %b %l %E' | sort >> $OUT
echo "done $(date)" >> $OUT
