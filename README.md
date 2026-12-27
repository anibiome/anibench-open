# AniBench 4.1.0

[**Open the interactive benchmark**](https://anibiome.github.io/anibench-open/) · [Compare studies](https://anibiome.github.io/anibench-open/explore.html) · [Score a trial](https://anibiome.github.io/anibench-open/explore.html#plan)

[Two-minute overview](https://anibiome.github.io/anibench-open/why.html) · [Scoring method](https://anibiome.github.io/anibench-open/method.html) · [Paper (PDF)](https://anibiome.github.io/anibench-open/anibench.pdf) · [Python engine](src/anibench/engine.py) · [Browser engine](site/engine.mjs) · [Study cards](studies/)

AniBench measures how well a trial or dataset captures a person as a coupled, changing biological system. A large count of correlated markers can hide missing observations. The benchmark asks which distinct signals were measured, how often they were followed in the same people and whether systems were observed together.

## Intelligence Bench

Can a model predict recovery, effort and cross-system changes on held-out people? The [blind protocol](docs/METHOD.md#intelligence-bench) tests recovery, lagged joint events, sparse inputs, randomized arm contrasts and answer integrity. It requires a positive lower 95% bound against every required comparator. Missing support stays visible. An independent custodian retains the key and records the commitment before reveal.

```sh
anibench bench-protocol --json
anibench freeze --tasks blind.json --answers predictions.jsonl --out lock.json
anibench grade --lock lock.json --key held.json --json
anibench improve vital --budget-usd 10000 --max-hours 200 --steps 2 --json
```

**Independent blind entry is open.** Tests verify the protocol contracts, [task](src/anibench/data/task.schema.json) and [answer](src/anibench/data/answer.schema.json) schemas, forecast freeze and grading arithmetic. No external entrant has submitted a pre-committed forecast against a sealed key of unseen longitudinal human outcomes.

## What the iPOP rerun found

**Personal history beat whole-layer ridge on all six next-visit tasks.** At the same visit, predicting hidden clinical measurements from the other five layers gave a gain of **+19.7% [+16.9, +22.0]** against the training mean. For the next visit, the baseline used just each marker’s last value and running mean. A negative gain means higher squared error for ridge.

| Next-visit gain | Clinical | Immune | Microbiome | Metabolome | Proteome | Transcriptome |
|---|---:|---:|---:|---:|---:|---:|
| vs. personal history | −11.0% | −26.4% | −16.3% | −22.4% | −8.5% | −1.0% |

Version 4.1.0 publishes the [rerun constants](src/anibench/data/constants.json) from iPOP and the plasma-exchange trial and all [12 iPOP results](paper/paper.md#prediction-in-ipop) with 90% intervals. The [calibration](docs/METHOD.md#prediction-and-calibration) used five outer and three inner person-disjoint folds for prediction. Training data alone determined feature filters, ranks and penalties. Only observed targets contributed to fitting and scoring.

## Study design scores

Scores describe measurement and intervention opportunities. They are independent of treatment outcomes. The catalogue is a set of examples selected under [published criteria](docs/SEARCH.md).

## Observe, top five

<!-- board:observe -->

| | Study | People | Score | 90% range | Place |
|---|---|---:|---:|---:|---:|
| 1 | UK Biobank | 502,655 | **10.1** | 9.8 to 11.3 | 1 |
| 2 | HPP | 13,000 | **6.5** | 5.7 to 6.9 | 2 |
| 3 | Rotterdam Study | 17,931 | **5.2** | 4.2 to 6.0 | 3 to 5 |
| 4 | MESA | 6,814 | **5.2** | 4.6 to 5.6 | 3 to 4 |
| 5 | Arivale | 6,223 | **4.7** | 3.8 to 4.9 | 4 to 9 |

<!-- end -->

## Intervene, top five

<!-- board:intervene -->

| | Study | People | Score | 90% range | Place |
|---|---|---:|---:|---:|---:|
| 1 | DIRECT-PLUS | 294 | **1.24** | 0.84 to 1.45 | 1 to 2 |
| 2 | VITAL | 25,871 | **1.14** | 0.77 to 1.44 | 1 to 3 |
| 3 | COSMOS | 21,442 | **0.99** | 0.73 to 1.18 | 2 to 3 |
| 4 | PREDIMED | 7,447 | **0.84** | 0.67 to 0.96 | 4 to 5 |
| 5 | DPP / DPPOS | 3,234 | **0.84** | 0.69 to 0.99 | 4 to 5 |

<!-- end -->

## Repeat coverage, top five

Share of effective reference capacity observed at least once, 3, 6 and 10 times. The once column is W divided by total reference capacity. Later columns use the kth highest daily coverage in each system. Depth D separately measures elapsed transitions.

<!-- board:person_depth -->

| | Study | People | Once | 3 times | 6 times | 10 times |
|---|---|---:|---:|---:|---:|---:|
| 1 | ELITE | 31 | **49.2** | 27 | 4 | 4 |
| 2 | hPOP | 322 | **46.1** | 0 | 0 | 0 |
| 3 | Pioneer 100 | 108 | **41.9** | 37 | 0 | 0 |
| 4 | S3WP | 101 | **40.2** | 36 | 19 | 0 |
| 5 | iPOP | 112 | **38.6** | 38 | 38 | 29 |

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

Use Python 3.11+, Node 22+, Pandoc and Chrome (or WeasyPrint). Run `make setup`, `make build`, `make pdf`, `make pack`, then `make test`. The publication build reads study cards, the two [calibration exports](calibration/README.md) and the separate [historical split-half record](src/anibench/data/validation.json). It needs no participant data. The engine combines the measured constants with editable costs and times from [reference.json](src/anibench/data/reference.json).

Run `node tests/site-smoke.mjs` for the local HTTP and headless Chrome checks. Set `CHROME` to the browser executable when needed. The `--offline` option checks data and local targets without launching a browser.

## Status

The [disclosures](docs/ABOUT.md) cover ANI funding, products, patent applications and participating studies. Prospective validation of the design score against replication yield remains open.

Code is [Apache-2.0](LICENSE). Study cards and results are [CC BY 4.0](LICENSE-DATA).
