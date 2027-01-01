"""Draw fig-carry.pdf (single column): (a) how sharply paying follows worth and (b) how much worth it takes to pay, each relative to the exact planner in the same run, replenishment against air cargo."""
import json, sys
from pathlib import Path
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
SRC = Path(__file__).resolve().parent; D = json.loads((SRC / "steepness-and-bar.json").read_text(encoding="utf-8"))
plt.rcParams.update({"font.family": "Times New Roman", "mathtext.fontset": "stix", "font.size": 7.5, "axes.linewidth": 0.5, "xtick.major.width": 0.5, "ytick.major.width": 0.5, "xtick.major.size": 2, "ytick.major.size": 2,
    "axes.spines.top": False, "axes.spines.right": False, "pdf.fonttype": 42})
ink, muted, grid = "#1F1F1F", "#5F5F5F", "#C3C9CD"; COL = {"T": "#6DB9C1", "P": "#1B7F8C", "F": "#0B3954"}; W, H, TOP, PH, PW = 3.25, 1.68, 0.32, 1.05, 1.27
SHORT = {"GPT-6.3 Astra": "Astra", "GPT-6.2 Sol": "Sol", "Claude Opus 5.6": "Opus 5.6", "Claude Opus 5.5": "Opus 5.5", "Claude Sonnet 5.5": "Sonnet", "Gemma 4 31B": "Gemma", "Qwen3.6-27B": "Qwen3.6", "Qwen3-4B": "Qwen3-4B"}
fig = plt.figure(figsize=(W, H)); g = fig.add_axes([0, 0, 1, 1]); g.set_xlim(0, W); g.set_ylim(H, 0); g.axis("off")
x = 0.62
for lab, c in (("text only", "T"), ("+ odds", "P"), ("+ costs", "F")):
    g.plot([x], [0.07], "o", color=COL[c], markersize=4, markeredgewidth=0); t = g.text(x + 0.07, 0.07, lab, fontsize=7.6, va="center", color=ink); fig.canvas.draw(); x = g.transData.inverted().transform((t.get_window_extent().x1, 0))[0] + 0.2
for k, (key, name, x0) in enumerate((("steepness", "(a) Steepness", 0.36), ("bar", "(b) Bar", 1.97))):
    a = fig.add_axes([x0 / W, 1 - (TOP + PH) / H, PW / W, PH / H]); g.text(x0, 0.235, name, fontsize=7.8, fontweight="bold", va="center", color=ink)
    if key == "bar": a.set_xscale("log", base=2); a.set_yscale("log", base=2); lo, hi = 0.1, 14; tk = [0.25, 1, 4]; lb = ["¼", "1", "4"]
    else: lo, hi = -0.06, 1.2; tk = [0, 0.5, 1]; lb = ["0", "0.5", "1"]
    a.set_xlim(lo, hi); a.set_ylim(lo, hi); a.plot([lo, hi], [lo, hi], color=grid, linewidth=0.9, zorder=0); a.axhline(1, color=grid, linewidth=0.5, linestyle=(0, (4, 3)), zorder=0); a.axvline(1, color=grid, linewidth=0.5, linestyle=(0, (4, 3)), zorder=0); a.set_xticks(tk, lb); a.set_yticks(tk, lb); a.minorticks_off(); a.tick_params(labelsize=7, pad=1.5, colors=ink)
    for m in D[key]["T"]:
        p = [D[key][c][m] for c in "TPF"]; a.plot(*zip(*p), color="#A9B2B7", linewidth=0.6, zorder=1)
        for c, q in zip("TPF", p): a.plot(*q, "o", color=COL[c], markersize=3.6, markeredgecolor="white", markeredgewidth=0.4, zorder=3)
    LAB = {"steepness": {"GPT-6.3 Astra": (1.18, 0.79, "right"), "GPT-6.2 Sol": (0.84, 0.64, "left"), "Claude Opus 5.6": (0.77, 0.93, "right"), "Claude Opus 5.5": (0.42, 0.68, "right"), "Claude Sonnet 5.5": (0.30, 0.47, "right"), "Gemma 4 31B": (0.46, 0.35, "left"), "Qwen3.6-27B": (0.22, 0.20, "left"), "Qwen3-4B": (0.08, 0.02, "left")},
           "bar": {"GPT-6.3 Astra": (1.3, 0.66, "left"), "GPT-6.2 Sol": (0.88, 0.36, "left"), "Claude Opus 5.6": (1.3, 1.2, "left"), "Claude Opus 5.5": (0.47, 0.93, "right"), "Claude Sonnet 5.5": (1.25, 9.3, "right"), "Gemma 4 31B": (1.9, 0.137, "left")}}[key]
    for m, (u, v, h) in LAB.items(): a.text(u, v, SHORT[m], fontsize=6.8, ha=h, va="center", color=ink)
    g.text(x0 + PW / 2, H - 0.07, "replenishment", fontsize=7.4, ha="center", va="center", color=ink); g.text(x0 - 0.27, TOP + PH / 2, "air cargo", fontsize=7.4, rotation=90, ha="center", va="center", color=ink)
fig.savefig(SRC / "fig-carry.pdf"); print("height", H)
if len(sys.argv) > 1: fig.savefig(sys.argv[1], dpi=300)
