# AniBench 4.0.0

[**Open the interactive benchmark**](https://anibiome.github.io/anibench-open/) · [Compare studies](https://anibiome.github.io/anibench-open/explore.html) · [Score a trial](https://anibiome.github.io/anibench-open/explore.html#plan)

[Two-minute overview](https://anibiome.github.io/anibench-open/why.html) · [Scoring method](https://anibiome.github.io/anibench-open/method.html) · [Paper draft (PDF)](https://anibiome.github.io/anibench-open/anibench.pdf) · [Python engine](src/anibench/engine.py) · [Browser engine](site/engine.mjs) · [Study cards](studies/)

AniBench measures how well a trial or dataset captures a person as a coupled, changing biological system. A large count of correlated markers can hide missing observations. The benchmark asks which distinct signals were measured, how often they were followed in the same people and whether systems were observed together.

## Study design scores

Scores describe measurement and intervention opportunities. They are independent of treatment outcomes. The catalogue is a set of examples selected under [published criteria](docs/SEARCH.md).

## Observe, top five

<!-- board:observe -->

| | Study | People | Score | 90% range | Place |
|---|---|---:|---:|---:|---:|
| 1 | UK Biobank | 502,655 | **9.5** | 9.1 to 10.7 | 1 |
| 2 | HPP | 13,000 | **6.6** | 5.9 to 7.2 | 2 |
| 3 | Rotterdam Study | 17,931 | **4.7** | 3.9 to 5.5 | 3 to 7 |
| 4 | MESA | 6,814 | **4.6** | 4.2 to 5.0 | 3 to 5 |
| 5 | Arivale | 6,223 | **4.5** | 3.8 to 4.7 | 4 to 8 |

<!-- end -->

## Intervene, top five

<!-- board:intervene -->

| | Study | People | Score | 90% range | Place |
|---|---|---:|---:|---:|---:|
| 1 | DIRECT-PLUS | 294 | **1.29** | 0.88 to 1.51 | 1 |
| 2 | VITAL | 25,871 | **0.99** | 0.69 to 1.24 | 2 to 3 |
| 3 | COSMOS | 21,442 | **0.89** | 0.65 to 1.06 | 2 to 3 |
| 4 | DPP / DPPOS | 3,234 | **0.75** | 0.62 to 0.88 | 4 |
| 5 | PREDIMED | 7,447 | **0.69** | 0.55 to 0.79 | 5 to 6 |

<!-- end -->

## Repeat coverage, top five

Share of effective reference capacity observed at least once, 3, 6 and 10 times. The once column is W divided by total reference capacity. Later columns use the kth highest daily coverage in each system. Depth D separately measures elapsed transitions.

<!-- board:person_depth -->

| | Study | People | Once | 3 times | 6 times | 10 times |
|---|---|---:|---:|---:|---:|---:|
| 1 | ELITE | 31 | **50.5** | 27 | 5 | 5 |
| 2 | hPOP | 322 | **45.2** | 0 | 0 | 0 |
| 3 | Pioneer 100 | 108 | **41.1** | 36 | 0 | 0 |
| 4 | S3WP | 101 | **39.6** | 35 | 20 | 0 |
| 5 | iPOP | 112 | **37.2** | 37 | 37 | 28 |

<!-- end -->

If a study reports an assay, it counts. A place in the ranking needs independent ethics committee review, a public paper and at least 10 people. Self-experiments, exploratory pilots and very small studies are one click away on the website, or via `anibench rank --biohacking`.

## Try it

You need Python 3.11 or newer. There is nothing else to install.

```bash
git clone https://github.com/anibiome/anibench-open.git
cd anibench-open
python -m pip install -e .
```
```bash
anibench rank --bench intervene
anibench rank --bench wxd
```
```bash
anibench score pearl
```
```bash
anibench score pearl --people 1000 --compare half
```
```bash
anibench improve ipop-106
```

The sample-size example asks what the same trial would teach us with a thousand people, half of them left as they were. `improve` ranks changes by joint efficiency and reports gains per $1,000 and participant-hour. `anibench draft NCT01745263` turns a trial on ClinicalTrials.gov into a first draft of a study card.

To open the website on your machine, run `make site` and go to `http://localhost:8765`. `make pack` writes a copy that opens with a double-click, to send to someone. The website answers the same questions with buttons, including the marginal cost of another panel.

## How it works

Count each questionnaire composite once and merge duplicate analytes. For nonzero panel spectra, **d<sub>eff</sub> = (Σλ)² / Σλ²**. Where spectra are unavailable, documented RMS correlations bound the reference capacity and panel coverage. Width sums the best effective coverage per system. Depth counts linked repeats in elapsed time, discounted by 1/(1 + calendar reversals). **W × D** gives effective dimension-visits per person. With m measured systems, normalized Laplacian connectivity λ₂ and weakest longitudinal bridge B give **coordinated W × D = W × D × B × min(1, λ₂(m − 1)/m)**, zero for an empty design. The planner recomputes both benches for each change and reports **1,000 ΔWhole / ΔUSD** and **ΔWhole / Δparticipant-hours**. Whole Human averages Observe and Intervene, with zero intervention contribution for observational designs. Displayed rates use percentage points. Unit prices and minutes are editable assumptions.

- [Method](docs/METHOD.md): every rule, and every change since we froze it
- [Explainer](docs/WHY.md): the whole idea in two minutes
- [Paper](paper/paper.md): why we built it, what we found and what could be wrong
- [Calibration](calibration/README.md) describes the inputs used to estimate the empirical priors.
- [Study cards](docs/STUDY_CARDS.md): how a study is written down
- [Search](docs/SEARCH.md): how we look for studies, and how to name one we missed
- [About](docs/ABOUT.md): who is behind it, and our conflicts of interest

## Add a study or challenge a score

The website scores your own study without uploading it: load a study card, a spreadsheet with one assay per line, or a trial number. To add it for everyone, send one small JSON file to [`studies/`](studies). See [CONTRIBUTING](CONTRIBUTING.md). If you think a score is wrong, open an issue with the source. We would rather fix it than defend it.

## What is where

```text
src/anibench/   scoring engine, planner and command line, with no dependencies
studies/        one card per study
site/           website: the story, the examples, the planner, and a JavaScript copy of the engine
calibration/    download the public data and measure the constants
paper/          paper and figures, with numbers filled in from the results
tests/          simulated trials, attempts to cheat, Python against JavaScript
```

## Build and audit

Use Python 3.11+, Node 22+, Pandoc and Chrome (or WeasyPrint). Run `make setup`, `make build`, `make pdf`, then `make test`. The publication build reads the study cards and [split-half validation record](src/anibench/data/validation.json). It does not train models or require participant data. For calibration experiments, use `--out build/calibration` in a separate run. The calibration script estimates the priors and model baselines. Its output omits the v4 planning units, so keep the distributed `src/anibench/data/constants.json` intact.

Run `node tests/site-smoke.mjs` for the local HTTP and headless Chrome checks. Set `CHROME` to the browser executable when needed. The `--offline` option checks data and local targets without launching a browser.

## Status

Version 4.0.0 is a research draft. The [disclosures](docs/ABOUT.md) cover ANI funding, products, patent applications and participating studies. Prospective validation of the design score against replication yield remains open.

Code is [Apache-2.0](LICENSE). Study cards and results are [CC BY 4.0](LICENSE-DATA).
