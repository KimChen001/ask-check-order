"""Draw fig-paying.pdf (single column): share of the 621 main-test scenarios with nothing worth its price in which each
model pays, in text, with the probabilities and with the full table. Numbers from story-test-main.json (fig_story.py)."""
import json, sys
from pathlib import Path
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
SRC = Path(__file__).resolve().parent
D = json.loads((SRC / "story-test-main.json").read_text(encoding="utf-8"))
plt.rcParams.update({"font.family": "Times New Roman", "mathtext.fontset": "stix", "font.size": 7.5, "axes.linewidth": 0.5,
    "xtick.major.width": 0.5, "xtick.major.size": 2, "ytick.major.size": 0, "axes.spines.top": False,
    "axes.spines.right": False, "axes.spines.left": False, "pdf.fonttype": 42, "legend.frameon": False, "legend.fontsize": 7})
acc, g1, g3, muted = "#1B7F8C", "#0B3954", "#D5E3E6", "#5F5F5F"      # as in fig_teaser.py
ORDER = ["astra-test", "psol62q-test", "opus56-test", "opus-test", "sonnet-test", "dsf41-test", "gem31b-test",
         "glm47f-test", "pre27b-test", "pre4b-test"]   # as in fig_teaser.py
rows = sorted(D["pay"], key=lambda r: ORDER.index(r["tag"])); n = len(rows); tpo = D["text_prior_oracle_pay"]
fig = plt.figure(figsize=(3.25, 2.0)); b = fig.add_axes([0.32, 0.185, 0.655, 0.745])
b.axvline(tpo, color=muted, linestyle=(0, (2, 1.5)), linewidth=0.8)
b.text(tpo, n - 0.35, f"exact planner, text + costs: {tpo:.0%}", fontsize=7, color=muted, va="bottom", ha="center")
for i, r in enumerate(rows):
    y = n - 1 - i; t, p, f = r["rates"]
    b.plot([min(t, p, f), max(t, p, f)], [y, y], color=g3, linewidth=1.3, zorder=1)
    b.scatter([f], [y], s=16, color=g1, zorder=3, linewidth=0)
    b.scatter([p], [y], s=16, facecolor="white", edgecolor="#5F5F5F", zorder=3, linewidth=0.8)
    b.scatter([t], [y], s=24, color=acc, zorder=4, linewidth=0)
b.set_yticks(range(n)[::-1], [r["label"] for r in rows]); b.set_xlim(-0.03, 1.03); b.set_ylim(-0.6, n - 0.4)
b.set_xticks([0, .25, .5, .75, 1], ["0%", "25%", "50%", "75%", "100%"]); b.tick_params(axis="x", labelsize=6.5, pad=1.5)
b.xaxis.grid(True, color="#E6E6E6", linewidth=0.5); b.set_axisbelow(True)
fig.legend(handles=[Line2D([], [], marker="o", color="none", markerfacecolor=acc, markeredgewidth=0, markersize=4.8, label="text only"),
    Line2D([], [], marker="o", color="none", markerfacecolor="white", markeredgecolor="#5F5F5F", markersize=4.2, label="+ probabilities"),
    Line2D([], [], marker="o", color="none", markerfacecolor=g1, markeredgewidth=0, markersize=4.2, label="+ probabilities and outcome table")],
    loc="lower center", bbox_to_anchor=(0.5, -0.03), ncol=3, handletextpad=0.1, columnspacing=1.0)
fig.savefig(SRC.parent / "fig-paying.pdf")
if len(sys.argv) > 1: fig.savefig(sys.argv[1], dpi=260)
