"""Draw fig-money.pdf (single column): air cargo, what an episode costs in the three runs: lost by the plan, spent on answers worth their price, spent on answers not worth it."""
import json, sys
from pathlib import Path
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
SRC = Path(__file__).resolve().parent; D = json.loads((SRC / "what-money-buys.json").read_text(encoding="utf-8"))
plt.rcParams.update({"font.family": "Times New Roman", "mathtext.fontset": "stix", "font.size": 7.5, "axes.linewidth": 0.5, "ytick.major.size": 0, "axes.spines.top": False, "axes.spines.right": False, "axes.spines.left": False,
    "axes.spines.bottom": False, "pdf.fonttype": 42})
ink, muted, lost, good, bad, badt = "#1F1F1F", "#5F5F5F", "#D0D5D8", "#A3D2D6", "#1B7F8C", "#14626E"
ms = list(D["T"]); n = len(ms); ROW, TOP, H = 0.123, 0.300, 0.300 + n * 0.123 + 0.05; fig = plt.figure(figsize=(3.25, H)); up = lambda x: 1 - x / H      # x: inches from the top
XL, PW, GAP, CAP = 0.272, 0.232, 0.014, 40; r1 = lambda x: f"{int(10 * x + 0.5 + 1e-9) / 10:.1f}"
for x, col, t, b in ((0.0, lost, "lost by the plan", 0), (0.285, good, "answers worth it", 0), (0.575, bad, "overpriced answers", 1)):
    fig.text(x, up(0.06), "■", fontsize=8, color=col, va="center", family="DejaVu Sans"); fig.text(x + 0.036, up(0.06), t, fontsize=7.4, va="center", color=badt if b else ink, fontweight="bold" if b else "normal")
for k, (c, name) in enumerate(zip("TPF", ("text only", "+ odds", "+ costs"))):
    x0 = XL + k * (PW + GAP); a = fig.add_axes([x0, up(TOP) - n * ROW / H, PW, n * ROW / H]); a.set_xlim(0, CAP); a.set_ylim(-0.5, n - 0.5); a.set_xticks([]); fig.text(x0, up(0.225), name, fontsize=7.6, fontweight="bold", va="center", color=ink)
    for i, m in enumerate(ms):
        y = n - 1 - i - (0.0 if i == 0 else 0.12); left = 0; tot = sum(D[c][m]); cut = max(0, tot - CAP); assert cut < D[c][m][0]      # a bar over the cap is broken in its first, gray part; the other two keep their scale
        for v, col in zip((D[c][m][0] - cut, *D[c][m][1:]), (lost, good, bad)):
            if v > 0: a.barh(y, v, left=left, height=0.74, color=col, linewidth=0, zorder=2)
            left += v
        if cut: g = D[c][m][0] - cut; a.plot([g * 0.74, g * 0.86], [y - 0.48, y + 0.48], color="white", linewidth=1.5, zorder=3, clip_on=False)
        a.text(0.36 * (D[c][m][0] - cut) if cut else tot + 0.9, y, r1(tot), fontsize=7, va="center_baseline", ha="center" if tot > CAP else "left", color=ink, fontweight="bold", zorder=4)
    a.set_yticks([n - 1 - i - (0.0 if i == 0 else 0.12) for i in range(n)] if k == 0 else [], ["Exact planner" if m == "planner" else m for m in ms] if k == 0 else []); a.tick_params(axis="y", labelsize=7.4, pad=2)
fig.savefig(SRC.parent / "fig-money.pdf"); fig.savefig(SRC / "fig-money.pdf"); print("height", round(H, 3))
if len(sys.argv) > 1: fig.savefig(sys.argv[1], dpi=300)
