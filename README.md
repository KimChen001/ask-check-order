# Ask, Check, or Order?

A value-of-information benchmark for language agents in replenishment. Work in progress.

An agent receives an incomplete order request from a simulated buyer. It can ask the buyer a question, check a
record, or place the order. An exact solver prices every outcome, so each method's cost can be compared with an
oracle that knows the true demand distribution and the costs of asking and checking.

Status: the test run has not been done. Every result in the paper is a placeholder.

## Layout

- `ia_*.py`: scenario generator, environment, exact solver, baselines, evaluation and training code.
- `orcd/`: cluster job scripts.
- `paper/`: the paper draft (`main.tex`, `refs.bib`, `figures/`) and its compiled PDF.
- `design-zh.md`, `progress-2026-12-02.md`, `abstract-draft.md`, `discussion-en.md`: design notes.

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
