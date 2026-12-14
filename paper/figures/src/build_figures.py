"""Build the method figures into paper/figures/ (vector PDFs) and, optionally, PNG previews at print size.

    python build_figures.py all                     # fig-overview.pdf, fig-episode.pdf, fig-table-heatmap.pdf
    python build_figures.py overview episode        # some of them
    python build_figures.py all --png <dir>         # also render each PDF at its real size (300 dpi) into <dir>

fig-overview is hand-written TikZ (fig-overview.tex). fig-episode and fig-table-heatmap are TikZ written by
fig_episode.py and fig_table_heatmap.py from the v2 validation scenario figdata.SID (val-00038 since 12/13; scenarios-v2/
and tables-v2/), then
compiled. fig-parts is TikZ written by fig_parts.py from the descriptive T1 results file (aggregate numbers only).
Everything is compiled with Tectonic (set TECTONIC to override the path). Nothing here runs a model, writes outside
paper/figures/, or reads a test split's scenarios.
"""

from __future__ import annotations

import argparse
import os
import subprocess
import sys
from pathlib import Path

SRC = Path(__file__).resolve().parent
OUT = SRC.parent                                    # paper/figures
TECTONIC = os.environ.get("TECTONIC", r"C:\Users\chinc\tools\tectonic-0.17.0\tectonic.exe")
FIGS = {"overview": "fig-overview", "episode": "fig-episode", "heatmap": "fig-table-heatmap", "parts": "fig-parts"}


def compile_tex(name: str) -> Path:
    """Compile src/<name>.tex into paper/figures/<name>.pdf."""
    r = subprocess.run([TECTONIC, "--chatter", "minimal", "-o", str(OUT), f"{name}.tex"], cwd=SRC,
                       capture_output=True, text=True)
    if r.returncode != 0:
        sys.stderr.write(r.stdout + r.stderr)
        raise SystemExit(f"tectonic failed on {name}.tex")
    return OUT / f"{name}.pdf"


def render_png(pdf: Path, outdir: Path, dpi: int = 300) -> Path:
    """Render page 1 at its real size; prints the page size in inches."""
    import pymupdf
    doc = pymupdf.open(pdf)
    page = doc[0]
    w, h = page.rect.width / 72, page.rect.height / 72
    outdir.mkdir(parents=True, exist_ok=True)
    png = outdir / f"{pdf.stem}.png"
    page.get_pixmap(dpi=dpi).save(png)
    print(f"{pdf.name}: {w:.2f} x {h:.2f} in -> {png}")
    return png


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("which", nargs="+", choices=["all", *FIGS])
    ap.add_argument("--png", default="", help="also render PNG previews at print size into this folder")
    a = ap.parse_args()
    which = list(FIGS) if "all" in a.which else a.which
    for key in which:
        if key == "episode":
            subprocess.run([sys.executable, str(SRC / "fig_episode.py")], check=True, cwd=SRC)
        elif key == "heatmap":
            subprocess.run([sys.executable, str(SRC / "fig_table_heatmap.py")], check=True, cwd=SRC)
        elif key == "parts":
            subprocess.run([sys.executable, str(SRC / "fig_parts.py")], check=True, cwd=SRC)
        pdf = compile_tex(FIGS[key])
        if a.png:
            render_png(pdf, Path(a.png))
        else:
            print(pdf)


if __name__ == "__main__":
    main()
