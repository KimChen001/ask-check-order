"""Draw fig-teaser.pdf (single column, page 1): one test request, and which kinds of facts each method pays for."""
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
PAL = ("#A3D2D6", "#1B7F8C", "#0B3954")      # one hue, light to dark: the darker, the worse the purchase
good, bad, none = PAL
goodt, badt, nonet = "#4B9DA5", "#14626E", "#0B3954"            # the same hue, for text
H = 3.08
fig = plt.figure(figsize=(3.25, H))
Y = lambda f: 1 - (1 - f) * 3.05 / H      # positions kept in inches from the top
X, W = 0.375, 0.41
# (a) one request
fig.text(0.0, Y(0.9802), "(a) One example: which questions are worth paying for?", fontsize=8, fontweight="bold", va="center")
fig.text(0.0, Y(0.9234), D["quote"], fontsize=7.2, style="italic", va="center", color=ink)
a = fig.add_axes([X, Y(0.6889), W, 0.1533 * 3.05 / H])
R = D["facts"]
for y, r in zip((2, 1, 0), R):
    ok = r["value"] >= r["price"]
    a.barh(y, r["value"], height=0.56, color=good if ok else bad)
    a.plot([r["price"]] * 2, [y - 0.42, y + 0.42], color=ink, linewidth=1.4, solid_capstyle="butt")
    a.text(1.05, y, r["bought"], transform=a.get_yaxis_transform(), fontsize=7.5, va="center_baseline", color=goodt if ok else badt,
           fontweight="bold")
a.text(1.05, 2.95, "models", transform=a.get_yaxis_transform(), fontsize=7, color=muted, va="center_baseline")
a.text(R[0]["price"], 2.95, "cost", fontsize=7, color=muted, va="center_baseline", ha="center")
a.text(R[1]["price"], 2.95, "", fontsize=7)
a.set_yticks([2, 1, 0], [r["label"] for r in R]); a.set_ylim(-0.5, 2.5); a.set_xlim(0, 0.45)
a.set_xticks([0, .1, .2, .3, .4], ["0", "0.1", "0.2", "0.3", "0.4"]); a.tick_params(axis="x", labelsize=6.5, pad=1.5)
fig.text(0.985, Y(0.6141), "bar: how much the answer improves the order;  line: what asking costs", fontsize=7, ha="right", va="center")
# (b) share of the facts of each kind that a method pays for
fig.text(0.0, Y(0.5203), "(b) All 1,000 requests: which facts do models pay for?", fontsize=8, fontweight="bold", va="center")
rows = D["bought"]; n = len(rows)      # grouped: references, then by provider, newest first
ys = [n - 1 - i + 0.24 * (4 - r["group"]) for i, r in enumerate(rows)]
top, w, box = ys[0] + 1.02, 0.122, [X, 0.0, 0.475, Y(0.4725)]
gap = (box[2] - 3 * w) / 2
for k, (kind, head, col, tc) in enumerate((("worth", "worth it", good, goodt), ("overpriced", "overpriced", bad, badt), ("useless", "useless", none, nonet))):
    b = fig.add_axes([X + k * (w + gap), 0.0, w, box[3]])
    for y, r in zip(ys, rows):
        v = 100 * r["paid"][kind] / D["kinds"][kind]; inside = v > 55
        b.barh(y, 100, height=0.74, color="#F1F3F4", linewidth=0)
        b.barh(y, v, height=0.74, color=col, linewidth=0)
        b.text(v - 4 if inside else v + 4, y, f"{v:.0f}%", ha="right" if inside else "left", va="center_baseline", fontsize=7,
               color="white" if inside and k else ink)
    b.text(50, top, head, fontsize=7.2, color=tc, fontweight="bold", va="center_baseline", ha="center")
    b.set_xlim(0, 100); b.set_ylim(-0.45, top + 0.3); b.set_xticks([]); b.spines["bottom"].set_visible(False)
    b.set_yticks(ys if k == 0 else [], [r["label"] for r in rows] if k == 0 else [])
z = fig.add_axes(box, frameon=False); z.set_xticks([]); z.set_yticks([]); z.set_ylim(-0.45, top + 0.3)
for y, r in zip(ys, rows):
    z.text(1.29, y, f"{100 * r['cost']:.2f}%", transform=z.get_yaxis_transform(), ha="right", va="center_baseline", fontsize=7.5, color=ink, fontweight="bold")
z.text(1.31, top, "total cost", transform=z.get_yaxis_transform(), fontsize=7.2, color=ink, fontweight="bold", va="center_baseline", ha="right")
fig.savefig(SRC.parent / "fig-teaser.pdf")
if len(sys.argv) > 1: fig.savefig(sys.argv[1], dpi=260)
