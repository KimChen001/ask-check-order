#!/bin/bash -l
# Main GRPO + LoRA run (design 5.2; owner 12/03: main comparison = this model vs the format-only cold start it starts
# from). 64 train scenarios x 8 rollouts per step, temperature 1.0, lr 1e-5, no KL, 5 epochs over train-00000..03999
# (~310 steps), checkpoint every 20 steps (all kept: the best one by validation is chosen later), greedy validation on val-00000..00099 every 20 steps (checkpoint choice uses
# validation total cost only; the locked test windows are never touched). Resumes from its own checkpoints after a
# preemption (--requeue + resume_mode=auto, fixed run dir). Validation numbers are development evidence.
#   sbatch --exclude=node4500 [--dependency=afterany:<warm job>] orcd/job_rl.sbatch           # RUN=rl4b-s1 SEED=1
#   RUN=rl4b-s2 SEED=2 sbatch --exclude=node4500 orcd/job_rl.sbatch
# Ablation 1 (design section 9, no preview tool; same warm start, same settings, only the tool list and one prompt line
# differ):  RUN=rl4b-nopreview SEED=1 NOPREVIEW=1 sbatch --exclude=node4500 orcd/job_rl.sbatch
# Queue note 12/03: the three seeds were submitted with -p mit_preemptable[,mit_normal_gpu] --gres=gpu:h100:2 or
# gpu:h200:2 --mem=256G -t 6:00:00 plus 4 chained afterany resubmits each (command-line flags override this header).
# 12/04 (v2): longer chains (orcd/resubmit_rl_v2.sh); extra checkpoints saved just before a segment's time limit are
# only for resuming (checkpoint choice still uses the every-20-step validation).
# 12/04 10:00: checkpoints every SAVE_FREQ = 10 steps (was 20). A preemption saves nothing, and an A100 step takes
# ~16 min, so 20 steps (~5.3 h) was nearly a whole 6 h segment at risk. Training is unchanged: validation stays every
# 20 steps, and the extra checkpoints are only for resuming (orcd/resubmit_rl_v2_save10.sh resubmitted the queue).
# trainer.use_v1=False: verl 0.9.1's default V1 task runner imports the transfer_queue package, which is not installed
# (every first submission crashed at startup on 12/03); the legacy runner (main_ppo_v0) drives the same agent loop.
# attn_implementation=sdpa: verl's FSDP model defaults to flash_attention_2 and flash-attn is not installed (third
# startup crash, 12/03 evening). With remove-padding, transformers 5.20 builds a block-diagonal causal mask from the
# packed position_ids for sdpa (masking_utils.find_packed_sequence_indices), so packed sequences stay separate.
#SBATCH -J ia-rl
#SBATCH -p mit_preemptable
#SBATCH --gres=gpu:h200:2
#SBATCH -c 32
#SBATCH --mem=400G
#SBATCH -t 48:00:00
#SBATCH --requeue
#SBATCH -o /orcd/pool/007/zhixin/ia/logs/%x-%j.out
set -uo pipefail
export OPENBLAS_NUM_THREADS=1
POOL=/orcd/pool/007/zhixin
SCR=/orcd/scratch/orcd/012/zhixin
IA=$POOL/ia/research/interaction-agent
VENV=$POOL/ia/verl-venv
export VLLM_USE_FLASHINFER_SAMPLER=0
export HF_HOME=$SCR/hf
export IA_DATA_ROOT=$IA
export PYTHONPATH=$IA:${PYTHONPATH:-}
export RAY_TMPDIR=/tmp/ray-$SLURM_JOB_ID
export HF_HUB_OFFLINE=1
# 12/04: the console logger prints through block-buffered stdout, so step metrics reached the log late or not at all.
export PYTHONUNBUFFERED=1
# 12/04: a v2 step takes ~9 min on 2 H200s, so a 6 h segment reached ~step 37 but kept only the step-20 checkpoint
# (~2.7 h lost per segment). verl 0.9.1 force-saves a checkpoint after a step when this expiry timestamp is within
# one step + 60 s + trainer.esi_redundant_time (verl/utils/checkpoint/checkpoint_manager.py should_save_ckpt_esi);
# the Slurm end time of this run (recomputed after a requeue) is used as the expiry.
SLURM_END=$(squeue -h -j "$SLURM_JOB_ID" -o %e 2>/dev/null)
END_TS=$(date -d "$SLURM_END" +%s 2>/dev/null) && export MLP_CURRENT_CAPACITY_BLOCK_EXPIRATION_TIMESTAMP=$END_TS
echo "slurm end $SLURM_END expiry ts ${MLP_CURRENT_CAPACITY_BLOCK_EXPIRATION_TIMESTAMP:-unset}"
# ORCD's Slurm sets ROCR_VISIBLE_DEVICES next to CUDA_VISIBLE_DEVICES; verl's legacy workers refuse to start when both
# are set (single_controller/base/worker.py; every second submission crashed there on 12/03).
unset ROCR_VISIBLE_DEVICES
module load cuda/13.0.1
export CUDA_HOME=$(dirname $(dirname $(which nvcc)))
export PATH=$VENV/bin:$CUDA_HOME/bin:$PATH
# v2 (owner 12/03, spec S12): IA_VERSION=v2 RUN=rl4b-v2-s1 SEED=1 sbatch ... trains on orcd/data-v2 (job_v2data.sbatch)
# from Qwen3-4B-ia-warm-v2 (job_warm.sbatch with IA_VERSION=v2). The parquet rows name their scenario folders.
export IA_VERSION=${IA_VERSION:-v1}
if [ "$IA_VERSION" = v1 ]; then D=orcd/data; SFX=; else D=orcd/data-$IA_VERSION; SFX=-$IA_VERSION; fi
MODEL=${MODEL:-$SCR/models/Qwen3-4B-ia-warm$SFX}
RUN=${RUN:-rl4b$SFX-s1}
SEED=${SEED:-1}
EPOCHS=${EPOCHS:-5}
NGPU=${SLURM_GPUS_ON_NODE:-2}
cd "$IA"
if [[ $MODEL == *ia-warm* ]] && [ ! -f "$MODEL/DONE" ]; then
  echo "cold-start model not finished: $MODEL/DONE missing"; exit 1
fi
if [ "${NOPREVIEW:-0}" = 1 ]; then
  TRAIN=$D/train-nopreview.parquet; VAL=$D/val100-nopreview.parquet; NP=--no-preview
else
  TRAIN=$D/train.parquet; VAL=$D/val100.parquet; NP=
fi
[ -f $TRAIN ] || $VENV/bin/python ia_verl_data.py --split train $NP --out $TRAIN
[ -f $VAL ] || $VENV/bin/python ia_verl_data.py --split val --count 100 $NP --out $VAL
nvidia-smi --query-gpu=name,memory.total --format=csv || exit 1
echo "run $RUN version $IA_VERSION seed $SEED model $MODEL gpus $NGPU data $TRAIN $VAL start $(date) CUDA_VISIBLE_DEVICES=${CUDA_VISIBLE_DEVICES:-} ROCR_VISIBLE_DEVICES=${ROCR_VISIBLE_DEVICES:-unset}"
$VENV/bin/python -m verl.trainer.main_ppo \
  algorithm.adv_estimator=grpo \
  algorithm.use_kl_in_reward=False \
  data.train_files=$IA/$TRAIN \
  data.val_files=$IA/$VAL \
  data.train_batch_size=64 \
  data.max_prompt_length=4096 \
  data.max_response_length=6144 \
  data.return_raw_chat=True \
  data.filter_overlong_prompts=True \
  data.truncation=error \
  ++data.seed=$SEED \
  +data.apply_chat_template_kwargs.enable_thinking=False \
  actor_rollout_ref.model.path=$MODEL \
  actor_rollout_ref.model.lora_rank=32 \
  actor_rollout_ref.model.lora_alpha=64 \
  actor_rollout_ref.model.target_modules=all-linear \
  ++actor_rollout_ref.model.override_config.attn_implementation=sdpa \
  actor_rollout_ref.model.enable_gradient_checkpointing=True \
  actor_rollout_ref.model.use_remove_padding=True \
  actor_rollout_ref.actor.optim.lr=1e-5 \
  actor_rollout_ref.actor.ppo_mini_batch_size=64 \
  actor_rollout_ref.actor.ppo_micro_batch_size_per_gpu=8 \
  actor_rollout_ref.actor.use_kl_loss=False \
  actor_rollout_ref.actor.entropy_coeff=0 \
  actor_rollout_ref.rollout.name=vllm \
  actor_rollout_ref.rollout.mode=async \
  actor_rollout_ref.rollout.n=8 \
  actor_rollout_ref.rollout.temperature=1.0 \
  actor_rollout_ref.rollout.val_kwargs.do_sample=False \
  actor_rollout_ref.rollout.val_kwargs.temperature=0 \
  actor_rollout_ref.rollout.val_kwargs.n=1 \
  actor_rollout_ref.rollout.tensor_model_parallel_size=1 \
  actor_rollout_ref.rollout.gpu_memory_utilization=0.6 \
  actor_rollout_ref.rollout.load_format=safetensors \
  actor_rollout_ref.rollout.log_prob_micro_batch_size_per_gpu=16 \
  actor_rollout_ref.rollout.multi_turn.enable=True \
  actor_rollout_ref.rollout.multi_turn.max_assistant_turns=8 \
  actor_rollout_ref.rollout.multi_turn.max_parallel_calls=1 \
  actor_rollout_ref.rollout.multi_turn.max_tool_response_length=1024 \
  actor_rollout_ref.rollout.multi_turn.format=hermes \
  actor_rollout_ref.rollout.agent.agent_loop_config_path=$IA/orcd/agent_loops.yaml \
  actor_rollout_ref.rollout.agent.default_agent_loop=ia_agent \
  actor_rollout_ref.ref.log_prob_micro_batch_size_per_gpu=16 \
  trainer.n_gpus_per_node=$NGPU \
  trainer.nnodes=1 \
  trainer.use_v1=False \
  trainer.total_epochs=$EPOCHS \
  trainer.save_freq=${SAVE_FREQ:-10} \
  trainer.esi_redundant_time=900 \
  trainer.test_freq=20 \
  trainer.val_before_train=True \
  trainer.resume_mode=auto \
  'trainer.logger=[console]' \
  trainer.project_name=ia \
  trainer.experiment_name=$RUN \
  trainer.default_local_dir=$SCR/ia-ckpt/$RUN
rc=$?
echo "exit $rc $(date)"
exit $rc
