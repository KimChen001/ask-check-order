"""Draw fig-ratio.pdf (single column): what each model spends on answers not worth their price, relative to the exact planner with the same information; 95% intervals, the range over other versions of the planner, and against how many
of them the model spends reliably more. Data: ratio-to-planner.json (make_ratio_data.py)."""
import json, sys
from pathlib import Path
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
SRC = Path(__file__).resolve().parent; D = json.loads((SRC / "ratio-to-planner.json").read_text(encoding="utf-8"))
plt.rcParams.update({"font.family": "Times New Roman", "mathtext.fontset": "stix", "font.size": 7.5, "axes.linewidth": 0.5, "xtick.major.width": 0.5, "xtick.major.size": 2, "ytick.major.size": 0,
    "axes.spines.top": False, "axes.spines.right": False, "axes.spines.left": False, "pdf.fonttype": 42})
ink, muted, grid = "#1F1F1F", "#5F5F5F", "#B9C0C4"; COL = {"T": "#6DB9C1", "P": "#1B7F8C"}; W, H, TOP, BOT = 3.25, 1.83, 0.30, 0.29; PW = 0.80
M = list(D["T"]); ys = [len(M) - 1 - k + (0.35 if k < 5 else 0) for k in range(len(M))]
fig = plt.figure(figsize=(W, H)); g = fig.add_axes([0, 0, 1, 1]); g.set_xlim(0, W); g.set_ylim(H, 0); g.axis("off")
for c, x0, name in (("T", 1.04, "text only"), ("P", 2.18, "+ odds")):
    a = fig.add_axes([x0 / W, BOT / H, PW / W, (H - TOP - BOT) / H]); a.set_xscale("log", base=2); a.set_xlim(0.5, 80); a.set_ylim(-0.6, ys[0] + 0.55); a.minorticks_off(); a.set_xticks([1, 4, 16, 64], ["1", "4", "16", "64"]); a.tick_params(axis="x", labelsize=7, pad=1.5, colors=ink)
    a.axvline(1, color="#39444A", linewidth=0.7, linestyle=(0, (2.2, 1.5)), zorder=1)
    for y, m in zip(ys, M):
        r = D[c][m]; a.plot([r["range"][0], min(r["range"][1], 80)], [y, y], color=grid, linewidth=1.0, zorder=2, solid_capstyle="butt"); a.plot(r["ratio"][1:], [y, y], color=COL[c], linewidth=4.4, zorder=3, solid_capstyle="butt"); a.plot([r["ratio"][0]] * 2, [y - 0.36, y + 0.36], color="white", linewidth=1.0, zorder=4, solid_capstyle="butt")
        a.text(1.23, y, str(r["above"]), transform=a.get_yaxis_transform(), fontsize=7.2, ha="right", va="center_baseline", color=ink if r["above"] == D["versions"][c] else muted, fontweight="bold" if r["above"] == D["versions"][c] else "normal")
    a.set_yticks(ys, M if c == "T" else []); a.tick_params(axis="y", labelsize=7.4, pad=3)
    g.text(x0, 0.20, name, fontsize=7.8, fontweight="bold", va="center", color=ink); g.text(x0 + 1.23 * PW, 0.20, f"of {D['versions'][c]}", fontsize=7, va="center", ha="right", color=muted)
g.text(0.0, 0.06, "Spent on overpriced answers, relative to the planner", fontsize=7.8, fontweight="bold", va="center", color=ink)
g.text(1.04 + (1.14 + PW) / 2, H - 0.055, "times the planner's spending", fontsize=7.4, ha="center", va="center", color=ink)
fig.savefig(SRC / "fig-ratio.pdf"); print("height", H)
if len(sys.argv) > 1: fig.savefig(sys.argv[1], dpi=300)
