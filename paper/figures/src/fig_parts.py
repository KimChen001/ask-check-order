"""Write fig-parts.tex: where each prompted model's text-condition gap to the oracle comes from (Figure 3).

    python fig_parts.py [results files ...]   (default: results-T1-primary and results-T1-flash, 2026-12-13)

(a) The three-part split (Section 5): the share of the text gap T-O in the use part F-O, the consequence part P-F
    and the probability part T-P, with the 95% paired-bootstrap interval of the use share, and the gap itself.
(b) The same gap cut by decision (Proposition 1): questions and checks the oracle would not make, early orders,
    wrong bases, failures, as shares of their sum.

Every number is read from the experiment session's T1 results file, which is not tracked; its SHA-256 is written
into the generated .tex. Since 2026-12-13 that is the frozen primary analysis with all five registered models
(eval_summary.three_part and decomp_summary.overall), and the same frozen analysis of DeepSeek V4.1 Flash, added
later, in its own file of the same layout; the earlier descriptive file (sections B and C) is still read if given.
Models without results get an empty dashed bar. A model with a part of negative sign has shares outside 0..1,
which cannot be stacked: it gets a dashed bar that states its shares. Nothing here runs a model or reads a scenario.
"""

from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

SRC = Path(__file__).resolve().parent
NOTES = Path(r"C:\Users\chinc\AppData\Roaming\Claude\side-session-notes\local_d67f5b3c-ec05-45d1-90d2-a9b57a8bc10f")
DEFAULT = [NOTES / "results-T1-primary-2026-12-13.json", NOTES / "results-T1-flash-2026-12-13.json"]

# Display order, top to bottom: the frontier models, the open models, then the model added after the plan.
# (label, name in the descriptive file, text-condition run tag in the primary file)
MODELS = [("Claude Opus 5.5", "Opus 5.5", "opus-test"), ("Claude Sonnet 5.5", "Sonnet 5.5", "sonnet-test"),
          ("GPT-6.2 Sol", None, "psol62q-test"), ("Qwen3.6-27B", "Qwen3.6-27B", "pre27b-test"),
          ("Qwen3-4B", "Qwen3-4B", "pre4b-test"), ("DeepSeek V4.1 Flash", None, "dsf41-test")]

# Left to right from the oracle, as in Figure 1's schematic bar: use, consequence, probability.
PARTS_A = [("use", "use", "pUse"), ("consequence", "consequence", "pCon"), ("probability", "probability", "pPro")]
PARTS_B = [("asks_checks", "questions and checks", "dAsk"), ("too_early", "early orders", "dEarly"),
           ("wrong_basis", "wrong bases", "dBasis"), ("failure", "failures", "white")]
# Mid-tone fills, checked with the dataviz palette validator: lightness, chroma, and the colour-vision and
# normal-vision separation of adjacent segments all pass. The hues of (a) follow Figure 1 (blue use, green
# consequence, yellow probability). Every segment also has a dark outline, and failures are hatched.
COLOURS = {"pUse": "4F86D0", "pCon": "3FAF8F", "pPro": "E6A020",
           "dAsk": "8E7CC3", "dEarly": "F0954F", "dBasis": "C9719F"}

X0, W = 2.10, 4.85          # bar area: x from X0 to X0 + W (cm)
BAR, PITCH = 0.25, 0.305    # bar height and row pitch (cm); six models fit in the five-model figure's height
LABEL_MIN = 0.08            # print a share inside its segment only if it is at least this wide
HATCH = ", pattern=north east lines, pattern color=muted"


def pct(x: float) -> str:
    return f"{100 * x:.0f}\\%"


def legend(y: float, parts, tag: str) -> list[str]:
    """One row of swatches and names, laid out by TikZ so the widths are exact."""
    out, prev = [], None
    for j, (_, name, col) in enumerate(parts):
        pat = HATCH if col == "white" else ""
        at = f"(0,{y:.3f})" if prev is None else f"($({prev}.east)+(0.22,0)$)"
        out.append(f"\\node[anchor=west, minimum width=0.22cm, minimum height=0.15cm, inner sep=0pt, draw=ink, "
                   f"line width=0.4pt, fill={col}{pat}] ({tag}s{j}) at {at} {{}};")
        out.append(f"\\node[anchor=west, inner sep=0pt, font=\\sixhalf] ({tag}t{j}) at ($({tag}s{j}.east)+(0.06,0)$) "
                   f"{{{name}}};")
        prev = f"{tag}t{j}"
    return out


def bars(y_top: float, rows, parts, whisker=None, right=None) -> tuple[list[str], float]:
    """rows: list of (label, shares or None). Returns TikZ lines and the y of the lowest bar's bottom."""
    out = []
    y = y_top
    for i, (label, shares) in enumerate(rows):
        yb = y - BAR
        ym = yb + BAR / 2
        out.append(f"\\node[anchor=east, inner sep=0pt, font=\\sixhalf] at ({X0 - 0.08:.3f},{ym:.3f}) {{{label}}};")
        if shares is None or isinstance(shares, str):
            note = "awaiting runs" if shares is None else shares
            out.append(f"\\draw[draw=rule, line width=0.4pt, dash pattern=on 1.6pt off 1.2pt] ({X0:.3f},{yb:.3f}) "
                       f"rectangle ++({W:.3f},{BAR:.3f});")
            out.append(f"\\node[font=\\sixpt\\itshape, text=muted, inner sep=0pt] at ({X0 + W / 2:.3f},{ym:.3f}) "
                       f"{{{note}}};")
        else:
            x = X0
            for (key, _, col), s in zip(parts, shares):
                w = max(s, 0.0) * W
                if w > 0:
                    pat = HATCH if col == "white" else ""
                    out.append(f"\\filldraw[fill={col}{pat}, draw=ink, line width=0.4pt] ({x:.3f},{yb:.3f}) "
                               f"rectangle ++({w:.3f},{BAR:.3f});")
                    if s >= LABEL_MIN:
                        box = (", fill=white, fill opacity=0.85, text opacity=1, inner sep=0.4pt" if col == "white"
                               else ", inner sep=0pt")
                        if whisker is not None and key == parts[0][0]:
                            # this segment carries the whisker at its right end, so its label sits at its left end
                            out.append(f"\\node[anchor=west, font=\\sixpt{box}] at ({x + 0.03:.3f},{ym:.3f}) "
                                       f"{{{pct(s)}}};")
                        else:
                            out.append(f"\\node[font=\\sixpt{box}] at ({x + w / 2:.3f},{ym:.3f}) {{{pct(s)}}};")
                x += w
            if whisker is not None and whisker[i] is not None:
                lo, hi = whisker[i]
                xl, xh = X0 + max(lo, 0.0) * W, X0 + hi * W
                out.append(f"\\draw[ink, line width=0.5pt] ({xl:.3f},{ym:.3f}) -- ({xh:.3f},{ym:.3f});")
                for xx in (xl, xh):
                    out.append(f"\\draw[ink, line width=0.5pt] ({xx:.3f},{ym - 0.06:.3f}) -- ({xx:.3f},{ym + 0.06:.3f});")
        if right is not None:
            out.append(f"\\node[anchor=west, inner sep=0pt, font=\\sixhalf] at ({X0 + W + 0.10:.3f},{ym:.3f}) "
                       f"{{{right[i]}}};")
        y -= PITCH
    return out, y + PITCH - BAR


def axis(y: float) -> list[str]:
    out = [f"\\draw[rule, line width=0.4pt] ({X0:.3f},{y:.3f}) -- ({X0 + W:.3f},{y:.3f});"]
    for t in (0, 0.25, 0.5, 0.75, 1.0):
        x = X0 + t * W
        out.append(f"\\draw[rule, line width=0.4pt] ({x:.3f},{y:.3f}) -- ({x:.3f},{y - 0.05:.3f});")
        out.append(f"\\node[anchor=north, inner sep=0pt, font=\\sixpt, text=muted] at ({x:.3f},{y - 0.08:.3f}) "
                   f"{{{100 * t:.0f}\\%}};")
    return out


def main() -> None:
    paths = [Path(a) for a in sys.argv[1:]] or DEFAULT
    # Per model: (shares dict with "ratio" and "ci95" per part, gap T-O, decision parts' means), or None.
    found, provenance = {}, []
    for path in paths:
        raw = path.read_bytes()
        provenance.append((path.name, hashlib.sha256(raw).hexdigest()))
        d = json.loads(raw.decode("utf-8"))
        if "eval_summary" in d:                              # frozen analysis (2026-12-13)
            tp = {x["t"]: x for x in d["eval_summary"]["three_part"]}
            dec = d["decomp_summary"]["overall"]
            for label, _, tag in MODELS:
                if tag in tp and tag in dec and label not in found:
                    found[label] = (tp[tag]["shares"], tp[tag]["gap"],
                                    {p: dec[tag][f"{p}_mean"] for p, _, _ in PARTS_B})
        else:                                                # descriptive file (2026-12-11/12)
            B, C = d["B_three_part"], d["C_prop1"]
            for label, key, _ in MODELS:
                if key is not None and key in B and label not in found:
                    found[label] = (B[key]["shares_of_gap"], B[key]["text_gap_T_minus_O"]["mean"],
                                    C[key]["parts_mean"])

    rows_a, whisk, gaps, rows_b = [], [], [], []
    for label, _, _ in MODELS:
        if label not in found:
            rows_a.append((label, None)); whisk.append(None); gaps.append("?"); rows_b.append((label, None))
            continue
        sh, gap, pm = found[label]
        ratios = [sh[p]["ratio"] for p, _, _ in PARTS_A]
        if min(ratios) < 0 or max(ratios) > 1:
            # a part with a negative sign: the shares cannot be stacked within 0..100%, so state them
            note = ", ".join(f"{name} {100 * r:.0f}\\%" for (_, name, _), r in zip(PARTS_A, ratios))
            rows_a.append((label, note.replace("-", "$-$"))); whisk.append(None)
        else:
            rows_a.append((label, ratios)); whisk.append(tuple(sh["use"]["ci95"]))
        gaps.append(f"{gap:.3f}")
        tot = sum(pm[p] for p, _, _ in PARTS_B)
        rows_b.append((label, [pm[p] / tot for p, _, _ in PARTS_B]))

    L = [f"% Generated by fig_parts.py from {name}, sha256 {sha}" for name, sha in provenance]
    L += ["% Do not edit by hand; rerun fig_parts.py.",
         "\\documentclass[border=1pt]{standalone}", "\\input{figstyle}", "\\usetikzlibrary{patterns,calc}",
         *[f"\\definecolor{{{k}}}{{HTML}}{{{v}}}" for k, v in COLOURS.items()],
         "\\begin{document}", "\\begin{tikzpicture}"]
    y = 0.0
    L.append(f"\\node[anchor=north west, inner sep=0pt, font=\\footnotesize] at (0,{y:.3f}) "
             f"{{(a) Three-part split of the text gap}};")
    y -= 0.40
    L += legend(y - 0.10, PARTS_A, "la")
    L.append(f"\\node[anchor=west, inner sep=0pt, font=\\sixhalf] at ({X0 + W + 0.10:.3f},{y - 0.10:.3f}) {{gap}};")
    y -= 0.30
    out, ybot = bars(y, rows_a, PARTS_A, whisker=whisk, right=gaps)
    L += out
    L += axis(ybot - 0.05)
    y = ybot - 0.45
    L.append(f"\\node[anchor=north west, inner sep=0pt, font=\\footnotesize] at (0,{y:.3f}) "
             f"{{(b) The same gap by decision (Proposition~1)}};")
    y -= 0.40
    L += legend(y - 0.10, PARTS_B, "lb")
    y -= 0.30
    out, ybot = bars(y, rows_b, PARTS_B)
    L += out
    L += axis(ybot - 0.05)
    L += ["\\end{tikzpicture}", "\\end{document}", ""]
    (SRC / "fig-parts.tex").write_text("\n".join(L), encoding="utf-8")
    print("wrote", SRC / "fig-parts.tex", "from", ", ".join(f"{n} {h[:12]}" for n, h in provenance))


if __name__ == "__main__":
    main()
