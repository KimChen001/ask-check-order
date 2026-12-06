#!/bin/bash -l
# verl multi-turn LoRA GRPO pipeline trial (design 5.3): small model first, a few steps, measure time per step.
# MODEL defaults to Qwen3-1.7B (thinking off); set MODEL=.../Qwen3-4B-Instruct-2507 STEPS=3 for a 4B step-time check.
#SBATCH -J ia-verl-trial
#SBATCH -p mit_preemptable
#SBATCH --gres=gpu:h200:2
#SBATCH -c 32
#SBATCH --mem=400G
#SBATCH -t 06:00:00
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
module load cuda/13.0.1
export CUDA_HOME=$(dirname $(dirname $(which nvcc)))
export PATH=$VENV/bin:$CUDA_HOME/bin:$PATH
MODEL=${MODEL:-$SCR/models/Qwen3-1.7B}
STEPS=${STEPS:-5}
cd "$IA"
[ -f orcd/data/train.parquet ] || $VENV/bin/python ia_verl_data.py --split train --out orcd/data/train.parquet
[ -f orcd/data/val100.parquet ] || $VENV/bin/python ia_verl_data.py --split val --count 100 --out orcd/data/val100.parquet
nvidia-smi --query-gpu=name,memory.total --format=csv
$VENV/bin/python -m verl.trainer.main_ppo \
  algorithm.adv_estimator=grpo \
  algorithm.use_kl_in_reward=False \
  data.train_files=$IA/orcd/data/train.parquet \
  data.val_files=$IA/orcd/data/val100.parquet \
  data.train_batch_size=64 \
  data.max_prompt_length=4096 \
  data.max_response_length=6144 \
  data.return_raw_chat=True \
  data.filter_overlong_prompts=True \
  data.truncation=error \
  +data.apply_chat_template_kwargs.enable_thinking=False \
  actor_rollout_ref.model.path=$MODEL \
  actor_rollout_ref.model.lora_rank=32 \
  actor_rollout_ref.model.lora_alpha=64 \
  actor_rollout_ref.model.target_modules=all-linear \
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
  trainer.n_gpus_per_node=2 \
  trainer.nnodes=1 \
  trainer.total_training_steps=$STEPS \
  trainer.save_freq=-1 \
  trainer.test_freq=-1 \
  trainer.val_before_train=False \
  'trainer.logger=[console]' \
  trainer.project_name=ia \
  trainer.experiment_name=trial-$SLURM_JOB_ID \
  trainer.default_local_dir=$SCR/ia-ckpt/trial-$SLURM_JOB_ID
echo done
