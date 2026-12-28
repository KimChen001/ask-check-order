"""Draw fig-teaser.pdf (single column, page 1): one test request, and what each method spends on answers not worth their price in the three runs."""
import json, sys
from pathlib import Path
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
SRC = Path(__file__).resolve().parent
D = json.loads((SRC / "teaser-test-main.json").read_text(encoding="utf-8"))
plt.rcParams.update({"font.family": "Times New Roman", "mathtext.fontset": "stix", "font.size": 7.5, "axes.linewidth": 0.5,
    "xtick.major.width": 0.5, "xtick.major.size": 2, "ytick.major.size": 0, "axes.spines.top": False,
    "axes.spines.right": False, "axes.spines.left": False, "pdf.fonttype": 42})
ink, muted = "#1F1F1F", "#5F5F5F"
good, bad = "#A3D2D6", "#1B7F8C"      # one hue: light, worth its price; dark, not worth it
goodt, badt = "#4B9DA5", "#14626E"      # the same hue, for text
WID, H = 3.25, 3.08
fig = plt.figure(figsize=(WID, H))
Y = lambda f: 1 - (1 - f) * 3.05 / H      # positions kept in inches from the top
X, W = 0.375, 0.41
# (a) one request
fig.text(0.0, Y(0.9802), "(a) One request: which answers are worth paying for?", fontsize=8, fontweight="bold", va="center")
fig.text(0.0, Y(0.9234), D["quote"], fontsize=7.2, style="italic", va="center", color=ink)
a = fig.add_axes([X, Y(0.6889), W, 0.1533 * 3.05 / H])
R = D["facts"]
for y, r in zip((2, 1, 0), R):
    ok = r["value"] >= r["price"]
    a.barh(y, r["value"], height=0.56, color=good if ok else bad)
    a.plot([r["price"]] * 2, [y - 0.42, y + 0.42], color=ink, linewidth=1.4, solid_capstyle="butt")
    a.text(1.05, y, r["bought"], transform=a.get_yaxis_transform(), fontsize=7.5, va="center_baseline", color=goodt if ok else badt, fontweight="bold")
a.text(1.05, 2.95, "models", transform=a.get_yaxis_transform(), fontsize=7, color=muted, va="center_baseline")
a.text(R[0]["price"], 2.95, "cost", fontsize=7, color=muted, va="center_baseline", ha="center")
a.set_yticks([2, 1, 0], [r["label"] for r in R]); a.set_ylim(-0.5, 2.5); a.set_xlim(0, 0.45)
a.set_xticks([0, .1, .2, .3, .4], ["0", "0.1", "0.2", "0.3", "0.4"]); a.tick_params(axis="x", labelsize=6.5, pad=1.5)
fig.text(0.985, Y(0.6141), "bar: what the answer is expected to save;  line: what asking costs", fontsize=7, ha="right", va="center")
# (b) spending on answers not worth their price, by run
fig.text(0.0, Y(0.5203), "(b) All 1,000 requests: spent on overpriced answers", fontsize=8, fontweight="bold", va="center")
fig.text(0.350, Y(0.4735), "% of the best order's cost", fontsize=7, va="center", ha="right", color=muted)
rows = D["not_worth"]; n = len(rows)
ys = [n - 1 - i + 0.28 * (4 - r["group"]) for i, r in enumerate(rows)]
CAP, TOP, LEFT, GAP = 8, Y(0.4470), 0.375, 0.026; w = (1 - LEFT - 2 * GAP) / 3
for k, (c, name) in enumerate((("T", "text only"), ("P", "+ odds"), ("F", "+ costs"))):
    b = fig.add_axes([LEFT + k * (w + GAP), 0.0, w, TOP]); b.set_xlim(0, CAP * 1.02); b.set_ylim(-0.5, ys[0] + 0.5); b.set_xticks([]); b.spines["bottom"].set_visible(False)
    fig.text(LEFT + k * (w + GAP), Y(0.4735), name, fontsize=7.6, va="center", ha="left", color=ink, fontweight="bold")
    ref = 100 * rows[0][c]; b.plot([ref, ref], [-0.45, ys[0]], color="#39444A", linewidth=0.7, linestyle=(0, (2.2, 1.5)), zorder=3); b.plot([0, 0], [-0.45, ys[0] + 0.42], color="#C3C8CB", linewidth=0.5, zorder=0)
    for y, r in zip(ys, rows):
        v = 100 * r[c]; pl = r["group"] == 0; b.barh(y, min(v, CAP), height=0.74, color="#AEB5B9" if pl else bad, linewidth=0, zorder=2); t = f"{int(10 * v + 0.5 + 1e-9) / 10:.1f}"
        if v > 5: b.text((ref + (0.80 * CAP if v > CAP else v)) / 2, y, t, ha="center", va="center_baseline", fontsize=7, color="white", fontweight="bold", zorder=4)
        else: b.text(max(v, ref if v > 0.7 * ref and v < ref + 0.3 else 0) + 0.35, y, t, ha="left", va="center_baseline", fontsize=7, color=ink if pl else badt, fontweight="bold", zorder=4)
        if v > CAP: b.plot([CAP * 0.80, CAP * 0.87], [y - 0.5, y + 0.5], color="white", linewidth=1.6, zorder=3)
    b.set_yticks(ys, [r["label"] for r in rows] if k == 0 else [])
fig.savefig(SRC.parent / "fig-teaser.pdf"); fig.savefig(SRC / "fig-teaser.pdf")
if len(sys.argv) > 1: fig.savefig(sys.argv[1], dpi=300)
