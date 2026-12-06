#!/bin/bash
# 12/04 10:00: resubmit every queued v2 RL segment with job_rl.sbatch's new checkpoint interval (SAVE_FREQ, default 10;
# was 20). A queued job keeps the script it was submitted with, so a changed job_rl.sbatch reaches only new submissions.
# Per seed (job ids from orcd/resubmit_rl_v2.sh's log): running segments are kept; every pending segment is cancelled
# and the same number is resubmitted with the same partitions and resources, chained (afterany) after the running
# segment, or with no dependency when none is running. Training is unchanged; validation stays every 20 steps.
#   bash orcd/resubmit_rl_v2_save10.sh
set -u
cd /orcd/pool/007/zhixin/ia/research/interaction-agent || exit 1
LOG=/orcd/pool/007/zhixin/ia/logs/submit-rl-v2-20261204.txt
OUT=/orcd/pool/007/zhixin/ia/logs/submit-rl-v2-save10-$(date +%Y%m%d-%H%M).txt
echo "$(date) job_rl.sbatch hash $(sha256sum orcd/job_rl.sbatch | cut -c1-12)" > "$OUT"
grep -q 'trainer.save_freq=${SAVE_FREQ:-10}' orcd/job_rl.sbatch || { echo "job_rl.sbatch has no SAVE_FREQ" >> "$OUT"; exit 1; }
[ -f "$LOG" ] || { echo "no $LOG" >> "$OUT"; exit 1; }
redo() {  # seed, partitions, gres
  local seed=$1 part=$2 gres=$3 id st prev= pend= n=0 i j dep
  for id in $(awk -v s="$seed" '$1 == "seed" && $2 == s && $3 == "seg" {print $5}' "$LOG"); do
    st=$(squeue -h -j "$id" -o %T 2>/dev/null)
    case "$st" in
      RUNNING|CONFIGURING|COMPLETING) prev=$id ;;
      PENDING) pend="$pend $id"; n=$((n + 1)) ;;
    esac
  done
  echo "seed $seed: keep running '${prev}', cancel $n pending:$pend" >> "$OUT"
  [ "$n" -gt 0 ] || return 0
  scancel $pend
  for i in $(seq 1 "$n"); do
    dep=; [ -n "$prev" ] && dep=--dependency=afterany:$prev
    j=$(IA_VERSION=v2 RUN=rl4b-v2-s$seed SEED=$seed sbatch --parsable -p "$part" --gres="$gres" --mem=256G \
        -t 6:00:00 --exclude=node4500 $dep orcd/job_rl.sbatch) || { echo "seed $seed seg $i sbatch failed" >> "$OUT"; return 1; }
    echo "seed $seed seg $i $j $dep" >> "$OUT"
    prev=$j
  done
}
redo 1 mit_normal_gpu,mit_preemptable gpu:h200:2
redo 2 mit_preemptable gpu:a100:2
redo 3 mit_preemptable gpu:a100:2
squeue -u zhixin -h -n ia-rl -o '%i %T %P %b %l %E' | sort >> "$OUT"
echo "done $(date)" >> "$OUT"
