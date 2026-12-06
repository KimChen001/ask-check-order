"""Information conditions for prompted models (owner 12/05, "那就加两种信息条件吧"; writing-session spec).

  T (text)  the prompt and tools of ia_env.Episode, unchanged.
  F (full)  the same prompt and tools, plus one block appended to the user message:
            (a) for each unknown, its probability given the buyer's message, exactly ia_policies.Problem.posterior,
                with one sentence saying the three are independent;
            (b) the whole outcome table r(b, v) of ia_policies.Problem.r (normalized regret plus the overspend
                charge), rows = the bases the agent can place, columns = the true situations in the same order,
                3 decimals, with one sentence on how to read it.
            The system prompt gets one sentence (SYSTEM_SENTENCE) saying the block is exact. Prices, previews, the
            call limit and scoring do not change.
  P (prob)  owner 12/05 ~15:05 "加，变三种": the same prompt and tools plus part (a) of the F block only (the
            posteriors and the independence sentence), no outcome table; the system sentence says only that the
            probabilities are exact (SYSTEM_SENTENCES["prob"]). Prices, previews, the call limit and scoring as in T.

ia_run_llm.py --info prob / --info full applies P / F (agent mode only). The trained agent and its warm start run in T
only. full_info_block's output is unchanged by the addition of P.

    IA_VERSION=v2 python ia_info.py --split val --first 0 --count 100 [--tokenizer MODEL_DIR] [--show val-00000]
prints, per scenario set, the number of bases and the block's size (characters; tokens with --tokenizer), and checks
that the table's diagonal is 0 and that the posteriors sum to 1.
"""

from __future__ import annotations

import os

os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")

import argparse
import json

import numpy as np

from ia_policies import ITEMS, Problem

SYSTEM_SENTENCE = ("The block headed \"Exact information\" at the end of the buyer's request is exact: its probabilities "
                   "are the true probabilities given the buyer's message, and its table gives the exact score loss of "
                   "each basis in each true situation.")
SYSTEM_SENTENCES = {
    "full": SYSTEM_SENTENCE,
    "prob": ("The block headed \"Exact information\" at the end of the buyer's request is exact: its probabilities are "
             "the true probabilities given the buyer's message."),
}
HEADERS = {
    "full": "Exact information (computed from how these situations are generated and from the solver; exact):",
    "prob": "Exact information (computed from how these situations are generated; exact):",
}


def _key_namer(scn: dict):
    skus = [it["sku"] for it in scn["items"]]
    return lambda k: skus[k - 1] if k else "none"


def _prob_lines(P: Problem, key_name) -> list[str]:
    """Part (a): each unknown's posterior given the opener (Problem.posterior), with the independence sentence."""
    post = {it: P.posterior(it) for it in ITEMS}
    lines = ["Probabilities given the buyer's message. The three unknowns are independent of each other.",
             "- key_item: " + "; ".join(f"{key_name(k)} {post['key'].get(k, 0.0):.3f}" for k in range(P.n + 1)),
             f"- budget: fixed {post['budget'].get(0, 0.0):.3f}; flexible {post['budget'].get(1, 0.0):.3f}"]
    if P.has_claim:
        lines.append(f"- claim: true (the buyer's number is right) {post['claim'].get(1, 0.0):.3f}; "
                     f"false (the snapshot's number is right) {post['claim'].get(0, 0.0):.3f}")
    else:
        lines.append("- claim: there is no factual claim in the buyer's message")
    return lines


def info_block(scn: dict, tab: dict, info: str) -> str:
    """The block for condition P (info="prob": part (a) only) or F (info="full": parts (a) and (b))."""
    if info == "full":
        return full_info_block(scn, tab)
    if info != "prob":
        raise ValueError(f"no information block for condition {info!r}")
    P = Problem(scn, tab)
    return "\n".join([HEADERS["prob"], ""] + _prob_lines(P, _key_namer(scn)))


def full_info_block(scn: dict, tab: dict) -> str:
    P = Problem(scn, tab)
    key_name = _key_namer(scn)
    lines = [HEADERS["full"], ""] + _prob_lines(P, key_name)
    lines += ["", "Bases and true situations are numbered alike: situation i is the one in which basis i is exactly right.",
              "Basis i = (key_item, budget, claim) | situation i"]
    for i, (k, b, u) in enumerate(P.bases):
        bud = "flexible" if b else "fixed"
        cl = "buyer" if u else "snapshot"
        truth = ("claim true" if u else "claim false") if P.has_claim else "no claim"
        lines.append(f"{i + 1} = ({key_name(k)}, {bud}, {cl}) | key_item {key_name(k)}, budget {bud}, {truth}")
    lines += ["",
              "Outcome table. The entry in row i, column j is the score you lose if you place basis i and the true "
              "situation is j: regret as a share of the best achievable expected cost, plus the overspend charge when "
              "it applies. Questions and checks cost extra.",
              "| basis \\ situation | " + " | ".join(str(j + 1) for j in range(len(P.bases))) + " |",
              "|---|" + "---|" * len(P.bases)]
    for i in range(len(P.bases)):
        lines.append(f"| {i + 1} | " + " | ".join(f"{x:.3f}" for x in P.r[i]) + " |")
    return "\n".join(lines)


def check(scn: dict, tab: dict) -> list[str]:
    P = Problem(scn, tab)
    bad = []
    if not np.allclose(np.diag(P.r), 0.0, atol=1e-9):
        bad.append(f"diagonal not 0 (max {np.abs(np.diag(P.r)).max():.2e})")
    if not np.isfinite(P.r).all():
        bad.append("non-finite table entry")
    for it in ITEMS:
        s = sum(P.posterior(it).values())
        if abs(s - 1.0) > 1e-9:
            bad.append(f"posterior of {it} sums to {s}")
    return bad


def main():
    from ia_env import Episode
    from ia_gen import load_scenario
    from ia_table import load_table

    ap = argparse.ArgumentParser()
    ap.add_argument("--split", default="val", choices=["val", "train"])
    ap.add_argument("--first", type=int, default=0)
    ap.add_argument("--count", type=int, default=100)
    ap.add_argument("--tokenizer", default="", help="model dir; counts tokens of system + user + tools JSON")
    ap.add_argument("--show", default="", help="print the F block of this scenario id")
    a = ap.parse_args()
    tok = None
    if a.tokenizer:
        from transformers import AutoTokenizer
        tok = AutoTokenizer.from_pretrained(a.tokenizer)
    rows = []
    for i in range(a.first, a.first + a.count):
        sid = f"{a.split}-{i:05d}"
        scn, tab = load_scenario(a.split, sid), load_table(a.split, sid)
        bad = check(scn, tab)
        if bad:
            print(sid, "CHECK FAILED:", "; ".join(bad))
        ep = Episode(scn, tab)
        block = full_info_block(scn, tab)
        if sid == a.show:
            print(block)
        sys_t, user_t = ep.system_prompt(), ep.user_prompt()
        tools = json.dumps(ep.tools())
        row = {"sid": sid, "bases": len(tab["bases"]), "claim": scn["claim"] is not None, "block_chars": len(block),
               "t_chars": len(sys_t) + len(user_t) + len(tools)}
        pblock = info_block(scn, tab, "prob")
        row["p_block_chars"] = len(pblock)
        if tok is not None:
            n_t = len(tok(sys_t + "\n" + user_t + "\n" + tools)["input_ids"])
            n_p = len(tok(sys_t + " " + SYSTEM_SENTENCES["prob"] + "\n" + user_t + "\n\n" + pblock + "\n" + tools)["input_ids"])
            n_f = len(tok(sys_t + " " + SYSTEM_SENTENCE + "\n" + user_t + "\n\n" + block + "\n" + tools)["input_ids"])
            row.update(t_tokens=n_t, p_tokens=n_p, f_tokens=n_f)
        rows.append(row)
    for key in ("bases", "p_block_chars", "block_chars", "t_chars", "t_tokens", "p_tokens", "f_tokens"):
        if key in rows[0]:
            v = np.array([r[key] for r in rows])
            print(f"{key}: min {v.min()} median {int(np.median(v))} mean {v.mean():.0f} max {v.max()}")
    print(f"{len(rows)} scenarios, {sum(r['claim'] for r in rows)} with a claim")


if __name__ == "__main__":
    main()
