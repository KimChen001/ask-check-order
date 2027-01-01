"""Draw fig-loss.pdf (single column): where a model's loss arises in text, by decision, replenishment and air cargo."""
import json, sys
from pathlib import Path
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
SRC = Path(__file__).resolve().parent; D = json.loads((SRC / "loss-by-decision.json").read_text(encoding="utf-8"))
plt.rcParams.update({"font.family": "Times New Roman", "mathtext.fontset": "stix", "font.size": 7.5, "axes.linewidth": 0.5, "xtick.major.size": 0, "ytick.major.size": 0,
    "axes.spines.top": False, "axes.spines.right": False, "axes.spines.left": False, "axes.spines.bottom": False, "pdf.fonttype": 42})
ink, col, on = "#1F1F1F", ["#1B7F8C", "#A3D2D6", "#D9D9D9", "#8C8C8C"], ["white", "#1F1F1F", "#1F1F1F", "white"]
H = 1.86; fig = plt.figure(figsize=(3.25, H)); a = fig.add_axes([0.305, 0.0, 0.68, 1.0]); y, ticks, names = 0.0, [], []
for d in D["domains"]:
    a.text(-0.012, y - 0.02, d["label"], transform=a.get_yaxis_transform(), fontsize=7.4, fontweight="bold", color=ink, ha="right", va="center_baseline"); y -= 1.0
    for m in d["models"]:
        x = 0.0
        for k, w in enumerate(m["share"]):
            if w <= 0: continue
            a.barh(y, w, left=x, height=0.70, color=col[k], linewidth=0.6, edgecolor="white")
            if w >= 7: a.text(x + w / 2, y, f"{w:.0f}%", fontsize=6.8, color=on[k], ha="center", va="center_baseline")
            x += w
        ticks.append(y); names.append(m["label"]); y -= 1.0
    y -= 0.25
top = 1.35; g = fig.add_axes([0.0, 0.0, 1.0, 1.0]); g.set_xlim(0, 100); g.set_ylim(0, 1); g.axis("off"); x = 1.0
for k, p in enumerate(D["parts"]):
    g.add_patch(plt.Rectangle((x, 0.944), 2.0, 0.034, color=col[k], linewidth=0)); t = g.text(x + 2.8, 0.961, p, fontsize=7, color=ink, va="center_baseline"); fig.canvas.draw()
    x = g.transData.inverted().transform((t.get_window_extent().x1, 0))[0] + 3.4
a.set_xlim(0, 100); a.set_ylim(y + 0.70, top + 0.45); a.set_xticks([]); a.set_yticks(ticks, names)
fig.savefig(SRC / "fig-loss.pdf")
if len(sys.argv) > 1: fig.savefig(sys.argv[1], dpi=260)
