"""Check a LoRA adapter written from an RL checkpoint (orcd/job_slim.sbatch): config present, every lora_A has its lora_B,
shapes agree with the rank, all values finite, and the B matrices are not all zero (they start at zero, so a trained
adapter must have moved). Last line is "OK ..." or "BAD ...".

    python ia_ckpt_check.py <adapter dir>
"""
import json
import sys
from pathlib import Path


def main(d: Path) -> str:
    import torch
    from safetensors.torch import load_file
    cfg_p, w_p = d / "adapter_config.json", d / "adapter_model.safetensors"
    if not cfg_p.exists() or not w_p.exists():
        return f"BAD missing {'adapter_config.json' if not cfg_p.exists() else 'adapter_model.safetensors'}"
    cfg = json.loads(cfg_p.read_text(encoding="utf-8"))
    r = int(cfg.get("r", 0))
    sd = load_file(str(w_p))
    a_keys = sorted(k for k in sd if ".lora_A." in k)
    b_keys = sorted(k for k in sd if ".lora_B." in k)
    if not a_keys or len(a_keys) != len(b_keys):
        return f"BAD lora_A {len(a_keys)} vs lora_B {len(b_keys)}"
    for ka in a_keys:
        kb = ka.replace(".lora_A.", ".lora_B.")
        if kb not in sd:
            return f"BAD no lora_B for {ka}"
        A, B = sd[ka], sd[kb]
        if A.shape[0] != r or B.shape[1] != r:
            return f"BAD rank: {ka} {tuple(A.shape)} / {tuple(B.shape)}, r={r}"
    if not all(torch.isfinite(t.float()).all() for t in sd.values()):
        return "BAD non-finite values"
    bmax = max(float(sd[k].float().abs().max()) for k in b_keys)
    if bmax == 0.0:
        return "BAD every lora_B is zero (untrained adapter)"
    mods = sorted({k.split(".lora_")[0].split(".")[-1] for k in a_keys})
    return (f"OK pairs={len(a_keys)} r={r} alpha={cfg.get('lora_alpha')} modules={','.join(mods)} max|B|={bmax:.3g} "
            f"MB={w_p.stat().st_size / 2**20:.0f}")


if __name__ == "__main__":
    print(main(Path(sys.argv[1])))
