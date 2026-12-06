"""Figure 1 draft (paper): (a) one episode; (b) questions vs regret on the validation split.

    python ia_figures.py --split val --out outputs/figure1-draft

Panel (b) traces each rule method over a grid of question costs (c_c = c_q / 2): the VOI oracle (B5), minimax-regret
questioning (B4), solver-influence questioning (B3, tau tuned per cost where available, else a tau grid), and the
no-question default (B2rule). Points for the pre-training and trained agents are placeholders ("TBD") until runs
exist. Validation numbers are development evidence and are labelled so on the figure.
"""

from __future__ import annotations

import os

os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")

import argparse
import json

import numpy as np

from ia_eval import load_pairs
from ia_policies import B2Rule, B3, B4, Oracle, Problem, run_structured

COSTS = [0.0025, 0.005, 0.01, 0.02, 0.05, 0.1, 0.15, 0.3]
TAUS = [0.0, 0.01, 0.02, 0.05, 0.1, 0.2, 0.5, 1.0, float("inf")]


def curves(pairs) -> dict:
    out = {"B5": [], "B4": [], "B3": [], "B2rule": []}
    for cq in COSTS:
        acc = {"B5": [], "B4": []}
        for scn, tab in pairs:
            for name in acc:
                P = Problem(scn, tab)
                P.cost = {"key": cq, "budget": cq, "claim": cq / 2}
                pol = Oracle(P) if name == "B5" else B4(P)
                r = run_structured(pol, P, tab)
                acc[name].append((r["regret_norm"], r["n_ask"] + r["n_check"]))
        for name, v in acc.items():
            a = np.array(v)
            out[name].append({"c_q": cq, "regret": float(a[:, 0].mean()), "questions": float(a[:, 1].mean()),
                              "regret_se": float(a[:, 0].std(ddof=1) / np.sqrt(len(a)))})
    for tau in TAUS:
        v = []
        for scn, tab in pairs:
            P = Problem(scn, tab)
            r = run_structured(B3(P, tau), P, tab)
            v.append((r["regret_norm"], r["n_ask"] + r["n_check"]))
        a = np.array(v)
        out["B3"].append({"tau": tau, "regret": float(a[:, 0].mean()), "questions": float(a[:, 1].mean())})
    v = []
    for scn, tab in pairs:
        P = Problem(scn, tab)
        r = run_structured(B2Rule(P), P, tab)
        v.append(r["regret_norm"])
    out["B2rule"].append({"regret": float(np.mean(v)), "questions": 0.0})
    # full-information reference: asking and checking every unknown reveals the true type, so its regret is 0
    out["mean_unknowns"] = float(np.mean([len(Problem(s, t).unknown(Problem(s, t).K0)) for s, t in pairs]))
    out["n_scenarios"] = len(pairs)
    return out


def draw(cv: dict, path: str) -> None:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.patches import FancyArrowPatch, FancyBboxPatch

    plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 8.5})
    fig, (axa, axb) = plt.subplots(1, 2, figsize=(11.5, 4.0), gridspec_kw={"width_ratios": [1.35, 1]})
    # (a) schematic
    axa.set_xlim(0, 12.3)
    axa.set_ylim(0, 6.4)
    axa.axis("off")
    ink, accent, soft = "#222222", "#1f5fa8", "#eef3fa"

    def box(x, y, w, h, title, body, fc="white", ec=ink):
        axa.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.02,rounding_size=0.12", fc=fc, ec=ec, lw=0.9))
        axa.text(x + w / 2, y + h - 0.28, title, ha="center", va="top", fontsize=7.8, color=ink, fontweight="bold")
        axa.text(x + w / 2, y + h - 0.68, body, ha="center", va="top", fontsize=6.9, color=ink, linespacing=1.35)

    def arrow(x0, y0, x1, y1, text="", above=True, color=ink):
        axa.add_patch(FancyArrowPatch((x0, y0), (x1, y1), arrowstyle="-|>", mutation_scale=8, lw=0.8, color=color))
        if text:
            axa.text((x0 + x1) / 2, y0 + (0.1 if above else -0.1), text, ha="center", va="bottom" if above else "top",
                     fontsize=6.6, color=color)

    W, G = 2.8, 1.85                   # box width, gap for arrow labels
    xs = [0.05, 0.05 + W + G, 0.05 + 2 * (W + G)]
    top_y, top_h, bot_y, bot_h = 3.6, 2.1, 0.35, 1.9
    box(xs[0], top_y, W, top_h, "Scripted buyer", "hidden: key item $k$,\nbudget flexibility $\\beta$\nopener: true hints, one\nclaim (true w.p. $1-\\rho$)")
    box(xs[1], top_y, W, top_h, "Agent (LLM)", "reads opener + snapshot\none tool call per turn\nat most 8 calls", fc=soft, ec=accent)
    box(xs[2], top_y, W, top_h, "Live records", "true stock count or\nsupplier delivery date")
    box(xs[0], bot_y, W, bot_h, "Precomputed table", "up to 28 bases x 28 types\nrewards, previews,\nrule baselines")
    box(xs[1], bot_y, W, bot_h, "Exact SAA solver", "order $q^*(\\hat x, \\hat\\theta)$\nfor the chosen basis;\nno quantities from the LLM")
    box(xs[2], bot_y, W, bot_h, "Score on the truth", "20,000 held-out samples\nreward $= -r - c_q n_{ask}$\n$- c_c n_{check}$")
    ym = top_y + top_h * 0.62
    arrow(xs[0] + W + G, ym, xs[0] + W, ym, "ask_buyer ($c_q$)")
    arrow(xs[0] + W, ym - 0.55, xs[0] + W + G, ym - 0.55, "true answer", above=False)
    arrow(xs[1] + W, ym, xs[2], ym, "check_records ($c_c$)")
    arrow(xs[2], ym - 0.55, xs[1] + W, ym - 0.55, "true value", above=False)
    cx = xs[1] + W / 2
    arrow(cx - 0.35, top_y, cx - 0.35, bot_y + bot_h)
    arrow(cx + 0.35, bot_y + bot_h, cx + 0.35, top_y)
    axa.text(cx - 0.5, (top_y + bot_y + bot_h) / 2, "preview_plan (free, $\\leq$3)\nplace_order(basis)", ha="right",
             va="center", fontsize=6.6)
    axa.text(cx + 0.5, (top_y + bot_y + bot_h) / 2, "order, spend,\nexpected cost", ha="left", va="center", fontsize=6.6)
    arrow(xs[1] + W, bot_y + bot_h / 2, xs[2], bot_y + bot_h / 2, "order")
    arrow(xs[0] + W, bot_y + bot_h / 2, xs[1], bot_y + bot_h / 2, "lookup")
    axa.text(0.05, 6.25, "(a) One episode", fontsize=9, fontweight="bold", color=ink)

    # (b) trade-off
    for name, style in (("B5", dict(color=accent, marker="o", label="VOI oracle (B5; knows the generator)")),
                        ("B4", dict(color="#555555", marker="s", label="Minimax-regret questions (B4)")),
                        ("B3", dict(color="#999999", marker="^", label="Solver-influence questions (B3, $\\tau$ grid)"))):
        pts = sorted(cv[name], key=lambda p: p["questions"])
        axb.plot([p["questions"] for p in pts], [p["regret"] for p in pts], lw=1.0, ms=3.5, **style)
    b2 = cv["B2rule"][0]
    axb.plot([0], [b2["regret"]], marker="D", color=ink, ms=5, ls="none", label="No questions, default fill (B2 rule)")
    axb.plot([cv["mean_unknowns"]], [0.0], marker="*", color=ink, ms=8, ls="none",
             label=f"Ask and check every unknown (regret 0; {cv['mean_unknowns']:.2f} per episode)")
    axb.text(1.75, b2["regret"] * 0.52, "Prompted 4B / 27B: TBD\nTrained 4B: TBD", fontsize=7.2, color=accent,
             ha="center", va="center", bbox=dict(boxstyle="round,pad=0.35", fc="white", ec=accent, lw=0.7, ls="--"))
    axb.set_xlabel("questions + checks per episode")
    axb.set_ylabel("mean normalized regret $r$ (question costs excluded)")
    axb.set_xlim(-0.1, max(2.2, cv["mean_unknowns"] + 0.3))
    axb.set_ylim(bottom=0)
    axb.grid(alpha=0.25, lw=0.5)
    axb.legend(fontsize=6.8, frameon=False, loc="upper right")
    axb.set_title(f"(b) Fewer questions vs lower regret (M5 validation, {cv['n_scenarios']} scenarios;\n"
                  "development evidence, not results)", fontsize=8.5, loc="left")
    fig.tight_layout()
    fig.savefig(path + ".png", dpi=200)
    fig.savefig(path + ".pdf")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--split", default="val")
    ap.add_argument("--max", type=int, default=0)
    ap.add_argument("--out", default="outputs/figure1-draft")
    a = ap.parse_args()
    pairs = load_pairs(a.split)
    if a.max:
        pairs = pairs[:a.max]
    cv = curves(pairs)
    with open(a.out + ".json", "w", encoding="utf-8") as f:
        json.dump(cv, f, indent=1)
    draw(cv, a.out)
    print(json.dumps({k: v for k, v in cv.items() if k != "B3"}, indent=1))
