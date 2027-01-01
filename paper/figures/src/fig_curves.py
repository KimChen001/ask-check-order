"""Draw fig-curves.pdf (full width, replenishment, ten models) and fig-curves-cargo.pdf (appendix, eight models): share of facts a model pays for, by what the answer is worth relative to its price."""
import json, sys
from pathlib import Path
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
SRC = Path(__file__).resolve().parent; D = json.loads((SRC / "worth-curves.json").read_text(encoding="utf-8"))
plt.rcParams.update({"font.family": "Times New Roman", "mathtext.fontset": "stix", "font.size": 7.5, "axes.linewidth": 0.5, "xtick.major.width": 0.5, "ytick.major.width": 0.5, "xtick.major.size": 2, "ytick.major.size": 2,
    "axes.spines.top": False, "axes.spines.right": False, "pdf.fonttype": 42})
ink, muted, plan = "#1F1F1F", "#5F5F5F", "#9AA3A8"; COL = {"T": "#6DB9C1", "P": "#1B7F8C", "F": "#0B3954"}; TXT = {"T": "#3E929B", "P": "#14626E", "F": "#0B3954"}; NAME = {"T": "text", "P": "+ odds", "F": "+ costs"}; r0 = lambda x: f"{int(x + 0.5 + 1e-9)}"
DASH = (0, (2.2, 1.5))                         # the planner told the odds
def draw(dom, models, ncol, W, file, extra=False):
    nrow = -(-(len(models) + extra) // ncol); TOP, PH, TITLE, BOT, LEFT, GAP = 0.18, 0.64, 0.345, 0.32, 0.36, 0.14; H = TOP + nrow * (PH + TITLE) + BOT; fig = plt.figure(figsize=(W, H)); pw = (W - LEFT - (ncol - 1) * GAP - 0.02) / ncol
    for i, m in enumerate(models):
        r, c = divmod(i, ncol); a = fig.add_axes([(LEFT + c * (pw + GAP)) / W, 1 - (TOP + r * (PH + TITLE) + TITLE + PH) / H, pw / W, PH / H]); a.set_xlim(-0.35, 6.35); a.set_ylim(-4, 104)
        a.axvspan(3.5, 6.35, color="#F1F4F5", linewidth=0, zorder=0); a.plot(range(7), D[dom]["T"]["paid"]["planner"], color=plan, linewidth=3.2, solid_capstyle="round", zorder=1); a.plot(range(7), D[dom]["P"]["paid"]["planner"], color="#7C868C", linewidth=1.3, linestyle=DASH, zorder=1.5)
        for k in "TPF": a.plot(range(7), D[dom][k]["paid"][m], color=COL[k], linewidth=1.25, marker="o", markersize=2.5, markeredgewidth=0, zorder={"T": 4, "P": 3, "F": 2}[k])
        a.set_yticks([0, 50, 100], ["0", "50", "100"] if c == 0 else []); a.set_xticks([0, 1.5, 2.5, 3.5, 4.5, 5.5], ["0", "¼", "½", "1", "2", "4"] if i + ncol >= len(models) else []); a.tick_params(labelsize=7, pad=1.5, colors=ink)
        a.text(0, 1.32, m, transform=a.transAxes, fontsize=7.8, fontweight="bold", va="center", ha="left", color=ink)
        x = 0.0
        for t, col in [("AUC ", muted)] + [y for k in "TPF" for y in ((r0(D[dom][k]["auc"][m]), TXT[k]), ("  ", ink))][:-1]:
            u = a.text(x, 1.12, t, transform=a.transAxes, fontsize=7.2, va="center", ha="left", color=col, fontweight="normal" if col == muted else "bold"); fig.canvas.draw(); x = a.transAxes.inverted().transform((u.get_window_extent().x1, 0))[0] + (0.02 if t.strip() else 0.05)
    g = fig.add_axes([0, 0, 1, 1]); g.set_xlim(0, W); g.set_ylim(H, 0); g.axis("off"); g.text((LEFT + W) / 2, H - 0.075, "What the answer is worth, as a multiple of its price (shaded: worth its price)", fontsize=7.8, ha="center", va="center", color=ink)
    g.text(0.065, TOP + nrow * (PH + TITLE) / 2 + 0.14, "Facts paid for (%)", fontsize=7.8, rotation=90, ha="center", va="center", color=ink); x = LEFT
    for lab, col, lw, mk in [("exact planner: text", plan, 3.2, None), ("+ odds", "#7C868C", 1.3, "dash")] + [({"T": "model: text", "P": "+ odds", "F": "+ costs"}[k], COL[k], 1.25, "o") for k in "TPF"]:
        g.plot([x, x + 0.2], [0.085] * 2, color=col, linewidth=lw, marker=None if mk == "dash" else mk, markersize=2.5, markeredgewidth=0, linestyle=DASH if mk == "dash" else "-"); t = g.text(x + 0.26, 0.085, lab, fontsize=7.8, va="center", color=ink); fig.canvas.draw(); x = g.transData.inverted().transform((t.get_window_extent().x1, 0))[0] + 0.24
    fig.savefig(SRC / file); print(file, f"{W} x {H:.2f} in"); return fig
REP = ["GPT-6.3 Astra", "GPT-6.2 Sol", "Claude Opus 5.6", "Claude Opus 5.5", "Claude Sonnet 5.5", "DeepSeek V4.1 Flash", "Gemma 4 31B", "Qwen3.6-27B", "GLM-4.7-Flash", "Qwen3-4B"]
a = draw("replenishment", REP, 5, 6.75, "fig-curves.pdf"); b = draw("air cargo", [m for m in REP if m in D["air cargo"]["T"]["paid"]], 4, 6.75, "fig-curves-cargo.pdf")
if len(sys.argv) > 1: a.savefig(sys.argv[1], dpi=230); b.savefig(sys.argv[1].replace(".png", "-cargo.png"), dpi=230)
