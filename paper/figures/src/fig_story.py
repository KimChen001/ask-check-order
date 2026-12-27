"""Draw fig-story.pdf: where each model's loss goes and what information removes (Appendix C), and write the numbers of
fig-paying.pdf (Figure 3).

    python fig_story.py            collect from the result files if they are present, then draw
    python fig_story.py --draw     draw from story-test-main.json only

(a) Text-condition excess cost over the oracle by decision (Proposition 1), as shares, for the ten models; the questions
    and checks that could change the order but are worth less than their price (exploratory class (b), Appendix voi) are
    highlighted. At the right the excess itself (Table decomp, sum of parts).
(b) Share of the text gap removed by the probabilities and the table, (m_T - m_F) / (m_T - m_O) = 1 - use / gap
    (Table split). DeepSeek V4.1 Flash is left out: 31 of its full-table episodes hit the reply limit before ordering,
    so its consequence part is negative.
"pay" in the JSON: in the 621 main-test scenarios in which nothing is worth its price at the opening message, the share
    in which each model pays for at least one question or check, in text, with the probabilities and with the full table
    (exploratory, Table restraint); drawn by fig_paying.py.

Sources (none of them is tracked except restraint-test-main.json; story-test-main.json keeps the numbers read and the
SHA-256 of every file): the frozen T1 analysis (results-T1-primary-2026-12-13.json, five registered models) and its
Flash, GPT-6.3 Astra and Claude Opus 5.6 counterparts (results-T1-flash-2026-12-13.json,
results-T1-astra-2026-12-20.json, results-T1-opus56-2026-12-23.json), all from the experiment session; the exploratory
value classes (outputs/voiclass/voiclass-TPF-api.json, voiclass-TPF-astra.json and voiclass-TPF-opus56.json, the same
classify_qc.py); the restraint counts (restraint-test-main.json). The loss and pay rows of the four open models come
from the anonymous package's tables decisions.csv, step_classes.csv and paying.csv, which reproduce the API models'
rows too. Gemma 4 31B's split is on ORCD only (eval-runs-v2-test-main-20261218-063551.json, SHA-256 f9f438a6...); its
two numbers are copied from the experiment session's note results-gemma-1000-2026-12-18.md and marked as such.
GLM-4.7-Flash's come from the frozen ia_eval on its copied records and are marked too. Nothing here runs a model or
reads a scenario.
"""

from __future__ import annotations

import csv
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
PACKAGE = ROOT.parent / "anon-release" / "out" / "ask-check-order" / "results" / "tables"
DECISIONS, CLASSES, PAYING = (PACKAGE / f"{n}.csv" for n in ("decisions", "step_classes", "paying"))

API = [("Claude Opus 5.5", "opus-test"), ("Claude Opus 5.6", "opus56-test"), ("Claude Sonnet 5.5", "sonnet-test"),
       ("GPT-6.2 Sol", "psol62q-test"),
       ("GPT-6.3 Astra", "astra-test"), ("DeepSeek V4.1 Flash", "dsf41-test")]
SPLIT = [("Claude Opus 5.5", "opus-test"), ("Claude Opus 5.6", "opus56-test"), ("Claude Sonnet 5.5", "sonnet-test"),
         ("GPT-6.2 Sol", "psol62q-test"),
         ("GPT-6.3 Astra", "astra-test"), ("Qwen3.6-27B", "pre27b-test"), ("Qwen3-4B", "pre4b-test")]
OPEN = [("Gemma 4 31B", "gem31b-test"), ("GLM-4.7-Flash", "glm47f-test"), ("Qwen3.6-27B", "pre27b-test"),
        ("Qwen3-4B", "pre4b-test")]
ORDER = ["astra-test", "psol62q-test", "opus56-test", "opus-test", "sonnet-test", "dsf41-test", "gem31b-test",
         "glm47f-test", "pre27b-test", "pre4b-test"]          # as in fig_teaser.py
GEMMA = {"label": "Gemma 4 31B", "gap": 0.0531, "use": 0.0052,
         "source": "results-gemma-1000-2026-12-18.md (eval-runs-v2-test-main-20261218-063551.json, sha f9f438a6...)"}
GLM = {"label": "GLM-4.7-Flash", "gap": 0.27133180236711774, "use": 0.13596382581214728,
       "source": "frozen ia_eval on the 3,000 records copied from ORCD, 2026-12-26 (writing session, glm-2026-12-26/out)"}


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def rows(path: Path) -> list[dict]:
    with open(path, encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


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
    dec = {r["Model"]: r for r in rows(DECISIONS)}
    cls = {r["Model"]: float(r["Loss a / b / c"].split("/")[1]) for r in rows(CLASSES)}
    paid = {(r["Method"], r["Condition"]): float(r["Nothing worth it"]) for r in rows(PAYING)}
    n0 = pay[0]["scenarios"]
    for r in loss:                                            # the package gives the API models' rows as well
        assert abs(float(dec[r["label"]]["Questions and checks"]) * cls[r["label"]] - r["below_price"]) < 1e-4, r
    for r in pay:
        assert all(abs(paid[r["label"], c] / 100 - x) < 6e-5 for c, x in zip("TPF", r["rates"])), r
    for label, tag in OPEN:
        d = {k: float(v) for k, v in dec[label].items() if k != "Model"}
        below = d["Questions and checks"] * cls[label]
        loss.append({"label": label, "tag": tag, "below_price": below, "other_qc": d["Questions and checks"] - below,
                     "wrong_basis": d["Wrong bases"], "early_fail": d["Early orders"] + d["Failures"],
                     "sum": d["Sum of parts"]})
        pay.append({"label": label, "tag": tag,
                    "rates": [round(paid[label, c] / 100 * n0) / n0 for c in "TPF"], "scenarios": n0})
    loss.sort(key=lambda r: ORDER.index(r["tag"]))
    pay.sort(key=lambda r: ORDER.index(r["tag"]))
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
        "note": "Numbers drawn in fig-story.pdf (loss, removed) and fig-paying.pdf (pay); written by fig_story.py. "
                "loss and pay are exploratory.",
        "loss": loss, "pay": pay, "text_prior_oracle_pay": res["OracleTextPrior"]["restraint"]["pay_rate"],
        "removed": removed,
        "sources": {p.name: sha(p) for p in (PRIMARY, FLASH, ASTRA, OPUS56, VOICLASS, VOICLASS_ASTRA,
                                                   VOICLASS_OPUS56, RESTRAINT, DECISIONS, CLASSES, PAYING)},
    }


def draw(data: dict) -> None:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.patches import Patch

    plt.rcParams.update({
        "font.family": "Times New Roman", "mathtext.fontset": "stix", "font.size": 7,
        "axes.titlesize": 7.5, "axes.labelsize": 7, "xtick.labelsize": 6.5, "ytick.labelsize": 7,
        "axes.linewidth": 0.5, "xtick.major.width": 0.5, "ytick.major.width": 0.5,
        "xtick.major.size": 2, "ytick.major.size": 0, "axes.spines.top": False, "axes.spines.right": False,
        "pdf.fonttype": 42, "ps.fonttype": 42, "legend.fontsize": 6.5, "legend.frameon": False,
        "axes.titlelocation": "left", "axes.titlepad": 4,
    })
    ink, muted = "#1F1F1F", "#5F5F5F"
    acc = "#1B7F8C"  # as in fig_teaser.py
    g1, g2, g3 = "#0B3954", "#A3D2D6", "#DCE5E8"

    fig = plt.figure(figsize=(6.75, 2.35))
    a = fig.add_axes([0.135, 0.27, 0.40, 0.63])
    c = fig.add_axes([0.735, 0.27, 0.245, 0.63])

    # (a) where the loss goes, as shares of each model's excess cost
    rows = data["loss"]
    ys = list(range(len(rows)))[::-1]
    for y, r in zip(ys, rows):
        left, total = 0.0, r["below_price"] + r["other_qc"] + r["wrong_basis"] + r["early_fail"]
        for v, col in ((r["below_price"], acc), (r["other_qc"], g3), (r["wrong_basis"], g2), (r["early_fail"], g1)):
            a.barh(y, v / total, left=left, height=0.66, color=col, edgecolor="white", linewidth=0.6)
            left += v / total
        share = r["below_price"] / r["sum"]
        a.text(share / 2, y, f"{share:.0%}", ha="center", va="center", color="white", fontsize=6.5)
        a.text(1.10, y, f"{r['sum']:.3f}", ha="right", va="center", color=ink, fontsize=6.5)
    a.text(1.10, len(rows) - 0.35, "excess", ha="right", va="bottom", color=muted, fontsize=6.5)
    a.set_yticks(ys, [r["label"] for r in rows])
    a.set_xlim(0, 1.0); a.set_ylim(-0.6, len(rows) - 0.4)
    a.set_xticks([0, .25, .5, .75, 1], ["0", "25%", "50%", "75%", "100%"])
    a.set_xlabel("share of the excess cost over the oracle, text")
    a.spines["left"].set_visible(False)
    a.set_title("(a) Where the loss goes", x=-0.33)
    fig.legend(handles=[Patch(color=acc, label="questions, checks worth less than their price"),
                        Patch(color=g3, label="other questions, checks"),
                        Patch(color=g2, label="wrong bases"), Patch(color=g1, label="early orders, failures")],
               loc="lower left", bbox_to_anchor=(0.012, -0.015), ncol=4, handlelength=1, columnspacing=1.2,
               handletextpad=0.4)

    # (b) what information removes
    rows = data["removed"]
    ys = list(range(len(rows)))[::-1]
    for y, r in zip(ys, rows):
        c.barh(y, r["removed"], height=0.66, color=g2, edgecolor="white", linewidth=0.5)
        c.text(r["removed"] - 0.02, y, f"{r['removed']:.0%}", ha="right", va="center", color=ink, fontsize=6.5)
    c.set_yticks(ys, [r["label"] for r in rows])
    c.set_xlim(0, 1.0); c.set_ylim(-0.6, len(rows) - 0.4)
    c.set_xticks([0, .5, 1], ["0", "50%", "100%"])
    c.set_xlabel("share of the text gap removed by\nthe probabilities and the table")
    c.spines["left"].set_visible(False)
    c.set_title("(b) What information removes", x=-0.5)

    fig.savefig(FIG / "fig-story.pdf")
    if "--png" in sys.argv:
        fig.savefig(sys.argv[sys.argv.index("--png") + 1], dpi=300)
    plt.close(fig)


if __name__ == "__main__":
    if "--draw" not in sys.argv and all(p.exists() for p in (PRIMARY, FLASH, ASTRA, OPUS56, VOICLASS, VOICLASS_ASTRA,
                                                        VOICLASS_OPUS56, RESTRAINT, DECISIONS, CLASSES,
                                                        PAYING)):
        DATA.write_text(json.dumps(collect(), indent=1) + "\n", encoding="utf-8")
    draw(json.loads(DATA.read_text(encoding="utf-8")))
    print("wrote", FIG / "fig-story.pdf")
