# AniBench 3.4

[**Open the interactive benchmark**](https://anibiome.github.io/anibench-open/) · [Compare studies](https://anibiome.github.io/anibench-open/explore.html) · [Score a trial](https://anibiome.github.io/anibench-open/explore.html#plan)

[Two-minute overview](https://anibiome.github.io/anibench-open/why.html) · [Scoring method](https://anibiome.github.io/anibench-open/method.html) · [Paper draft (PDF)](https://anibiome.github.io/anibench-open/anibench.pdf) · [Python engine](src/anibench/engine.py) · [Browser engine](site/engine.mjs) · [Study cards](studies/)

AniBench estimates how much a study can teach us from what it measures, in whom and how often. A high score tells you about the design. It cannot tell you whether a treatment worked.

<p align="center"><img src="paper/figures/gap.svg" alt="Depth per person against number of people. No study reads even half of one person." width="860"></p>

Clinical trials were built for people to read: one question, a few measurements, one answer. A future superintelligence could read a whole body at once, but it can only learn from what was measured. AniBench shows how much of human biology a trial can teach us. Use it to learn from past trials, to see where yours stands, and to design a better one.

[Read the paper](paper/paper.md) · [Check the assumptions](docs/METHOD.md) · [Add a study](CONTRIBUTING.md)

| Score | What it asks |
|---|---|
| **Observe** | How is each body system organised, how do systems fit together, and how do they change? |
| **Intervene** | What does a treatment do, which systems respond together, and who responds? |
| **Whole Human** | The average of both |
| **Depth per person** | How much of one participant's body does the study read, and how often? |

Scores are percentages of everything on the bench. The studies below are examples. There are hundreds of thousands of other trials, and the place that matters is the one for yours.

## Observe, top five

<!-- board:observe -->

| | Study | People | Score | 90% range | Place |
|---|---|---:|---:|---:|---:|
| 1 | UK Biobank | 502,655 | **8.3** | 8.0 to 9.6 | 1 |
| 2 | Framingham | 9,219 | **6.4** | 5.3 to 7.0 | 2 |
| 3 | MESA | 6,814 | **5.3** | 4.5 to 5.8 | 3 |
| 4 | HPP | 13,000 | **4.3** | 3.8 to 4.7 | 4 to 6 |
| 5 | TEDDY | 8,676 | **4.3** | 3.3 to 4.5 | 4 to 8 |

<!-- end -->

## Intervene, top five

<!-- board:intervene -->

| | Study | People | Score | 90% range | Place |
|---|---|---:|---:|---:|---:|
| 1 | DIRECT-PLUS | 294 | **1.21** | 0.87 to 1.43 | 1 |
| 2 | COSMOS | 21,442 | **0.97** | 0.74 to 1.13 | 2 |
| 3 | DO-HEALTH | 2,157 | **0.65** | 0.52 to 0.83 | 3 to 4 |
| 4 | VITAL | 25,871 | **0.59** | 0.42 to 0.77 | 3 to 5 |
| 5 | DPP / DPPOS | 3,234 | **0.53** | 0.45 to 0.67 | 4 to 5 |

<!-- end -->

## Depth per person, top five

How much of one participant's body a study reads at least once, 3, 6 and 10 times. The number of people does not matter here. A wide study and a dense one are both deep, in different ways.

<!-- board:person_depth -->

| | Study | People | Once | 3 times | 6 times | 10 times |
|---|---|---:|---:|---:|---:|---:|
| 1 | ELITE | 31 | **41.6** | 20 | 6 | 6 |
| 2 | hPOP | 322 | **41.4** | 0 | 0 | 0 |
| 3 | S3WP | 101 | **37.1** | 24 | 11 | 0 |
| 4 | Milieu Intérieur | 1,000 | **30.3** | 0 | 0 | 0 |
| 5 | Pioneer 100 | 108 | **28.8** | 16 | 0 | 0 |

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

The third command asks what the same trial would teach us with a thousand people, half of them left as they were. `improve` lists the changes that would add most to a design. `anibench draft NCT01745263` turns a trial on ClinicalTrials.gov into a first draft of a study card.

To open the website on your machine, run `make site` and go to `http://localhost:8765`. `make pack` writes a copy that opens with a double-click, to send to someone. The website answers the same questions with buttons, including "what if we added functional MRI?".

## How it works

One formula decides everything: `credit = m·τ² / (1 + m·τ²)`, the exact Bayesian share of uncertainty about one question that a study removes. Each of the 16 body systems carries its parameter-free Shannon bit-depth weight `log₂(reference features)` (introduced after a phone-only app exploit broke flat weights; three separate trial and timing settings remain explicit methodological judgements), and a pair receives the product of the two weights. The score averages each family by resolution, then combines families by their question counts. `τ` is the typical size of the true answer, measured on public human data. `m` is the information the study brings across people, co-timed visits, durability horizons and fair comparisons. In within-dataset 50/50 split-half checks on the same two datasets supplying the `τ` constants (iPOP and plasma exchange), AniBench separates from a simple `systems × log(N) × √features` baseline on the `n = 5` matched linkage/visit designs (`ρ = 1.00` vs. `0.00`, `5.2×` empirical cross-system recovery gain), while overall correlations match the simple baseline (`0.96` vs. `0.95` on iPOP; `0.77` vs. `0.80` on plasma exchange, `0.96` across randomised trials). There are no bonus points and no penalties, and the result of a study never affects its score.

- [Method](docs/METHOD.md): every rule, and every change since we froze it
- [Explainer](docs/WHY.md): the whole idea in two minutes
- [Paper](paper/paper.md): why we built it, what we found and what could be wrong
- [Calibration](calibration/README.md): rebuild the constants from public data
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

## Status

3.4. The benchmark is not peer reviewed. Within-dataset split-half checks on iPOP and plasma-exchange data (the same two datasets supplying the `τ` constants) test construct validity; prospective discovery yield across independent published studies is the next falsification gate. ANI, a public benefit corporation, built it and runs some of the studies in it. They go through the same code and rules as all others.

Code is [Apache-2.0](LICENSE). Study cards and results are [CC BY 4.0](LICENSE-DATA).
