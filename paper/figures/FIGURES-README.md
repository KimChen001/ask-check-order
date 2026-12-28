# Method figures

**12/13: Figure 2 and the heatmap moved from val-00234 to val-00038.** val-00234's claim used the template
claim_po_early[18] ("can ship PO-2484 as soon as 9/9"), a ship date that the generator treats as the arrival date;
an outside reader found it, and the paper's release appendix now reports it with a check without those scenarios.
The experiment session's scan (`outputs/fig2/`, validation only) proposed val-00038: a late claim ("Note PO-2269 moved
out to Sep 12.") from a buyer with 7 of 10 confirmed (posterior 0.67), false, checked by the oracle (c_c 0.0125 at
c_q 0.05), adopted by the No-ask rule (regret 3.615); the oracle skips the budget question (worth 0) and has regret 0.
Figure 1's quote and track record follow it. `fig_episode.py` and `fig_table_heatmap.py` now check the story's shape
rather than val-00234's values; the heatmap's colour scale runs to 15 (largest regret 14.58). The sections below on
val-00234 are kept as history.

The paper has 13 figures, all vector PDFs, plus the sources that make them. `figure1-draft.*` is the earliest draft
and has not been changed. The table below says what each one shows; `main.tex` has the captions and the numbers.

| File | Size | What it shows |
|---|---|---|
| `fig-overview.pdf` | 6.73 x 2.32 in, full width | Left two-thirds: the environment. It shows the buyer and records, the agent with its four actions, the order assumptions, the exact SAA solver and its table, and the episode's cost = regret + prices paid. Right third: the three information conditions, and one schematic bar of the gap to the oracle split into probability, consequence and use parts |
| `fig-episode.pdf` | 3.23 x 3.46 in, one column | One v2 validation episode (val-00038 since 12/13): what the agent sees, what is hidden, what the oracle checks, skips and orders, and the No-ask rule against the oracle |
| `fig-table-heatmap.pdf` | 3.08 x 3.03 in, one column | The 16 x 16 regret table of the same scenario. The true type, the No-ask row and the diagonal are marked |
| `fig-parts.pdf` | 3.42 x 2.80 in, one column | Appendix. (a) Each prompted model's text-condition gap to the oracle as shares of the use, consequence and probability parts, with the use share's 95% interval and the gap; (b) the same gap by decision (Proposition 1) |
| `fig-teaser.pdf` | 3.25 x 3.08 in, one column | Figure 1. (a) test-main-00054: what each answer is worth against its price, and what each model pays for; (b) what each method spends on overpriced answers in the three runs (`fig_teaser.py`, `teaser-test-main.json`: `not_worth`, written by `make_teaser_data.py`) |
| `fig-curves.pdf` | 6.75 x 2.47 in, full width | Figure 3. How often each model pays for a fact, by its worth over its price, main test (`fig_curves.py`, `worth-curves.json`, written by `make_curves_data.py`) |
| `fig-ratio.pdf` | 3.25 x 1.83 in, one column | Figure 4. Spending on overpriced answers as a multiple of the exact planner's, with intervals and the range over the planner's versions (`fig_ratio.py`, `ratio-to-planner.json`, `make_ratio_data.py`) |
| `fig-curves-cargo.pdf` | 6.75 x 2.47 in, full width | Appendix. Figure 3 for air cargo (the same script and data file) |
| `fig-carry.pdf` | 3.25 x 1.68 in, one column | Appendix. Steepness and bar of the pay curves in both domains (`fig_carry.py`, `steepness-and-bar.json`, `make_carry_data.py`) |
| `fig-money.pdf` | 3.25 x 1.33 in, one column | Appendix. Air cargo: what an episode costs, in three parts (`fig_money.py`, `what-money-buys.json`, `make_money_data.py`) |
| `fig-loss.pdf` | 3.25 x 1.72 in, one column | Appendix. Where the loss arises in text, by decision, both domains (`fig_loss.py`, `loss-by-decision.json`, `make_loss_data.py TABLES_DIR` from `decisions.csv` and `decisions_air_cargo.csv`) |
| `fig-paying.pdf` | 3.25 x 2.00 in, one column | Appendix. How often the ten models pay when nothing is worth its price (`fig_paying.py`, `story-test-main.json`) |
| `fig-story.pdf` | full width | Appendix C since 12/24 (`fig_story.py`, `story-test-main.json`) |

The result figures use one teal hue from light to dark, plus grey. `fig-parts` uses mid-tone fills instead of the pastels (blue use, green consequence, yellow probability, as in
Figure 1; purple, orange, rose and hatching in panel b). The pastels failed the dataviz palette validator's
adjacent-segment checks; these pass. Every segment has a dark outline, and shares of at least 8% are printed.

The three method figures use the paper's fonts (Times text and Computer Modern maths, from `\usepackage{times}`) at 6–8 pt print
size. They have a white background and soft pastel fills (blue, yellow, green, purple) that stay distinct under the
common colour-vision deficiencies. No meaning is carried by colour alone: every coloured part also has a label. Icons
are Tabler icons (MIT licence, `src/icons/LICENSE-tabler.txt`), drawn as vector paths.

## Rebuild

```
cd paper/figures/src
python build_figures.py all                 # or: overview | episode | heatmap | parts
python build_figures.py all --png <dir>     # also writes 300-dpi PNG previews at print size
```

Requirements:
- Tectonic. The default path is `C:\Users\chinc\tools\tectonic-0.17.0\tectonic.exe`; set `TECTONIC` to override it.
- Python with numpy.
- `pymupdf`, for the previews only.

How the scripts get their numbers:
- `fig_episode.py` and `fig_table_heatmap.py` read the numbers through `figdata.py`.
- `figdata.py` imports the environment's own code (`ia_gen`, `ia_table`, `ia_policies`, `ia_env`), read only.
- It forces `IA_VERSION=v2`, so it uses `scenarios-v2/` and `tables-v2/`, validation split only.
- Nothing runs a model, calls an API or the solver, or reads a test window.
- `python figdata.py` prints the episode's record and writes `src/figdata-<SID>.json` (now `figdata-val-00038.json`).
  The old v1 file `figdata-val-00091.json` was removed on 12/07; `figdata-val-00234.json` is kept as the record of the
  12/07–12/13 figures.

Other tools:
- `python icons.py` regenerates `src/figicons.tex` from the SVGs cached in `src/icons/`. It downloads only icons that
  are missing.
- `src/icon-sheet.tex` is a contact sheet for checking the icons, not a figure.

| Figure | Source |
|---|---|
| fig-overview | `src/fig-overview.tex` (hand-written TikZ) |
| fig-episode | `src/fig_episode.py` → `src/fig-episode.tex` (generated) |
| fig-table-heatmap | `src/fig_table_heatmap.py` → `src/fig-table-heatmap.tex` (generated) |
| fig-parts | `src/fig_parts.py` → `src/fig-parts.tex` (generated from the untracked `results-T1-primary-2026-12-13.json`, the frozen T1 analysis, and `results-T1-flash-2026-12-13.json`, DeepSeek V4.1 Flash's run of the same analysis; the earlier descriptive file is still read if given; each file's SHA-256 is written into the .tex) |
| shared | `src/figstyle.tex` (colours, styles), `src/figicons.tex` (icons, generated by `src/icons.py`) |

## Figure 1 (v4, 12/07)

This version follows the panel's request. In the earlier version, five of eight reviewers read the figure as "the RL
agent is the method".

**Removed:** GRPO, LoRA, Qwen and the reward/training band.

**Left two-thirds: the environment.**
- The buyer's message and track record are those of val-00234, so they match Figure 2.
- The snapshot is seen by the agent; the live records are hidden.
- The hidden facts are the priority item, the budget, and whether the claim is true.
- The agent takes one action per turn: ask the buyer (price $c_q$), preview a plan (free, at most 3), check a record
  (price $c_c$), or order.
- Order assumptions, with "(basis)" in parentheses only. The example is "yogurt is the priority · budget fixed · the
  records are right", which is illustrative, not a scenario's. Rendered text in the figures avoids the paper's banned
  words (trust, belief, defer, persuade, credence).
- The exact SAA solver and a small table motif. The motif is not data.
- Cost = regret + prices paid, written as $r+\psi\,\mathbf{1}_{\text{cut}}+c_q n_{\text{ask}}+c_c n_{\text{check}}$, the
  paper's eq. (3) with the sign flipped.

**Right third: three information conditions.**
- The conditions are stacked: (1) text only; (2) + probabilities of the hidden facts; (3) + outcome table, meaning what
  each order would cost under each truth, with the truth still hidden.
- An arrow leads to one bar on a cost axis. Its left end is the oracle (0) and its right end is condition (1). Its
  segments, from left to right:
  - use: oracle to (3);
  - consequence: (3) to (2);
  - probability: (2) to (1).
- A brace marks probability + consequence as "missing information"; another brace marks "use".
- The bar has no numbers. It is marked "schematic: no results", and its segment widths mean nothing.

## Figure 2 and the heatmap: why val-00234 (v2)

The v1 example, val-00091, no longer shows the story under v2. A stock check now costs 1.5 $c_q$ = 0.075, which is
more than the check is worth there (0.034). So the oracle adopts the claim, just as the No-ask rule does.

**The scan, 12/07, read only.**
- Of the 500 v2 validation scenarios, 42 have a false claim that the oracle checks: 38 purchase-order claims and 4
  stock claims.
- Ten of the 42 have three items, which gives a 16 x 16 table.
- Among those ten, three claims are more likely true than not, by the posterior from the track record:
  - val-00038: posterior 0.68; the priority item is hinted, so the oracle only checks;
  - val-00277: posterior 0.59; the oracle asks, then checks;
  - val-00234: posterior 0.93.
- val-00234 was chosen:
  - its false claim is the most plausible;
  - its price is a training price ($c_q$ = 0.15);
  - the oracle in it skips a question whose value is below its price.

**val-00234.**
- Setting: store WI_3, decision date 2014-08-30, lead time 7 days, protection interval 14 days. The order must cover
  demand through 2014-09-13, and only POs due by then count.
- Budget: $180. The message says it can stretch ("flexible", $234).
- Items: FOODS_1_218, FOODS_3_672 and HOUSEHOLD_1_517.

**The claim.**
- The message says: "Elmstead Grocers Supply can ship PO-2484 as soon as 9/9."
- In the snapshot, PO-2484 (90 FOODS_3_672 + 60 HOUSEHOLD_1_517) is due 2014-09-23, after the cover date. The claim
  says 2014-09-09, inside it.
- The claim is false: the check returns "Supplier shipping confirmation for PO-2484: delivery on 2014-09-23."
- Track record: 10 of the last 10 corrections confirmed. The oracle's posterior that the claim is true is 0.932.

**Hidden:** the priority item is FOODS_3_672; the budget is flexible, as stated.

**Prices:**
- $c_q$ = 0.15.
- $c_c$ = 0.0375. A PO lookup costs 0.25 $c_q$; a stock count would cost 1.5 $c_q$ = 0.225.
- $\psi$ = 0.25. Neither order below overspends the true budget, so $\psi$ is not charged in either total.

| | No-ask rule | Oracle |
|---|---|---|
| actions | none | `check_records()`, then `place_order`; does not ask for the priority item: the question is worth 0.022, less than its price 0.15 |
| basis | (none, flexible, buyer) | (none, flexible, snapshot) |
| order 218 / 672 / 517 | 12 / 0 / 0 | 12 / 65 / 49 |
| expected cost under the truth | $15.03 | $2.63 |
| regret $r$ | 5.199 | 0.085 |
| prices paid | 0 | 0.0375 |
| total cost | 5.199 | 0.122 |

The best order for the true state is 0 / 76 / 46, with an expected cost of $2.43. The oracle's regret of 0.085 is the
price of not knowing the priority item. It chose to bear that rather than pay 0.15 for the question.

**Heatmap.**
- Regrets lie in [0, 5.25]. The colour scale is square-root Greens up to 5.5, with ticks 0, 0.1, 0.5, 1, 2 and 5.
- Rows on the buyer's value under claim-false truths: 1.62–5.25. These orders count 150 units that arrive too late.
- Rows on the snapshot value under claim-true truths: 0.47–1.11.
- The other two blocks: 0–0.81 and 0–0.06.
- 32 cells include the overspend charge $\psi$, where an order spends over that truth's budget.
- In the true column, the No-ask cell is 5.199 and the oracle's cell is 0.085.

No per-scenario table check covers val-00234. The v1 check files in `outputs/` cover v1 only, and the 12/04 SAA checks
do not include it.

Validation data are development data. The figures use them only to illustrate the environment.

## Draft caption sentences (v2 numbers)

`main.tex` keeps the captions. These are suggestions for the parts the new data change:

- **Figure 1.** The current caption still fits.
  - The comment above the figure (main.tex line 88) names val-00091. The sentence now comes from val-00234.
- **Figure 2:** "One validation episode (val-00234). The buyer, whose last 10 corrections were all confirmed, says
  PO-2484 can ship as soon as 9/9; the snapshot has it due Sep 23, after the order's cover date (Sep 13), and the
  snapshot is right. The No-ask rule adopts the claim, counts 150 units that will arrive too late, and has regret
  $5.199$. The oracle checks the record ($c_c=0.0375$), does not ask for the priority item, whose answer is worth
  $0.022$ here, less than $c_q=0.15$, and orders on the snapshot: regret $0.085$, total cost $0.122$."
- **Heatmap:** "... In the true column, the No-ask basis, which adopts the claim, has regret $5.199$ and the oracle's
  basis $0.085$. Adopting a false early-delivery claim costs $1.6$ to $5.3$ under every truth with a false claim;
  ignoring a true one costs $0.5$ to $1.1$. Cells include the overspend charge $\psi=0.25$ where the order spends over
  that truth's budget."

## Placement

Since 2026-12-04 the figures are in `main.tex`, at the owner's request:
- Figure 1 (`fig:overview`): full width.
- Figure 2 (`fig:episode`): one column, environment section.
- Heatmap (`fig:table`): Appendix C.

Figure 2 grew from 3.30 in to 3.46 in. The v2 snapshot must also show the open purchase orders, so the message and
the snapshot are now stacked instead of side by side. Figure 1 shrank from 2.52 in to 2.32 in.
