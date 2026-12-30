"""Write fig-parts.tex: where each prompted model's text-condition gap to the oracle comes from (Figure 3).

    python fig_parts.py [results files ...]   (default: results-T1-primary and results-T1-flash, 2026-12-13)

(a) The three-part split (Section 5): the share of the text gap T-O in the use part F-O, the consequence part P-F
    and the probability part T-P, with the 95% paired-bootstrap interval of the use share, and the gap itself.
(b) The same gap cut by decision (Proposition 1): questions and checks the oracle would not make, early orders,
    wrong bases, failures, as shares of their sum.

Every number is read from the experiment session's T1 results file, which is not tracked; its SHA-256 is written
into the generated .tex. Since 2026-12-13 that is the frozen primary analysis with all five registered models
(eval_summary.three_part and decomp_summary.overall), and the same frozen analysis of DeepSeek V4.1 Flash and of
GPT-6.3 Astra (2026-12-20), Claude Opus 5.6 (2026-12-23), and Gemma 4 31B with GLM-4.7-Flash (2026-12-26), each in a file of the same layout; the earlier descriptive file (sections B and C) is still read if given.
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
DEFAULT = [NOTES / "results-T1-primary-2026-12-13.json", NOTES / "results-T1-flash-2026-12-13.json",
           NOTES / "results-T1-astra-2026-12-20.json", NOTES / "results-T1-opus56-2026-12-23.json",
           NOTES.parent / "local_e4ea6356-11f9-4105-a494-e2a678c3eb5a/glm-2026-12-26/results-T1-gemma-glm-2026-12-26.json"]

# Display order, top to bottom, as in Figure 1: the frontier models, DeepSeek V4.1 Flash, the open models.
# (label, name in the descriptive file, text-condition run tag in the primary file)
MODELS = [("GPT-6.3 Astra", None, "astra-test"), ("GPT-6.2 Sol", None, "psol62q-test"),
          ("Claude Opus 5.6", None, "opus56-test"), ("Claude Opus 5.5", "Opus 5.5", "opus-test"),
          ("Claude Sonnet 5.5", "Sonnet 5.5", "sonnet-test"),
          ("DeepSeek V4.1 Flash", None, "dsf41-test"),
          ("Gemma 4 31B", None, "gem31b-test"), ("GLM-4.7-Flash", None, "glm47f-test"),
          ("Qwen3.6-27B", "Qwen3.6-27B", "pre27b-test"),
          ("Qwen3-4B", "Qwen3-4B", "pre4b-test")]

# Left to right from the oracle, as in Figure 1's schematic bar: use, consequence, probability.
PARTS_A = [("use", "use", "pUse"), ("consequence", "consequence", "pCon"), ("probability", "probability", "pPro")]
PARTS_B = [("asks_checks", "questions and checks", "dAsk"), ("too_early", "early orders", "dEarly"),
           ("wrong_basis", "wrong bases", "dBasis"), ("failure", "failures", "white")]
# The paper's teal, dark to light, as in Figure 2's schematic bar: use, consequence, probability; white gaps between segments.
COLOURS = {"pUse": "0B3954", "pCon": "1B7F8C", "pPro": "A3D2D6",
           "dAsk": "8E7CC3", "dEarly": "F0954F", "dBasis": "C9719F"}

X0, W = 2.10, 4.85          # bar area: x from X0 to X0 + W (cm)
BAR, PITCH = 0.25, 0.305    # bar height and row pitch (cm); ten models since 12/26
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
        out.append(f"\\node[anchor=west, minimum width=0.22cm, minimum height=0.15cm, inner sep=0pt, "
                   f"fill={col}{pat}] ({tag}s{j}) at {at} {{}};")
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
                    out.append(f"\\filldraw[fill={col}{pat}, draw=white, line width=0.6pt] ({x:.3f},{yb:.3f}) "
                               f"rectangle ++({w:.3f},{BAR:.3f});")
                    if s >= LABEL_MIN:
                        box = (", fill=white, fill opacity=0.85, text opacity=1, inner sep=0.4pt" if col == "white"
                               else ", inner sep=0pt" + ("" if col == "pPro" else ", text=white"))
                        if whisker is not None and key == parts[0][0]:
                            # this segment carries the whisker at its right end, so its label sits at its left end
                            tight = whisker[i] is not None and max(whisker[i][0], 0.0) * W < 0.42      # a short segment: its label stays clear of the whisker
                            out.append(f"\\node[anchor=west, font={chr(92) + 'fontsize{5}{6}' + chr(92) + 'selectfont' if tight else chr(92) + 'sixpt'}{box}] at ({x + (0.015 if tight else 0.03):.3f},{ym:.3f}) "
                                       f"{{{pct(s)}}};")
                        else:
                            xm = x + w / 2                 # a label the whisker would cross moves right of it
                            if whisker is not None and whisker[i] is not None and X0 + whisker[i][1] * W > xm - 0.14 and x < X0 + whisker[i][1] * W < x + w:
                                xm = (X0 + whisker[i][1] * W + x + w) / 2
                            out.append(f"\\node[font=\\sixpt{box}] at ({xm:.3f},{ym:.3f}) {{{pct(s)}}};")
                x += w
            if whisker is not None and whisker[i] is not None:
                lo, hi = whisker[i]
                xl, xh = X0 + max(lo, 0.0) * W, X0 + hi * W
                for c, lw in (("white", 1.3), ("ink", 0.5)):         # a white edge keeps the whisker visible on the dark fills
                    out.append(f"\\draw[{c}, line width={lw}pt] ({xl:.3f},{ym:.3f}) -- ({xh:.3f},{ym:.3f}) ({xl:.3f},{ym - 0.06:.3f}) -- ({xl:.3f},{ym + 0.06:.3f}) ({xh:.3f},{ym - 0.06:.3f}) -- ({xh:.3f},{ym + 0.06:.3f});")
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


# (b) since 2026-12-14: questions per episode by question price, from byprice-test-main.json (written by byprice.py;
# the planned split by question cost). The decision split moved to Table decomp. Series in fixed categorical order,
# colours: the paper's teal, darker the more a model asks from the text, DeepSeek in grey; identity is carried by the
# marker's shape and the legend, and the values are tabulated in the appendix.
PRICE_FILE = SRC / "byprice-test-main.json"
PRICES = [0.05, 0.15, 0.4]
PRICE_MODELS = [("Claude Opus 5.5", "opus-test", "sOpus", "1B7F8C", "circle"),
                ("Claude Sonnet 5.5", "sonnet-test", "sSon", "0B3954", "square"),
                ("GPT-6.2 Sol", "psol62q-test", "sSol", "6DB9C1", "triangle"),
                ("DeepSeek V4.1 Flash", "dsf41-test", "sFla", "8C969B", "diamond"),
                ("GPT-6.3 Astra", "astra-test", "sAst", "A3D2D6", "invtriangle"),
                ("Claude Opus 5.6", "opus56-test", "sOpx", "3E96A1", "pentagon")]
CONDS = [("", "Text (T)"), ("-P", "+ probabilities (P)"), ("-F", "+ outcome table (F)")]
PX0, PW, PGAP, PH = 0.55, 2.13, 0.22, 1.25   # first panel's left edge, panel width, gap, plot height (cm)
XMAX, YMAX = 0.45, 1.10


def marker(shape: str, x: float, y: float, fill: str, draw: str) -> str:
    """One marker with a thin white ring so that coinciding points stay visible."""
    ring = "line width=0.35pt, draw=white"
    if shape == "circle":
        return (f"\\filldraw[fill={fill}, {ring}] ({x:.3f},{y:.3f}) circle (0.055);"
                f"\\draw[{draw}, line width=0.3pt] ({x:.3f},{y:.3f}) circle (0.045);")
    if shape == "square":
        return (f"\\filldraw[fill={fill}, {ring}] ({x - 0.05:.3f},{y - 0.05:.3f}) rectangle ++(0.10,0.10);"
                f"\\draw[{draw}, line width=0.3pt] ({x - 0.042:.3f},{y - 0.042:.3f}) rectangle ++(0.084,0.084);")
    if shape == "triangle":
        pts = f"({x:.3f},{y + 0.065:.3f}) -- ({x - 0.058:.3f},{y - 0.040:.3f}) -- ({x + 0.058:.3f},{y - 0.040:.3f}) -- cycle"
        return f"\\filldraw[fill={fill}, {ring}] {pts};\\draw[{draw}, line width=0.3pt] {pts};"
    if shape == "invtriangle":
        pts = f"({x:.3f},{y - 0.065:.3f}) -- ({x - 0.058:.3f},{y + 0.040:.3f}) -- ({x + 0.058:.3f},{y + 0.040:.3f}) -- cycle"
        return f"\\filldraw[fill={fill}, {ring}] {pts};\\draw[{draw}, line width=0.3pt] {pts};"
    if shape == "pentagon":
        pts = (f"({x:.3f},{y + 0.060:.3f}) -- ({x - 0.057:.3f},{y + 0.019:.3f}) -- ({x - 0.035:.3f},{y - 0.049:.3f}) -- "
               f"({x + 0.035:.3f},{y - 0.049:.3f}) -- ({x + 0.057:.3f},{y + 0.019:.3f}) -- cycle")
        return f"\\filldraw[fill={fill}, {ring}] {pts};\\draw[{draw}, line width=0.3pt] {pts};"
    pts = f"({x:.3f},{y + 0.065:.3f}) -- ({x - 0.055:.3f},{y:.3f}) -- ({x:.3f},{y - 0.065:.3f}) -- ({x + 0.055:.3f},{y:.3f}) -- cycle"
    return f"\\filldraw[fill={fill}, {ring}] {pts};\\draw[{draw}, line width=0.3pt] {pts};"


def price_panels(y_top: float, by: dict) -> tuple[list[str], float]:
    """Three panels (T, P, F): questions per episode against c_q; the oracle in each, the text-prior oracle in T."""
    out = []
    # legend in two rows: the two references, Opus 5.5 and Sonnet, then the other four models (fixed order)
    entries = [("Oracle", None), ("Table-alone planner", None)] + [(m[0], m) for m in PRICE_MODELS]
    rows = [entries[:4], entries[4:]]
    y = y_top
    for r, row in enumerate(rows):
        prev = None
        for j, (name, m) in enumerate(row):
            tag = f"pl{r}{j}"
            at = f"(0,{y:.3f})" if prev is None else f"($({prev}.east)+(0.22,0)$)"
            out.append(f"\\coordinate ({tag}) at {at};")
            out.append(f"\\begin{{scope}}[shift={{({tag})}}]")
            if name == "Oracle":
                out.append("\\draw[ink, line width=0.7pt, dash pattern=on 2pt off 1.2pt] (0,0) -- (0.42,0);")
                out.append("\\filldraw[fill=white, draw=ink, line width=0.45pt] (0.21,0) circle (0.045);")
            elif m is None:
                out.append("\\draw[muted, line width=0.7pt, dash pattern=on 0.7pt off 0.9pt] (0,0) -- (0.42,0);")
                out.append("\\fill[muted] (0.21,0) circle (0.035);")
            else:
                out.append(f"\\draw[{m[2]}, line width=0.7pt] (0,0) -- (0.42,0);")
                out.append(marker(m[4], 0.21, 0.0, m[2], "ink"))
            out.append("\\end{scope}")
            out.append(f"\\node[anchor=west, inner sep=0pt, font=\\sixhalf] ({tag}t) at ($({tag})+(0.48,0)$) {{{name}}};")
            prev = f"{tag}t"
        y -= 0.25
    yt = y - 0.04                                  # baseline of the panel titles
    yb = yt - 0.20 - PH                            # plot bottom
    sx = lambda px, c: px + c / XMAX * PW
    sy = lambda v: yb + v / YMAX * PH
    for k, (suffix, title) in enumerate(CONDS):
        px = PX0 + k * (PW + PGAP)
        out.append(f"\\node[anchor=base, inner sep=0pt, font=\\sixhalf] at ({px + PW / 2:.3f},{yt - 0.10:.3f}) {{{title}}};")
        for g in (0.5, 1.0):                       # recessive grid
            out.append(f"\\draw[rule!45, line width=0.3pt] ({px:.3f},{sy(g):.3f}) -- ({px + PW:.3f},{sy(g):.3f});")
        out.append(f"\\draw[rule, line width=0.4pt] ({px:.3f},{yb:.3f}) -- ({px + PW:.3f},{yb:.3f});")
        for c in PRICES:
            xx = sx(px, c)
            out.append(f"\\draw[rule, line width=0.4pt] ({xx:.3f},{yb:.3f}) -- ({xx:.3f},{yb - 0.05:.3f});")
            out.append(f"\\node[anchor=north, inner sep=0pt, font=\\sixpt, text=muted] at ({xx:.3f},{yb - 0.08:.3f}) "
                       f"{{{('%.2f' % c)[1:]}}};")
        if k == 0:
            for v in (0, 0.5, 1.0):
                out.append(f"\\node[anchor=east, inner sep=0pt, font=\\sixpt, text=muted] at ({px - 0.06:.3f},{sy(v):.3f}) "
                           f"{{{v:.1f}}};")
        # references first, so the models draw on top of them
        ora = [by[f"B5 | {c}"]["asks_per_ep"] for c in PRICES]
        path = " -- ".join(f"({sx(px, c):.3f},{sy(v):.3f})" for c, v in zip(PRICES, ora))
        out.append(f"\\draw[ink, line width=0.7pt, dash pattern=on 2pt off 1.2pt] {path};")
        if suffix == "":
            tpo = [by[f"OracleTextPrior | {c}"]["asks_per_ep"] for c in PRICES]
            path = " -- ".join(f"({sx(px, c):.3f},{sy(v):.3f})" for c, v in zip(PRICES, tpo))
            out.append(f"\\draw[muted, line width=0.7pt, dash pattern=on 0.7pt off 0.9pt] {path};")
            for c, v in zip(PRICES, tpo):
                out.append(f"\\fill[muted] ({sx(px, c):.3f},{sy(v):.3f}) circle (0.035);")
        for label, tag, col, hexcol, shape in PRICE_MODELS:
            vals = [by[f"{tag}{suffix} | {c}"]["asks_per_ep"] for c in PRICES]
            path = " -- ".join(f"({sx(px, c):.3f},{sy(v):.3f})" for c, v in zip(PRICES, vals))
            out.append(f"\\draw[{col}, line width=0.7pt] {path};")
        for label, tag, col, hexcol, shape in PRICE_MODELS:
            vals = [by[f"{tag}{suffix} | {c}"]["asks_per_ep"] for c in PRICES]
            for c, v in zip(PRICES, vals):
                out.append(marker(shape, sx(px, c), sy(v), col, "ink"))
        for c, v in zip(PRICES, ora):              # the oracle's open circles on top
            out.append(f"\\filldraw[fill=white, draw=ink, line width=0.45pt] ({sx(px, c):.3f},{sy(v):.3f}) circle (0.045);")
    out.append(f"\\node[anchor=north, inner sep=0pt, font=\\sixhalf, text=ink] at "
               f"({PX0 + 1.5 * PW + PGAP:.3f},{yb - 0.27:.3f}) {{question price $c_q$}};")
    return out, yb - 0.45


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

    raw = PRICE_FILE.read_bytes()
    provenance.append((PRICE_FILE.name, hashlib.sha256(raw).hexdigest()))
    by = json.loads(raw.decode("utf-8"))["by_c_q"]
    L = [f"% Generated by fig_parts.py from {name}, sha256 {sha}" for name, sha in provenance]
    L += ["% Do not edit by hand; rerun fig_parts.py.",
         "\\documentclass[border=1pt]{standalone}", "\\input{figstyle}", "\\usetikzlibrary{patterns,calc}",
         *[f"\\definecolor{{{k}}}{{HTML}}{{{v}}}" for k, v in COLOURS.items()],
         *[f"\\definecolor{{{m[2]}}}{{HTML}}{{{m[3]}}}" for m in PRICE_MODELS],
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
    y = ybot - 0.40
    L.append(f"\\node[anchor=north west, inner sep=0pt, font=\\footnotesize] at (0,{y:.3f}) "
             f"{{(b) Questions per episode by question price}};")
    y -= 0.45
    out, ybot = price_panels(y, by)
    L += out
    L += ["\\end{tikzpicture}", "\\end{document}", ""]
    (SRC / "fig-parts.tex").write_text("\n".join(L), encoding="utf-8")
    print("wrote", SRC / "fig-parts.tex", "from", ", ".join(f"{n} {h[:12]}" for n, h in provenance))


if __name__ == "__main__":
    main()
