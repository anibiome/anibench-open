# AniBench 4.0.0

[**Open the interactive benchmark**](https://anibiome.github.io/anibench-open/) · [Compare studies](https://anibiome.github.io/anibench-open/explore.html) · [Score a trial](https://anibiome.github.io/anibench-open/explore.html#plan)

[Two-minute overview](https://anibiome.github.io/anibench-open/why.html) · [Scoring method](https://anibiome.github.io/anibench-open/method.html) · [Paper draft (PDF)](https://anibiome.github.io/anibench-open/anibench.pdf) · [Python engine](src/anibench/engine.py) · [Browser engine](site/engine.mjs) · [Study cards](studies/)

AniBench measures effective width and longitudinal depth per person, compares trial upgrades by cost and participant time, and evaluates predictions from a human-body world model. ANIPedia is a separate external evidence node. Empirical tasks and study-design estimates use different inputs.

<!-- results -->

## 5-Cohort Empirical Leaderboard + External Replication

**330.41 W × D per person** is the arithmetic mean of five primary indices. Each cohort contributes once. Blood masking and GEEF shift are secondary tests. **All five tracks fail** the strict gate.

Five independent human cohorts used 5-fold person-disjoint cross-validation and 2,000 paired person-bootstrap draws for 95% intervals. Each case must beat every applicable comparator. The lower bound for equal-person baseline loss minus candidate loss must exceed zero. The gate uses MSE for regression and Brier loss for flare prediction.

The empirical index uses mean distinct observed inputs per person (W) and eligible rows per person (D). Sample sizes refer to each task. A row can represent a transition. The planning calculator estimates effective dimensions and linked visits from study cards.

| Track and task | People / rows | W × D | Held-out candidate | Gate |
|---|---:|---:|---|---|
| NHANES · full | 12,117 / 12,117 | 16.45 | MSE 0.01953, R² 0.6353 | **FAIL** |
| NHANES · blood only | 12,117 / 12,117 | 14.45 | MSE 0.02324, R² 0.5659 | **FAIL** |
| Stanford iPOP · next IL-6 | 84 / 800 | 1473.36 | MSE 0.05251, R² 0.3332 | **FAIL** |
| HMP2 / iHMP IBD · flare | 96 / 529 | 45.23 | AUROC 0.8499, AUPRC 0.5800, Brier 0.0788, ECE 0.0262 | **FAIL** |
| GSE130588 · week 4 | 43 / 43 | 20.00 | MSE 0.69925 | **FAIL** |
| GEEF Olink · state | 97 / 97 | 96.99 | MSE 0.08498, R² 0.2333 | **FAIL** |
| GEEF Olink · shift | 92 / 92 | 107.99 | MSE 0.09597, R² 0.2191 | **FAIL** |

HMP2 captured **75.0%** of flare events (54/72) with 133 tests on a 25% budget. The outcome was next fecal calprotectin above 250. The paired loss intervals include zero against ExtraTrees, logistic and single.

### Zero-refit external replication

The Dynamic Composite Factory froze parameters in NHANES Cycle I (n = 6,220) before testing a blind Cycle J (n = 5,897). Person overlap was zero. Only the full NHANES panel passed in this unaligned transfer analysis. The required-comparator gate across transfers **failed**.

| Destination and panel | People / rows | Factory R² | Best Single R² | Flat Ridge R² | Gate |
|---|---:|---:|---:|---:|---|
| NHANES J · full | 5,897 / 5,897 | +0.5225 | +0.4556 | +0.4962 | **PASS** |
| NHANES J · routine blood | 5,897 / 5,897 | +0.4295 | +0.4554 | +0.3828 | **FAIL** |
| NHANES J · random 20% mask | 5,897 / 5,897 | +0.0129 | +0.0796 | +0.0499 | **FAIL** |
| iPOP baseline · full | 104 / 104 | -0.2792 | -0.1449 | -0.1983 | **FAIL** |
| iPOP baseline · random 20% mask | 104 / 104 | -0.2976 | -0.1932 | -0.2217 | **FAIL** |
| iPOP longitudinal · full | 104 / 948 | -0.1747 | -0.0172 | -0.1173 | **FAIL** |
| iPOP longitudinal · random 20% mask | 104 / 948 | -0.3231 | -0.1970 | -0.2224 | **FAIL** |

**Full panel R² +0.5225** (95% CI [+0.4972, +0.5450]). WHO Intrinsic Capacity proxy +0.2121 (ΔR² +0.3104 [+0.2851, +0.3356]) · Best Single Clock +0.4556 (ΔR² +0.0669 [+0.0568, +0.0780]) · Flat RidgeCV +0.4962 (ΔR² +0.0263 [+0.0059, +0.0557]) · No-Axes +0.4579 (ΔR² +0.0646 [+0.0499, +0.0816]) · Fold-Mean -0.1042 (ΔR² +0.6267 [+0.5742, +0.6763]).

Routine blood exceeded the WHO proxy (+0.2120) and flat ridge but fell behind the best single clock. All models had negative R² at Stanford. Fold-Mean scored -0.1374 at baseline and -0.2281 longitudinally. Four unavailable inputs and laboratory distribution shifts motivate assay-anchored controls. The first eligible row defines transfer baseline. These transfer rows lack visit dates.

### Comparator and calendar audit

The anti-self-grading protocol requires at least five baselines per case. These include one_line, fold_mean, single, RidgeCV (logistic for flare) and ExtraTrees. Temporal tasks add carry_forward when defined. Masking hides non-blood inputs at test time and adds refitted blood_ridge and blood_trees. Point estimates below pool held-out rows.

**NHANES full.** ExtraTrees MSE 0.01887, R² 0.6477 · fold_mean MSE 0.05356, R² -0.0002 · one_line MSE 0.03614, R² 0.3251 · RidgeCV MSE 0.02111, R² 0.6057 · single MSE 0.03627, R² 0.3227. The paired gate failed against ExtraTrees.

**NHANES blood only.** blood_ridge MSE 0.02558, R² 0.5223 · blood_trees MSE 0.02148, R² 0.5988 · ExtraTrees MSE 0.02428, R² 0.5466 · fold_mean MSE 0.05356, R² -0.0002 · one_line MSE 0.03614, R² 0.3251 · RidgeCV MSE 0.02801, R² 0.4769 · single MSE 0.03627, R² 0.3227. The paired gate failed against blood_trees.

**Stanford iPOP next IL-6.** carry_forward MSE 0.04862, R² 0.3825 · ExtraTrees MSE 0.05167, R² 0.3438 · fold_mean MSE 0.08053, R² -0.0227 · one_line MSE 0.03995, R² 0.4926 · personal_mean MSE 0.04106, R² 0.4786 · RidgeCV MSE 0.05516, R² 0.2995 · single MSE 0.04196, R² 0.4671. The paired gate failed against carry_forward, ExtraTrees, one_line, personal_mean, RidgeCV, single.

**HMP2 / iHMP IBD flare.** carry_forward AUROC 0.7534, AUPRC 0.3749, Brier 0.1229, ECE 0.1229 · ExtraTrees AUROC 0.8536, AUPRC 0.5351, Brier 0.0857, ECE 0.0313 · logistic AUROC 0.8315, AUPRC 0.4857, Brier 0.0932, ECE 0.0376 · fold_mean AUROC 0.4333, AUPRC 0.1191, Brier 0.1180, ECE 0.0000 · one_line AUROC 0.8497, AUPRC 0.4925, Brier 0.1201, ECE 0.1399 · personal_mean AUROC 0.8417, AUPRC 0.5663, Brier 0.1229, ECE 0.1630 · single AUROC 0.7141, AUPRC 0.3718, Brier 0.0894, ECE 0.0017. The paired gate failed against ExtraTrees, logistic, single.

**GSE130588 week 4.** carry_forward MSE 1.14184 · ExtraTrees MSE 0.74884 · fold_mean MSE 1.09151 · one_line MSE 2.42971 · RidgeCV MSE 0.71409 · single MSE 0.84578. The paired gate failed against RidgeCV.

**GEEF Olink state.** ExtraTrees MSE 0.06827, R² 0.3841 · fold_mean MSE 0.11838, R² -0.0680 · one_line MSE 0.07707, R² 0.3047 · RidgeCV MSE 0.07234, R² 0.3473 · single MSE 0.08095, R² 0.2697. The paired gate failed against ExtraTrees, fold_mean, one_line, RidgeCV, single.

**GEEF Olink shift.** carry_forward MSE 0.13481, R² -0.0970 · ExtraTrees MSE 0.10107, R² 0.1776 · fold_mean MSE 0.12531, R² -0.0196 · one_line MSE 0.08516, R² 0.3071 · RidgeCV MSE 0.09784, R² 0.2039 · single MSE 0.09951, R² 0.1903. The paired gate failed against carry_forward, ExtraTrees, fold_mean, one_line, RidgeCV, single.

**Calendar check.** Numeric visit ordering produced 60 chronological reversals among 695 dated three-panel visits. The iPOP task used actual study days across 891 dated visits, with strictly past inputs for 800 transitions (W = 154.70, D = 9.52). HMP2 contributed 529 transitions (D = 5.51).

**Endpoint checks.** NHANES predicts a log albumin, HbA1c and RDW composite. GSE130588 tests 20 paired changes against 595 withheld probe changes in dupilumab-treated atopic dermatitis. The reduction in loss relative to RidgeCV was 0.01484 with 95% CI [-0.01112, 0.03846]. GEEF estimates mean protein abundance and its shift. Simpler models winning in this small sample illustrates the risk of overfitting.

**GSE11903 · Etanercept psoriasis trajectory · FAIL.** The separate M0 gate covered 15 people and 44 rows. Week-12 MSE was 0.0469 against RidgeCV 0.0558 and carry_forward 0.1749175. Across weeks the candidate scored 0.0643 against RidgeCV 0.0497 and carry_forward 0.0903. Median person R² was negative and both paired lower bounds were nonpositive.

Precision note. Earlier summaries gave blood_trees R² 0.5989 and GEEF state R² 0.2334 after intermediate rounding, and truncated the psoriasis comparator to 0.174. Tables round directly from the receipts.

### SHA-256 provenance

anibench_v4_receipt.json<br>
`75661ab68a8f407704417731e8af2ba5abfab07fa444d385eedfb2ae786f952c`

external_replication_receipt.json<br>
`e8a5b956b752ca356a598cd7d5115c80f6bca4bd142431c174bd81341c431fec`

sanofi_3808_3809_receipt.json<br>
`2a7ff85ef5993eea9b97ae6c4cf8bf254771405604b5ee716a8cbaca7a5b8686`

Frozen parameter hash<br>
`b6b5315840a6a050c95283cc7d963dfbfe746e620787e3ae404dd4506eaeccde`

<!-- end -->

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

## Depth per person, top five

Share of effective reference capacity observed at least once, 3, 6 and 10 times. The number of people does not matter here. A wide study and a dense one are both deep, in different ways.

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

For panel eigenvalues λ, **d_eff = (Σλ)² / Σλ²**. Where spectra are unavailable, documented RMS correlations bound the reference capacity and panel coverage. Width sums the best effective coverage per system. Depth counts linked repeats in actual elapsed time. **W × D** gives effective dimension-visits per person. Fiedler connectivity λ₂ and the weakest longitudinal bridge discount the coordinated index. The planner recomputes both benches for each change and reports **1,000 ΔScore / ΔUSD** and **ΔScore / Δparticipant-hours**. Unit prices and minutes are editable assumptions.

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

## Build and audit

Use Python 3.11+, Node, Pandoc and Chrome (or WeasyPrint). Run `make setup`, `make build`, `make pdf`, then `make test`. The publication build reads the [public aggregate record](src/anibench/data/validation.json). With authorized copies of the three named receipts and matching iPOP source files, `scripts/empirical.py` checks hashes, reproduces the calendar audit and compares the aggregate projection. That optional audit uses pandas, openpyxl and pyarrow. The publication build does not train models or require participant data.

## Status

Version 4.0.0 is a research draft. The [disclosures](docs/ABOUT.md) cover ANI funding, products, patent applications and participating studies. Prospective validation of the design score against replication yield remains open.

Code is [Apache-2.0](LICENSE). Study cards and results are [CC BY 4.0](LICENSE-DATA).
