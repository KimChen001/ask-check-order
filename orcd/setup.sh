#!/bin/bash
# One-time setup on the ORCD login node (run inside an OnDemand shell after the owner has signed in).
# Unpacks the bundle, downloads two open-weight models, and builds a verl venv on top of the existing vLLM env.
# Nothing here reads or sends keys; the models are public (Apache-2.0, not gated).
set -uo pipefail
POOL=/orcd/pool/007/zhixin
SCR=/orcd/scratch/orcd/012/zhixin
ENV=$POOL/mom/env
mkdir -p $POOL/ia/logs $SCR/models $SCR/hf
cd $POOL/ia
[ -f ia-bundle.tgz ] && tar xzf ia-bundle.tgz && echo "bundle unpacked: $(ls research)"
sha256sum ia-bundle.tgz

source "$ENV/bin/activate" 2>/dev/null || { module load miniforge; conda activate "$ENV"; }
python -c "import vllm, torch, numpy, requests; print('vllm', vllm.__version__, 'torch', torch.__version__)"
python -c "import scipy; print('scipy', scipy.__version__)" || pip install scipy
export HF_HOME=$SCR/hf
for m in Qwen/Qwen3-4B-Instruct-2507 Qwen/Qwen3-1.7B; do
  d=$SCR/models/${m#Qwen/}
  [ -f "$d/config.json" ] || hf download "$m" --local-dir "$d" || huggingface-cli download "$m" --local-dir "$d"
done

# verl venv: inherits torch / vLLM / transformers from the env, adds verl and its pure-Python deps
python -m venv --system-site-packages $POOL/ia/verl-venv
source $POOL/ia/verl-venv/bin/activate
pip install --no-deps "verl==0.9.*"
pip install --no-deps hydra-core omegaconf antlr4-python3-runtime codetiming dill pylatexenc torchdata
python -c "import ray" 2>/dev/null || pip install "ray[default]>=2.41"
python -c "import tensordict" 2>/dev/null || pip install --no-deps "tensordict>=0.8,<=0.10"
python -c "import peft" 2>/dev/null || pip install --no-deps peft
python -c "import datasets" 2>/dev/null || pip install datasets
python -c "import verl, ray, tensordict, peft, hydra; print('verl', verl.__version__)"
cd $POOL/ia/research/interaction-agent
python -c "import ia_verl; print('agent loop imports')"
# then: sbatch orcd/job_tables.sbatch (CPU), sbatch orcd/job_gap.sbatch (1 GPU); after the tables job,
# sbatch orcd/job_verl_trial.sbatch (2 GPUs)
