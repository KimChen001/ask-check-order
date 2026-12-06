# Abstract draft (ICML 2027) — 2026-12-02

Status: draft. Every result is a placeholder marked **[TBD]**. Nothing below reports a finding; the method has not
been trained yet. Numbers in brackets will come from the frozen test run only.

## Working title

Ask When It Pays: Training Replenishment Agents on Exact Solver Regret

## Abstract

Requests that reach enterprise agents are often incomplete and sometimes wrong. A buyer who asks for a
replenishment order may not say which item must not run out or whether the budget can stretch, and may state a stock
count or delivery date that the records could confirm but that is mistaken. An agent that never asks plans on wrong
assumptions; one that always asks wastes the buyer's time. We study when an agent should ask or verify in a setting
where the value of an answer can be computed exactly. The agent never writes order quantities: it chooses the basis
(priority item, budget level, whether to trust the buyer's claim) on which an exact sample-average-approximation
mixed-integer program computes the order, and each episode is scored by the solver's regret under the buyer's true
preferences and the true state, minus the cost of questions and checks. Buyers are scripted on public retail demand
data (M5, with a transfer test on Online Retail II), so the Bayes-optimal value-of-information policy can be computed
and serves as a reference. We train a 4B open-weight model with reinforcement learning on this reward. On held-out
scenarios the trained agent lowers total cost by **[TBD]** relative to the same model prompted and by **[TBD]**
relative to solver-based questioning rules, closing **[TBD]**% of the gap between never asking and the oracle. It
asks **[TBD]** fewer questions whose answer cannot change the order and adopts **[TBD]** fewer false claims. Prompted
models, including a 27B model, **[TBD: the measured gap — e.g. whether they ask questions that cannot change the order,
skip questions that would, or accept false claims]**.

(about 220 words)

## What each sentence needs before submission

| Sentence | Needs | Source |
|---|---|---|
| Gap of prompted models | pre-training 4B and 27B on ~100 validation scenarios (dev evidence; the abstract uses test numbers) | ORCD, Dec |
| Trained vs prompted, vs rules | main M5 test, paired bootstrap CI, Holm over the two primary comparisons | frozen test, Jan 9–12 |
| Gap closed | (B2 - agent) / (B2 - B5) on the test set | same |
| Valueless questions, false claims | design section 7 secondary metrics | same |
| Transfer | UCI transfer test; phrase and distribution shift tests | same |

## Can the setting be stated clearly?

One paragraph holds it, so the setting is not too complex to state. Two parts carry most of the words: the three
unknowns (priority item, budget level, claim truth) and the two costs (ask, check). If space gets tight, the first cut
to discuss is the budget-flexibility unknown (see progress report section 6 for how often it matters).
