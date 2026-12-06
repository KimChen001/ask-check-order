"""Format-only cold start (design 5.4): one epoch of LoRA fine-tuning on the ia_warm_data.py trajectories, loss on
the assistant turns only (tool replies, system and user text are context), then the adapter is merged into the base
weights so vLLM and verl load an ordinary model directory. Same LoRA shape as the GRPO runs (rank 32, alpha 64, all
linear layers).

    python ia_sft.py --model $SCR/models/Qwen3-4B-Instruct-2507 --data orcd/data/warm.jsonl \
        --out $SCR/models/Qwen3-4B-ia-warm --log outputs/sft-warm.json

The chat template must be prefix-consistent (each assistant turn is exactly the text the model would generate after
the generation prompt); this is asserted for every example. A DONE file is written last.
"""
from __future__ import annotations

import argparse
import json
import math
import random
import time
from pathlib import Path

import torch
from peft import LoraConfig, get_peft_model
from transformers import AutoModelForCausalLM, AutoTokenizer

END = "<|im_end|>"


def encode(tok, ex: dict, max_len: int):
    msgs, tools = ex["messages"], ex["tools"]
    full = tok.apply_chat_template(msgs, tools=tools, tokenize=False)
    spans = []
    for j, m in enumerate(msgs):
        if m["role"] != "assistant":
            continue
        pre = tok.apply_chat_template(msgs[:j], tools=tools, tokenize=False, add_generation_prompt=True)
        upto = tok.apply_chat_template(msgs[:j + 1], tools=tools, tokenize=False)
        assert upto.startswith(pre) and full.startswith(upto), f"template not prefix-consistent ({ex['scenario_id']})"
        end = upto.rfind(END)
        assert end >= len(pre), ex["scenario_id"]
        spans.append((len(pre), end + len(END)))
    enc = tok(full, add_special_tokens=False, return_offsets_mapping=True)
    ids = enc["input_ids"]
    labels = [ids[t] if any(a <= s < b for a, b in spans) else -100 for t, (s, e) in enumerate(enc["offset_mapping"])]
    if len(ids) > max_len:
        return None
    return ids, labels


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", required=True)
    ap.add_argument("--data", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--log", required=True)
    ap.add_argument("--rank", type=int, default=32)
    ap.add_argument("--alpha", type=int, default=64)
    ap.add_argument("--lr", type=float, default=1e-4)
    ap.add_argument("--epochs", type=int, default=1)
    ap.add_argument("--micro", type=int, default=8)
    ap.add_argument("--accum", type=int, default=2)
    ap.add_argument("--max-len", type=int, default=8192)
    ap.add_argument("--seed", type=int, default=20261203)
    a = ap.parse_args()
    random.seed(a.seed)
    torch.manual_seed(a.seed)
    t0 = time.time()

    tok = AutoTokenizer.from_pretrained(a.model)
    assert tok.convert_tokens_to_ids(END) is not None
    pad = tok.pad_token_id if tok.pad_token_id is not None else tok.convert_tokens_to_ids(END)
    data = [json.loads(line) for line in open(a.data, encoding="utf-8")]
    enc = [encode(tok, ex, a.max_len) for ex in data]
    dropped = sum(e is None for e in enc)
    enc = [e for e in enc if e is not None]
    n_tok = sum(len(i) for i, _ in enc)
    n_lab = sum(sum(x != -100 for x in l) for _, l in enc)
    print(f"{len(enc)} examples ({dropped} over {a.max_len} tokens dropped), {n_tok} tokens, {n_lab} trained", flush=True)
    sample = enc[0]
    shown = tok.decode([t for t, l in zip(*sample) if l != -100])
    print("trained text of example 0:", repr(shown[:400]), flush=True)

    model = AutoModelForCausalLM.from_pretrained(a.model, dtype=torch.bfloat16)
    model.to("cuda")
    model.config.use_cache = False
    model.gradient_checkpointing_enable()
    model.enable_input_require_grads()
    model = get_peft_model(model, LoraConfig(r=a.rank, lora_alpha=a.alpha, lora_dropout=0.0, target_modules="all-linear",
                                             task_type="CAUSAL_LM"))
    model.print_trainable_parameters()
    params = [p for p in model.parameters() if p.requires_grad]
    opt = torch.optim.AdamW(params, lr=a.lr, weight_decay=0.0)

    batches = []
    for _ in range(a.epochs):
        order = list(range(len(enc)))
        random.shuffle(order)
        batches += [order[i:i + a.micro] for i in range(0, len(order), a.micro)]
    steps = math.ceil(len(batches) / a.accum)
    warm = max(1, steps // 20)
    sched = torch.optim.lr_scheduler.LambdaLR(
        opt, lambda s: (s + 1) / warm if s < warm else 0.5 * (1 + math.cos(math.pi * (s - warm) / max(1, steps - warm))))
    log = {"args": vars(a), "examples": len(enc), "dropped": dropped, "tokens": n_tok, "trained_tokens": n_lab,
           "steps": steps, "loss": []}
    model.train()
    for step in range(steps):
        group = batches[step * a.accum:(step + 1) * a.accum]
        n_step = sum(sum(x != -100 for x in enc[i][1]) for b in group for i in b)
        tot = 0.0
        for b in group:
            L = max(len(enc[i][0]) for i in b)
            ids = torch.full((len(b), L), pad, dtype=torch.long)
            lab = torch.full((len(b), L), -100, dtype=torch.long)
            att = torch.zeros((len(b), L), dtype=torch.long)
            for r, i in enumerate(b):
                x, y = enc[i]
                ids[r, :len(x)] = torch.tensor(x)
                lab[r, :len(y)] = torch.tensor(y)
                att[r, :len(x)] = 1
            ids, lab, att = ids.cuda(), lab.cuda(), att.cuda()
            logits = model(input_ids=ids, attention_mask=att).logits[:, :-1].float()
            tgt = lab[:, 1:]
            loss_sum = torch.nn.functional.cross_entropy(logits.reshape(-1, logits.size(-1)), tgt.reshape(-1),
                                                         ignore_index=-100, reduction="sum")
            (loss_sum / n_step).backward()
            tot += loss_sum.item()
            del logits
        torch.nn.utils.clip_grad_norm_(params, 1.0)
        opt.step()
        sched.step()
        opt.zero_grad(set_to_none=True)
        log["loss"].append(tot / n_step)
        if step % 10 == 0 or step == steps - 1:
            print(f"step {step + 1}/{steps} loss {tot / n_step:.4f} lr {sched.get_last_lr()[0]:.2e} "
                  f"{time.time() - t0:.0f}s", flush=True)

    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    model.save_pretrained(str(out / "adapter"))
    merged = model.merge_and_unload()
    merged.config.use_cache = True
    merged.save_pretrained(str(out), safe_serialization=True)
    tok.save_pretrained(str(out))
    log["seconds"] = round(time.time() - t0, 1)
    Path(a.log).parent.mkdir(parents=True, exist_ok=True)
    Path(a.log).write_text(json.dumps(log, indent=1), encoding="utf-8")
    (out / "DONE").write_text(time.strftime("%Y-%m-%d %H:%M:%S"), encoding="utf-8")
    print(f"merged model -> {out} in {log['seconds']} s; final loss {log['loss'][-1]:.4f}", flush=True)


if __name__ == "__main__":
    main()
