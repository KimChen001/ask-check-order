"""Draw fig-story.pdf: the main-text results figure (where the loss goes, paying when nothing is worth it, what
information removes).

    python fig_story.py            collect from the result files if they are present, then draw
    python fig_story.py --draw     draw from story-test-main.json only

(a) Text-condition excess cost over the oracle by decision (Proposition 1), for the six API models; the questions and
    checks that could change the order but are worth less than their price (exploratory class (b), Appendix voi) are
    highlighted, with their share of the excess.
(b) In the 621 main-test scenarios in which nothing is worth its price at the opening message, the share in which each
    API model pays for at least one question or check, in text, with the probabilities and with the full table; the
    text-prior oracle as a reference line (exploratory, Table restraint).
(c) Share of the text gap removed by the probabilities and the table, (m_T - m_F) / (m_T - m_O) = 1 - use / gap
    (Table split). DeepSeek V4.1 Flash is left out: 31 of its full-table episodes hit the reply limit before ordering,
    so its consequence part is negative.

Sources (none of them is tracked except restraint-test-main.json; story-test-main.json keeps the numbers read and the
SHA-256 of every file): the frozen T1 analysis (results-T1-primary-2026-12-13.json, five registered models) and its
Flash, GPT-6.3 Astra and Claude Opus 5.6 counterparts (results-T1-flash-2026-12-13.json,
results-T1-astra-2026-12-20.json, results-T1-opus56-2026-12-23.json), all from the experiment session; the exploratory value classes (outputs/voiclass/voiclass-TPF-api.json,
voiclass-TPF-astra.json and voiclass-TPF-opus56.json, the same classify_qc.py); the restraint counts (restraint-test-main.json). Gemma 4 31B's split is on
ORCD only (eval-runs-v2-test-main-20261218-063551.json, SHA-256 f9f438a6...); its two numbers are copied from the
experiment session's note results-gemma-1000-2026-12-18.md and marked as such. GLM-4.7-Flash's come from the frozen
ia_eval on its copied records and are marked too. Nothing here runs a model or reads a
scenario.
"""

from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

SRC = Path(__file__).resolve().parent
FIG = SRC.parent
ROOT = FIG.parent.parent
NOTES = Path(r"C:\Users\chinc\AppData\Roaming\Claude\side-session-notes\local_d67f5b3c-ec05-45d1-90d2-a9b57a8bc10f")
PRIMARY = NOTES / "results-T1-primary-2026-12-13.json"
FLASH = NOTES / "results-T1-flash-2026-12-13.json"
ASTRA = NOTES / "results-T1-astra-2026-12-20.json"
OPUS56 = NOTES / "results-T1-opus56-2026-12-23.json"
VOICLASS = ROOT / "outputs" / "voiclass" / "voiclass-TPF-api.json"
VOICLASS_ASTRA = ROOT / "outputs" / "voiclass" / "voiclass-TPF-astra.json"
VOICLASS_OPUS56 = ROOT / "outputs" / "voiclass" / "voiclass-TPF-opus56.json"
RESTRAINT = SRC / "restraint-test-main.json"
DATA = SRC / "story-test-main.json"

API = [("Claude Opus 5.5", "opus-test"), ("Claude Opus 5.6", "opus56-test"), ("Claude Sonnet 5.5", "sonnet-test"),
       ("GPT-6.2 Sol", "psol62q-test"),
       ("GPT-6.3 Astra", "astra-test"), ("DeepSeek V4.1 Flash", "dsf41-test")]
SPLIT = [("Claude Opus 5.5", "opus-test"), ("Claude Opus 5.6", "opus56-test"), ("Claude Sonnet 5.5", "sonnet-test"),
         ("GPT-6.2 Sol", "psol62q-test"),
         ("GPT-6.3 Astra", "astra-test"), ("Qwen3.6-27B", "pre27b-test"), ("Qwen3-4B", "pre4b-test")]
GEMMA = {"label": "Gemma 4 31B", "gap": 0.0531, "use": 0.0052,
         "source": "results-gemma-1000-2026-12-18.md (eval-runs-v2-test-main-20261218-063551.json, sha f9f438a6...)"}
GLM = {"label": "GLM-4.7-Flash", "gap": 0.27133180236711774, "use": 0.13596382581214728,
       "source": "frozen ia_eval on the 3,000 records copied from ORCD, 2026-12-26 (writing session, glm-2026-12-26/out)"}


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def collect() -> dict:
    prim = json.loads(PRIMARY.read_text(encoding="utf-8"))
    flash = json.loads(FLASH.read_text(encoding="utf-8"))
    astra = json.loads(ASTRA.read_text(encoding="utf-8"))
    opus56 = json.loads(OPUS56.read_text(encoding="utf-8"))
    voi = json.loads(VOICLASS.read_text(encoding="utf-8"))["tags"]
    voi.update(json.loads(VOICLASS_ASTRA.read_text(encoding="utf-8"))["tags"])
    voi.update(json.loads(VOICLASS_OPUS56.read_text(encoding="utf-8"))["tags"])
    res = json.loads(RESTRAINT.read_text(encoding="utf-8"))["methods"]
    decomp = dict(prim["decomp_summary"]["overall"])
    decomp.update(flash["decomp_summary"]["overall"])
    decomp.update(astra["decomp_summary"]["overall"])
    decomp.update(opus56["decomp_summary"]["overall"])
    three = {t["t"]: t for t in prim["eval_summary"]["three_part"] + flash["eval_summary"]["three_part"]
             + astra["eval_summary"]["three_part"] + opus56["eval_summary"]["three_part"]}

    loss = []
    for label, tag in API:
        d = decomp[tag]
        below = voi[tag]["classes"]["b_below_price"]["loss_per_episode"]
        loss.append({"label": label, "tag": tag, "below_price": below,
                     "other_qc": d["asks_checks_mean"] - below, "wrong_basis": d["wrong_basis_mean"],
                     "early_fail": d["too_early_mean"] + d["failure_mean"], "sum": d["loss_sum_mean"]})
    pay = []
    for label, tag in API:
        pay.append({"label": label, "tag": tag,
                    "rates": [res[t]["restraint"]["pay_rate"] for t in (tag, tag + "-P", tag + "-F")],
                    "scenarios": res[tag]["restraint"]["scenarios"]})
    removed = []
    for label, tag in SPLIT:
        t = three[tag]
        removed.append({"label": label, "tag": tag, "gap": t["gap"], "use": t["parts"]["use"]["mean"],
                        "removed": 1 - t["parts"]["use"]["mean"] / t["gap"]})
    for m, tag in ((GEMMA, "gem31b-test"), (GLM, "glm47f-test")):
        removed.append({"label": m["label"], "tag": tag, "gap": m["gap"], "use": m["use"],
                        "removed": 1 - m["use"] / m["gap"], "copied_from": m["source"]})
    removed.sort(key=lambda r: -r["removed"])
    return {
        "note": "Numbers drawn in fig-story.pdf; written by fig_story.py. Panels (a) and (b) are exploratory.",
        "loss": loss, "pay": pay, "text_prior_oracle_pay": res["OracleTextPrior"]["restraint"]["pay_rate"],
        "removed": removed,
        "sources": {p.name: sha(p) for p in (PRIMARY, FLASH, ASTRA, OPUS56, VOICLASS, VOICLASS_ASTRA,
                                                   VOICLASS_OPUS56, RESTRAINT)},
    }


def draw(data: dict) -> None:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.lines import Line2D
    from matplotlib.patches import Patch

    plt.rcParams.update({
        "font.family": "Times New Roman", "mathtext.fontset": "stix", "font.size": 7,
        "axes.titlesize": 7.5, "axes.labelsize": 7, "xtick.labelsize": 6.5, "ytick.labelsize": 7,
        "axes.linewidth": 0.5, "xtick.major.width": 0.5, "ytick.major.width": 0.5,
        "xtick.major.size": 2, "ytick.major.size": 0, "axes.spines.top": False, "axes.spines.right": False,
        "pdf.fonttype": 42, "ps.fonttype": 42, "legend.fontsize": 6.5, "legend.frameon": False,
        "axes.titlelocation": "left", "axes.titlepad": 4,
    })
    ink, muted, grid = "#1F1F1F", "#5F5F5F", "#E6E6E6"
    acc = "#1B7F8C"  # as in fig_teaser.py
    g1, g2, g3 = "#0B3954", "#A3D2D6", "#DCE5E8"

    fig = plt.figure(figsize=(6.75, 2.3))
    gs = fig.add_gridspec(1, 3, width_ratios=[1.45, 1.0, 1.0], wspace=0.85)
    a, b, c = (fig.add_subplot(gs[i]) for i in range(3))

    # (a) where the loss goes
    rows = data["loss"]
    ys = list(range(len(rows)))[::-1]
    for y, r in zip(ys, rows):
        left = 0.0
        for v, col in ((r["below_price"], acc), (r["other_qc"], g3), (r["wrong_basis"], g2), (r["early_fail"], g1)):
            a.barh(y, v, left=left, height=0.55, color=col, edgecolor="white", linewidth=0.6)
            left += v
        share = f"{r['below_price'] / r['sum']:.0%}"
        if r["below_price"] >= 0.012:
            a.text(r["below_price"] / 2, y, share, ha="center", va="center", color="white", fontsize=6.5)
        else:                                # too narrow for the label: put it after the bar
            a.text(left + 0.0015, y, share, ha="left", va="center", color=ink, fontsize=6.5)
    a.set_yticks(ys, [r["label"] for r in rows])
    a.set_xlim(0, 0.085)
    a.set_xlabel("excess cost over the oracle, text")
    a.xaxis.grid(True, color=grid, linewidth=0.5); a.set_axisbelow(True)
    a.spines["left"].set_visible(False)
    a.set_title("(a) Where the loss goes")
    a.legend(handles=[Patch(color=acc, label="questions, checks worth\nless than their price"),
                      Patch(color=g3, label="other questions, checks"),
                      Patch(color=g2, label="wrong bases"), Patch(color=g1, label="early orders, failures")],
             loc="upper center", bbox_to_anchor=(0.42, -0.3), ncol=2, handlelength=1, columnspacing=0.8,
             handletextpad=0.4)

    # (b) paying when nothing is worth it
    rows = data["pay"]
    tpo = data["text_prior_oracle_pay"]
    ys = list(range(len(rows)))[::-1]
    b.axvline(tpo, color=muted, linestyle=(0, (2, 1.5)), linewidth=0.7)
    b.text(tpo + 0.01, len(rows) + 0.35, f"exact planner,\ntext + costs: {tpo:.0%}", fontsize=6,
           color=muted, va="top", bbox=dict(facecolor="white", edgecolor="none", pad=0.6))
    for y, r in zip(ys, rows):
        t, p, f = r["rates"]
        b.plot([f, t], [y, y], color=g3, linewidth=1.2, zorder=1)
        b.scatter([f], [y], s=14, color=g1, zorder=3, linewidth=0)
        b.scatter([p], [y], s=14, facecolor="white", edgecolor=g1, zorder=3, linewidth=0.8)
        b.scatter([t], [y], s=22, color=acc, zorder=4, linewidth=0)
    b.set_yticks(ys, [r["label"] for r in rows])
    b.set_xlim(-0.02, 0.53); b.set_ylim(-0.6, len(rows) + 0.35)
    b.set_xticks([0, .25, .5], ["0", "25%", "50%"])
    b.set_xlabel(f"share of the {rows[0]['scenarios']} scenarios with nothing\nworth its price in which the model pays")
    b.xaxis.grid(True, color=grid, linewidth=0.5); b.set_axisbelow(True)
    b.spines["left"].set_visible(False)
    b.set_title("(b) Paying when nothing is worth it")
    b.legend(handles=[Line2D([], [], marker="o", color="none", markerfacecolor=acc, markeredgewidth=0,
                             markersize=4.5, label="text"),
                      Line2D([], [], marker="o", color="none", markerfacecolor="white", markeredgecolor=g1,
                             markersize=4, label="+ probabilities"),
                      Line2D([], [], marker="o", color="none", markerfacecolor=g1, markeredgewidth=0, markersize=4,
                             label="+ table")],
             loc="upper center", bbox_to_anchor=(0.5, -0.42), ncol=3, handletextpad=0.1, columnspacing=0.8)

    # (c) what information removes
    rows = data["removed"]
    ys = list(range(len(rows)))[::-1]
    for y, r in zip(ys, rows):
        c.barh(y, r["removed"], height=0.6, color=g2, edgecolor="white", linewidth=0.5)
    c.plot([0.5, 0.5], [-0.6, len(rows) - 0.45], color=ink, linewidth=0.7, linestyle=(0, (4, 2)))
    c.text(0.5, len(rows) - 0.4, "half", fontsize=6.5, va="bottom", ha="center")
    c.set_yticks(ys, [r["label"] for r in rows])
    c.set_xlim(0, 1.05); c.set_ylim(-0.6, len(rows) + 0.2)
    c.set_xticks([0, .5, 1], ["0", "50%", "100%"])
    c.set_xlabel("share of the text gap removed by\nthe probabilities and the table")
    c.xaxis.grid(True, color=grid, linewidth=0.5); c.set_axisbelow(True)
    c.spines["left"].set_visible(False)
    c.set_title("(c) What information removes")

    fig.subplots_adjust(left=0.135, right=0.955, top=0.91, bottom=0.36)
    fig.savefig(FIG / "fig-story.pdf")
    if "--png" in sys.argv:
        fig.savefig(sys.argv[sys.argv.index("--png") + 1], dpi=300)
    plt.close(fig)


if __name__ == "__main__":
    if "--draw" not in sys.argv and all(p.exists() for p in (PRIMARY, FLASH, ASTRA, OPUS56, VOICLASS, VOICLASS_ASTRA,
                                                        VOICLASS_OPUS56, RESTRAINT)):
        DATA.write_text(json.dumps(collect(), indent=1) + "\n", encoding="utf-8")
    draw(json.loads(DATA.read_text(encoding="utf-8")))
    print("wrote", FIG / "fig-story.pdf")
