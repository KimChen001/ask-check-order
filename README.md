# Ask, Check, or Order?

A value-of-information benchmark for language agents in replenishment.

Work in progress. The test runs have not been done, so this page reports no results.

![Method overview](docs/figures/fig-overview.png)

## The question

An agent that gathers information for a decision should pay for a fact only when the fact can change the decision
by more than it costs. Whether language agents judge this well is hard to measure, because the value of information
is rarely known. This benchmark builds a setting in which it is computed.

## The task

A buyer asks an assistant for a replenishment order. The buyer may not say which item must not run out or whether
the budget can stretch, and may state a stock count or a delivery date that differs from last night's planning
snapshot. In each turn the agent calls one tool:

- `ask_buyer`: ask about the priority item or the budget (cost c_q);
- `check_records`: check the buyer's claim against the live records (cost c_c);
- `preview_plan`: see the solver's order and its cost for one basis (free, at most three per episode);
- `place_order`: end the episode on a basis.

The agent never writes order quantities. It chooses the basis (the priority item, the budget level, and whether to
use the buyer's number or the snapshot's), and a solver computes the order.

## How an episode is scored

- **Exact solver.** For every basis, a sample-average-approximation (SAA) mixed-integer program of holding and
  shortage cost is solved to proven optimality, once per scenario. The regret table holds the cost of every basis'
  order under every possible truth.
- **Episode cost.** The normalized regret of the order placed, under the true situation, plus the prices of the
  questions and checks. The primary metric averages the regret over what the agent had not yet learned when it
  ordered (a Rao-Blackwellized cost), which keeps the mean without raising the variance.
- **Oracle.** Buyers are scripted on public retail demand (M5 and Online Retail II) with known rates, so the
  Bayes-optimal ask-check-order policy follows by backward induction. Its values price every question and check,
  bound what asking can recover by the expected value of perfect information, and split any agent's expected excess
  cost into questions not worth their price, orders placed too early, and claims believed or rejected against the
  evidence.

## An example

One validation scenario, used only to illustrate the environment. The buyer's stock claim looks reliable from the
track record but is false. The oracle asks about the priority item and checks the claim. It does not ask about the
budget, because no basis comes close to it, so the answer could not change the order.

<p>
<img src="docs/figures/fig-episode.png" width="49%" alt="One episode: what the agent sees, what is hidden, and what the oracle asks">
<img src="docs/figures/fig-table-heatmap.png" width="49%" alt="The regret table of the same scenario">
</p>

## What will be compared

- Prompted open and frontier models, each in three information conditions: the text only; the text and the
  oracle's probability for each unknown; and both of these plus the whole regret table. How much of the gap between
  the text condition and the oracle disappears with full information separates missing knowledge from misjudging or
  miscomputing what information is worth.
- A pipeline that parses the text and hands it to the oracle, which separates reading from judging.
- Rule baselines.
- Qwen3-4B trained by reinforcement learning (GRPO) on regret alone, a probe of whether the value of information can
  be learned from cost.

## Status

- Built: the scenario generator, the environment and its tools, the exact solver and regret tables, the oracle, the
  rule baselines and the evaluation code.
- Not yet done: the test sets will be generated once, after the method and the analysis plan are frozen. Every
  result in the paper draft is a placeholder until then.

The full method, the prompt and tool schemas, the parameters and the proofs are in the paper draft,
[`paper/main.pdf`](paper/main.pdf).

## Layout

- `ia_*.py`: scenario generator, environment, exact solver, baselines, evaluation and training code.
- `orcd/`: cluster job scripts.
- `paper/`: the paper draft (`main.tex`, `refs.bib`, `figures/`) and its compiled PDF.
- `docs/figures/`: PNG copies of the paper's method figures, for this page.
- `release-plan.md`, `design-zh.md`, `progress-2026-12-02.md`, `abstract-draft.md`, `discussion-en.md`: plans and
  design notes.

Data, generated scenarios, runs, tables and caches are not in this repository. The M5 data may not be
redistributed, and the test scenarios stay unread until the frozen test run.

## License

The code is released under the MIT license (`LICENSE`). The data keep their sources' terms: the M5 competition rules
do not allow redistribution, and Online Retail II is under CC BY 4.0.

## Building the paper

```
cd paper
pdflatex main && bibtex main && pdflatex main && pdflatex main
```

The figures are rebuilt from `paper/figures/src`; see `paper/figures/FIGURES-README.md`.
