"""Tabler icons (MIT, https://github.com/tabler/tabler-icons) as TikZ: writes figicons.tex for the method figures.

    python icons.py            # fetches any missing SVG into icons/ (once), then writes figicons.tex

Each icon becomes \\icon[<tikz options>]{<name>}{<x,y>}{<size in cm>}: the outline icon centred at (x,y), stroked
in the current colour with Tabler's line (2 of 24 units, round caps and joins). Icons in FILLED also come as solid
shapes, \\iconf[<tikz options>]{<name>}{<x,y>}{<size>} (from icons/filled/). Names drop the hyphens
(message-question -> messagequestion). The SVG paths are converted here to plain TikZ lines and Bezier curves (arcs
become cubic curves, y points up), because TikZ's svg.path library draws some of Tabler's half-circle arcs on the wrong
side. The SVG files are kept in icons/ with Tabler's licence, so later builds need no network.
"""

from __future__ import annotations

import math
import re
import urllib.request
from pathlib import Path

SRC = Path(__file__).resolve().parent
DIR = SRC / "icons"
RAW = "https://raw.githubusercontent.com/tabler/tabler-icons/main"
NAMES = ["user", "lock", "eye", "database", "table", "file-spreadsheet", "robot", "message-question", "zoom-check",
         "shopping-cart", "math-function", "cpu", "scale", "message-dots", "target", "refresh"]
# Solid variants (Tabler "filled" set), drawn with \iconf; their names get the suffix "filled" (userfilled).
FILLED = ["user", "lock", "eye", "database", "message", "message-2", "zoom-check", "shopping-cart", "calculator",
          "settings", "table", "target", "trophy", "help", "file", "server", "layout-grid"]
NPAR = {"M": 2, "L": 2, "H": 1, "V": 1, "C": 6, "S": 4, "Q": 4, "T": 2, "A": 7}


def fetch(name: str, kind: str = "outline") -> str:
    """icons/<name>.svg (outline) or icons/filled/<name>.svg, downloaded once from Tabler's repository."""
    p = DIR / f"{name}.svg" if kind == "outline" else DIR / kind / f"{name}.svg"
    if not p.exists():
        p.parent.mkdir(parents=True, exist_ok=True)
        with urllib.request.urlopen(f"{RAW}/icons/{kind}/{name}.svg", timeout=30) as r:
            p.write_bytes(r.read())
    return p.read_text(encoding="utf-8")


def arc_to_cubics(p0, rx, ry, phi, large, sweep, p1):
    """SVG elliptical arc (endpoint form) as cubic Beziers, following SVG 1.1 appendix F.6.5-F.6.6."""
    (x1, y1), (x2, y2) = p0, p1
    if (x1, y1) == (x2, y2):
        return []
    rx, ry = abs(rx), abs(ry)
    if rx == 0 or ry == 0:
        return [((x1, y1), (x2, y2), (x2, y2))]
    c, s = math.cos(math.radians(phi)), math.sin(math.radians(phi))
    dx, dy = (x1 - x2) / 2, (y1 - y2) / 2
    xp, yp = c * dx + s * dy, -s * dx + c * dy
    lam = xp * xp / (rx * rx) + yp * yp / (ry * ry)
    if lam > 1:
        rx, ry = rx * math.sqrt(lam), ry * math.sqrt(lam)
    num = rx * rx * ry * ry - rx * rx * yp * yp - ry * ry * xp * xp
    den = rx * rx * yp * yp + ry * ry * xp * xp
    k = math.sqrt(max(num, 0.0) / den)
    if large == sweep:
        k = -k
    cxp, cyp = k * rx * yp / ry, -k * ry * xp / rx
    cx, cy = c * cxp - s * cyp + (x1 + x2) / 2, s * cxp + c * cyp + (y1 + y2) / 2

    def ang(ux, uy, vx, vy):
        return math.atan2(ux * vy - uy * vx, ux * vx + uy * vy)

    t1 = ang(1, 0, (xp - cxp) / rx, (yp - cyp) / ry)
    dt = ang((xp - cxp) / rx, (yp - cyp) / ry, (-xp - cxp) / rx, (-yp - cyp) / ry)
    if not sweep and dt > 0:
        dt -= 2 * math.pi
    elif sweep and dt < 0:
        dt += 2 * math.pi
    n = max(1, math.ceil(abs(dt) / (math.pi / 2) - 1e-9))
    d = dt / n
    alpha = 4 / 3 * math.tan(d / 4)

    def pt(t):
        return (cx + rx * math.cos(t) * c - ry * math.sin(t) * s, cy + rx * math.cos(t) * s + ry * math.sin(t) * c)

    def deriv(t):
        return (-rx * math.sin(t) * c - ry * math.cos(t) * s, -rx * math.sin(t) * s + ry * math.cos(t) * c)

    out, t = [], t1
    for _ in range(n):
        a, b = pt(t), pt(t + d)
        da, db = deriv(t), deriv(t + d)
        out.append(((a[0] + alpha * da[0], a[1] + alpha * da[1]), (b[0] - alpha * db[0], b[1] - alpha * db[1]), b))
        t += d
    out[-1] = (out[-1][0], out[-1][1], (x2, y2))
    return out


def parse(d: str) -> list:
    """SVG path data -> segments in absolute SVG coordinates: ('M', p), ('L', p), ('C', c1, c2, p), ('Z',)."""
    toks = re.findall(r"[MmLlHhVvCcSsQqTtAaZz]|[-+]?(?:\d+\.?\d*|\.\d+)(?:[eE][-+]?\d+)?", d)
    segs, i, cmd = [], 0, None
    cur = start = (0.0, 0.0)
    last_c = None                                       # last cubic control point, for S
    last_q = None                                       # last quadratic control point, for T
    while i < len(toks):
        if re.match(r"[A-Za-z]", toks[i]):
            cmd = toks[i]
            i += 1
            if cmd in "Zz":
                segs.append(("Z",))
                cur, last_c, last_q = start, None, None
                continue
        up, rel = cmd.upper(), cmd.islower()
        if up not in NPAR:
            raise ValueError(f"path command {cmd} not supported: {d[:60]}")
        k = NPAR[up]
        v = [float(x) for x in toks[i:i + k]]
        if len(v) != k:
            raise ValueError(f"bad path data near token {i}: {d[:60]}")
        i += k
        ox, oy = cur if rel else (0.0, 0.0)
        if up == "M":
            cur = start = (ox + v[0], oy + v[1])
            segs.append(("M", cur))
            cmd = "l" if rel else "L"                   # further pairs after M are lines
            last_c = None
        elif up in "LHV":
            if up == "L":
                p = (ox + v[0], oy + v[1])
            elif up == "H":
                p = ((cur[0] if rel else 0.0) + v[0], cur[1])
            else:
                p = (cur[0], (cur[1] if rel else 0.0) + v[0])
            segs.append(("L", p))
            cur, last_c = p, None
        elif up in "CS":
            if up == "C":
                c1, c2, p = (ox + v[0], oy + v[1]), (ox + v[2], oy + v[3]), (ox + v[4], oy + v[5])
            else:
                c1 = (2 * cur[0] - last_c[0], 2 * cur[1] - last_c[1]) if last_c else cur
                c2, p = (ox + v[0], oy + v[1]), (ox + v[2], oy + v[3])
            segs.append(("C", c1, c2, p))
            cur, last_c = p, c2
        elif up in "QT":                                # quadratic -> cubic with the same curve
            if up == "Q":
                qc, p = (ox + v[0], oy + v[1]), (ox + v[2], oy + v[3])
            else:
                qc = (2 * cur[0] - last_q[0], 2 * cur[1] - last_q[1]) if last_q else cur
                p = (ox + v[0], oy + v[1])
            c1 = (cur[0] + 2 / 3 * (qc[0] - cur[0]), cur[1] + 2 / 3 * (qc[1] - cur[1]))
            c2 = (p[0] + 2 / 3 * (qc[0] - p[0]), p[1] + 2 / 3 * (qc[1] - p[1]))
            segs.append(("C", c1, c2, p))
            cur, last_c, last_q = p, None, qc
            continue
        else:                                           # A
            p = (ox + v[5], oy + v[6])
            for c1, c2, q in arc_to_cubics(cur, v[0], v[1], v[2], int(v[3]), int(v[4]), p):
                segs.append(("C", c1, c2, q))
            cur, last_c = p, None
        last_q = None
    return segs


def to_tikz(segs: list) -> str:
    """Centred on (12, 12), y up, in icon units (the macro maps 24 units to the icon size)."""
    def f(p):
        return f"({p[0] - 12:.3f},{12 - p[1]:.3f})"
    out = []
    for sg in segs:
        if sg[0] == "M":
            out.append(f(sg[1]))
        elif sg[0] == "L":
            out.append(f"-- {f(sg[1])}")
        elif sg[0] == "C":
            out.append(f".. controls {f(sg[1])} and {f(sg[2])} .. {f(sg[3])}")
        else:
            out.append("-- cycle")
    return " ".join(out)


def main() -> None:
    lic = DIR / "LICENSE-tabler.txt"
    if not lic.exists():
        DIR.mkdir(exist_ok=True)
        with urllib.request.urlopen(f"{RAW}/LICENSE", timeout=30) as r:
            lic.write_bytes(r.read())
    lines = ["% Generated by icons.py from Tabler icons (MIT licence, icons/LICENSE-tabler.txt); do not edit.",
             "\\makeatletter"]
    for kind, names in (("outline", NAMES), ("filled", FILLED)):
        for name in names:
            svg = fetch(name, kind)
            body = svg[svg.index("<svg"):]
            if re.search(r"<(circle|rect|line|polyline|polygon|ellipse)\b", body):
                raise SystemExit(f"{kind}/{name}: has non-path shapes; add support before using it")
            ds = [d for d in re.findall(r'<path[^>]*\sd="([^"]+)"', body) if d.strip() != "M0 0h24v24H0z"]
            path = " ".join(to_tikz(parse(d)) for d in ds)
            suffix = "" if kind == "outline" else "filled"
            # \csname, because a name with a digit (message2) is not a single control word
            lines.append(f"\\expandafter\\def\\csname icon@{name.replace('-', '')}{suffix}\\endcsname{{{path}}}")
    lines += [
        "% \\icon[options]{name}{centre}{size}: outline icon, size in cm; options go to \\draw (colour, ...)",
        "\\newcommand{\\icon}[4][]{%",
        "  \\pgfmathsetmacro{\\icon@u}{#4/24}%",
        "  \\pgfmathsetmacro{\\icon@lw}{#4/12}%",
        "  \\begin{scope}[shift={(#3)}, x=\\icon@u cm, y=\\icon@u cm]",
        "    \\edef\\icon@cmd{\\noexpand\\draw[line width=\\icon@lw cm, line cap=round, line join=round,",
        "      \\unexpanded{#1}] \\csname icon@#2\\endcsname;}%",
        "    \\icon@cmd",
        "  \\end{scope}}",
        "% \\iconf[options]{name}{centre}{size}: solid icon (Tabler filled set), e.g. \\iconf[ink]{user}{0,0}{0.8}",
        "\\newcommand{\\iconf}[4][]{%",
        "  \\pgfmathsetmacro{\\icon@u}{#4/24}%",
        "  \\begin{scope}[shift={(#3)}, x=\\icon@u cm, y=\\icon@u cm]",
        "    \\edef\\icon@cmd{\\noexpand\\fill[\\unexpanded{#1}] \\csname icon@#2filled\\endcsname;}%",
        "    \\icon@cmd",
        "  \\end{scope}}",
        "\\makeatother"]
    (SRC / "figicons.tex").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("wrote", SRC / "figicons.tex", len(NAMES), "outline and", len(FILLED), "filled icons")


if __name__ == "__main__":
    main()
