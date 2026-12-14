"""fig-episode: one v2 validation episode (figdata.SID, val-00038 since 12/13), the No-ask rule against the oracle.
Writes fig-episode.tex.

    python build_figures.py episode        # runs this script, then compiles fig-episode.tex to ../fig-episode.pdf

Every number and sentence comes from the scenario, its precomputed table and the environment's own code (figdata.py):
the buyer's message and track record, the snapshot and open purchase orders, the check's reply, the value of the
question the oracle skips, the two bases, their orders, expected costs under the true state, regrets and total costs.
Prices are the scenario's own (val-00038: c_q = 0.05 and the purchase-order check c_c = 0.25 c_q = 0.0125).
The layout assumes the story checked below (the oracle checks a false purchase-order claim, skips one question and
orders; the No-ask rule adopts the claim); the hidden line names whatever the message does not state.
Drawn for one column (8.15 cm, under the 3.25 in column).
"""

from __future__ import annotations

from datetime import date
from pathlib import Path

from figdata import SID, load

SRC = Path(__file__).resolve().parent
W = 8.15                                            # a little under the 3.25 in column, cm


def tex(s: str) -> str:
    return (s.replace("\\", "\\textbackslash{}").replace("_", "\\_").replace("$", "\\$").replace("%", "\\%")
            .replace("&", "\\&").replace("#", "\\#"))


def money(x: float) -> str:
    return f"\\${x:,.2f}" if abs(x - round(x)) > 1e-9 else f"\\${x:,.0f}"


def day(iso: str) -> str:
    d = date.fromisoformat(iso)
    return f"{d:%b} {d.day}"


def num(x: float) -> str:
    """Up to four decimals, no trailing zeros (0.0375, 0.15, 0)."""
    s = f"{x:.4f}".rstrip("0").rstrip(".")
    return s if s else "0"


def val(x: float) -> str:
    """A regret or total cost: three decimals (3.615); below 0.1 up to four, no trailing zeros (0.0125, 0)."""
    return f"{x:.3f}" if abs(x) >= 0.1 else num(x)


def basis_words(b, short) -> str:
    k, beta, u = b
    return f"{'none' if k == 0 else short[k - 1]}, {'flexible' if beta else 'fixed'}, {'buyer' if u else 'snapshot'}"


def build(d: dict) -> str:
    skus = d["skus"]
    short = [s.split("_")[-1] for s in skus]
    assert len(set(short)) == len(short)
    bases = [tuple(b) for b in d["bases"]]
    vi = d["true_index"]
    bo, bn = tuple(d["oracle"]["basis"]), tuple(d["noask"]["basis"])
    io, ino = bases.index(bo), bases.index(bn)
    q, C, h, cl = d["q"], d["C"], d["hidden"], d["claim"]
    # the figure's wording assumes this episode; fail loudly if the data say otherwise
    assert d["version"] == "v2"
    assert [s[0] for s in d["oracle_path"]] == ["ask", "place"] and d["oracle_path"][0][1] == "claim"
    assert cl["type"] == "po" and not h["claim_true"] and h["k"] > 0
    hints = d["hints"]
    assert hints["key_item"] in (None, skus[h["k"] - 1]) and hints["budget"] in (None, h["beta"])
    assert len(d["oracle_skipped"]) == 1                     # one question left unasked, worth less than its price
    (topic, sk), = d["oracle_skipped"].items()
    assert sk["value"] < d["c_q"] and topic in ("key", "budget")
    assert bn[2] == 1 and bo[2] == 0 and d["noask"]["n_ask"] == 0 and d["noask"]["n_check"] == 0
    assert d["oracle"]["n_ask"] == 0 and d["oracle"]["n_check"] == 1
    assert not d["cut_at_truth"]["oracle"] and not d["cut_at_truth"]["noask"]   # no overspend charge in either total
    assert abs(d["c_c"] - d["costs"]["c_c_po"]) < 1e-12
    end = d["horizon_end"]
    # the claim moves the purchase order across the end of the cover period (into it or out of it)
    assert (cl["snapshot_date"] > end) != (cl["claimed_date"] > end)
    assert cl["template"] not in (["claim_po_late", 18], ["claim_po_early", 18])   # no ship-date wording
    qcost = d["c_q"] * d["oracle"]["n_ask"] + d["c_c"] * d["oracle"]["n_check"]

    po_of = {ln["sku"]: (po, ln["qty"]) for po in d["open_pos"] for ln in po["lines"]}
    rows = []
    for it in d["items"]:
        po, qty = po_of.get(it["sku"], (None, None))
        if po is None:
            pocells = "-- & & "
        else:
            due = day(po["due_date"])
            if po["po"] == cl["po"]:                # the claimed field
                due = f"\\fcolorbox{{hil}}{{hilF}}{{\\vphantom{{Sg}}{due}}}"
            pocells = f"{po['po']} & {qty} & {due}"
        rows.append(f"    {tex(it['sku'])} & {it['on_hand']} & {it['mean_daily']:.1f} & {pocells}\\\\")
    snapshot = "\n".join(rows)
    track = f"Track record: {d['track_j']} of this buyer's last {d['track_n']} corrections were confirmed."
    note = (f"Today {day(d['decision_date'])}; budget {money(d['B0'])}. The order covers demand to {day(end)}; "
            f"later POs do not count.")
    unstated = []
    if hints["key_item"] is None:
        unstated.append(f"priority item {tex(skus[h['k'] - 1])}")
    if hints["budget"] is None:
        unstated.append("budget fixed" if h["beta"] == "fixed" else f"budget flexible (up to {money(d['B1'])})")
    unstated.append(f"claim false (still due {day(cl['snapshot_date'])})")
    hidden = f"\\ico{{lock}}\\enspace\\textbf{{Hidden:}} " + "; ".join(unstated)
    topic_arg = {"key": "key\\_item", "budget": "budget"}[topic]
    skval = "0" if abs(sk["value"]) < 5e-4 else f"{sk['value']:.3f}"   # a worthless question reads "worth 0"

    def order(b: int) -> str:
        return " / ".join(str(int(round(x))) for x in q[b])

    return rf"""% Generated by fig_episode.py from v2 validation scenario {SID}; do not edit by hand.
\documentclass[10pt,tikz,border=0.5pt]{{standalone}}
\input{{figstyle}}
\input{{figicons}}
\usepackage{{booktabs,array}}
\setlength{{\fboxsep}}{{0.8pt}}\setlength{{\fboxrule}}{{0.6pt}}
% a solid Tabler icon (MIT) set in the text line
\newcommand{{\ico}}[2][ink]{{\tikz[baseline=-0.75ex]{{\iconf[#1]{{#2}}{{0,0}}{{0.27}}}}}}
\begin{{document}}
\begin{{tikzpicture}}[x=1cm,y=1cm,font=\scriptsize,text=ink,
  ttl/.style={{font=\scriptsize\bfseries, anchor=north west, inner sep=0pt}}]

% ---------------------------------------------------------------- seen by the agent
\node[anchor=north west, inner sep=0pt, text width={W - 0.3:.2f}cm, align=left] (tM) at (0.15,-0.13)
  {{\textbf{{\ico{{message}}\enspace Buyer's message:}} \textit{{``{tex(d['opener'])}''}}}};
\node[anchor=north west, inner sep=0pt, font=\sixpt, text=muted] (msg) at ([yshift=-2.5pt]tM.south west)
  {{{tex(track)}}};
\node[tag, anchor=base east] at ({W - 0.12:.2f},0 |- msg.base) {{seen by the agent}};
\node[anchor=north west, inner sep=0pt] (snap) at ([yshift=-6pt]0.15,0 |- msg.south)
  {{\begin{{tabular}}{{@{{}}l@{{\hspace{{5pt}}}}r@{{\hspace{{5pt}}}}r@{{\hspace{{9pt}}}}l@{{\hspace{{4pt}}}}r@{{\hspace{{4pt}}}}l@{{}}}}
    \textbf{{\ico{{eye}}\enspace Snapshot}} & on hand & sales/day & open PO & qty & due\\[0.5pt] \hline\noalign{{\vskip 1pt}}
{snapshot}
   \end{{tabular}}}};
\node[anchor=north west, inner sep=0pt, font=\sixpt, text=muted, text width={W - 0.3:.2f}cm, align=left] (bud)
  at ([yshift=-2.5pt]snap.south west) {{{note}}};
\node[fit=(tM)(msg)(snap)(bud), inner sep=0pt] (Afit) {{}};
\coordinate (Abot) at ([yshift=-4pt]0,0 |- Afit.south);
\begin{{scope}}[on background layer]
  \draw[box=env, fill=envF!70!white] (0,0) rectangle ({W:.2f},0 |- Abot);
\end{{scope}}

% ---------------------------------------------------------------- hidden
\node[anchor=north west, inner sep=0pt, text width={W - 0.3:.2f}cm, align=left] (hid)
  at ([xshift=0.15cm,yshift=-9pt]Abot) {{{hidden}}};
\draw[draw=rule, line width=0.5pt, dash pattern=on 2.2pt off 1.6pt, rounded corners=2pt]
  ([yshift=4pt]0,0 |- hid.north) rectangle ([yshift=-4pt]{W:.2f},0 |- hid.south);
\coordinate (Hbot) at ([yshift=-4pt]0,0 |- hid.south);

% ---------------------------------------------------------------- what the oracle does
\node[ttl] (tC) at ([xshift=0.15cm,yshift=-9pt]Hbot) {{What the oracle checks, skips and orders}};
\node[anchor=north west, inner sep=0pt] (steps) at ([yshift=-4pt]tC.south west)
  {{\begin{{tabular}}{{@{{}}l@{{\hspace{{3pt}}}}l@{{\hspace{{6pt}}}}>{{\raggedright\arraybackslash}}p{{{W - 0.3 - 3.3:.2f}cm}}@{{}}}}
    \ico{{zoomcheck}} & \tool{{check\_records}}() & \textit{{``{tex(d['check_reply'])}''}}\\[2pt]
    \ico[rule]{{message}} & \textcolor{{muted}}{{\tool{{ask\_buyer}}({topic_arg})}} & \textcolor{{muted}}{{skipped: worth
      {skval} $<$ price $c_q={num(d['c_q'])}$}}\\[2pt]
    \ico{{shoppingcart}} & \tool{{place\_order}}($b$) & $b=$ ({basis_words(bo, short)})\\
   \end{{tabular}}}};
\node[fit=(tC)(steps), inner sep=0pt] (Cfit) {{}};
\coordinate (Cbot) at ([yshift=-4pt]0,0 |- Cfit.south);
\begin{{scope}}[on background layer]
  \draw[box=agt, fill=agtF!70!white] ([yshift=4pt]0,0 |- Cfit.north) rectangle ({W:.2f},0 |- Cbot);
\end{{scope}}

% ---------------------------------------------------------------- outcome under the true type and state
\node[anchor=north, inner sep=0pt] (tab) at ([yshift=-6pt]{W / 2:.3f},0 |- Cbot)
  {{\begin{{tabular}}{{@{{}}l@{{\hspace{{9pt}}}}c@{{\hspace{{9pt}}}}c@{{}}}}
    \toprule
    & \textbf{{No-ask rule}} & \textbf{{Oracle}}\\
    \midrule
    basis $(\hat k,\hat\beta,\hat u)$ & {basis_words(bn, short)} & {basis_words(bo, short)}\\
    order ({' / '.join(short)}) & {order(ino)} & {order(io)}\\
    expected cost, true state & {money(C[ino][vi])} & {money(C[io][vi])}\\
    regret $r$ & {val(d['noask']['regret_norm'])} & {val(d['oracle']['regret_norm'])}\\
    $c_q\,n_{{\text{{ask}}}}+c_c\,n_{{\text{{check}}}}$ & 0 & $c_c={num(qcost)}$\\
    \midrule
    total cost & \textbf{{{val(d['noask']['total_cost'])}}} & \textbf{{{val(d['oracle']['total_cost'])}}}\\
    \bottomrule
   \end{{tabular}}}};

\end{{tikzpicture}}
\end{{document}}
"""


def main() -> None:
    (SRC / "fig-episode.tex").write_text(build(load()), encoding="utf-8")
    print("wrote", SRC / "fig-episode.tex")


if __name__ == "__main__":
    main()
