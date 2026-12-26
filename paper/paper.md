# AniBench 4.0. Measuring coverage and coordination in human studies

Bruno Balen · ANI Biome · 26 December 2026 · Research draft, version 4.0.0 · Awaiting peer review

## Abstract

A trial can sample thousands of correlated molecular features and still miss the temporal relationship between metabolism and physical function. AniBench quantifies this distinction with three complementary measurements. Effective width estimates the number of independent dimensions observed in a participant. Depth measures repeat observations linked in elapsed time. A graph measures how well the sampling design connects the systems.

Across 73 eligible catalogue studies, UK Biobank (9.5%) led the observational benchmark and DIRECT-PLUS (1.3%) led the intervention benchmark. The planner estimates marginal information per $1,000 and per participant-hour. In a separate five-cohort prediction evaluation, no primary track cleared every comparator. A frozen model transferred between NHANES cycles on the full panel but lost to a single clock under blood restriction and failed at Stanford.

## Study design and the human-body world model

Changes in energy supply, immune signalling and physical activity evolve on different time scales. To test a coupled dynamical model, an investigator needs to know whether two states were observable in the same person, which measurements preceded a perturbation, and what was available at prediction time. Two panels acquired in different participants supply marginal distributions. They cannot identify within-person co-movement.

AniBench provides an evaluation framework for a human-body world model. An investigator can first audit a design, then freeze a forecast and test it against simpler models in held-out people. ANIPedia serves as an external evidence node for interpreting hypotheses. It contributes no observations, training labels or credit to the scores presented here.

### Effective dimensionality and the per-person index

For nonnegative eigenvalues of a standardized assay correlation matrix, let pᵢ = λᵢ / Σλ. The participation ratio **d_eff = 1 / Σpᵢ²** is bounded by spectral effective rank **exp(−Σpᵢ ln pᵢ)**. A rank-one assay has one effective dimension regardless of probe count. Our reference ceiling for a system with F variables and root-mean-square off-diagonal correlation ρ is **C = F / [1 + (F − 1)ρ²]**, from the trace and squared trace norm of the correlation matrix. We use six layer-specific correlation estimates and a pooled estimate elsewhere.

The catalogue contains study descriptions. Where no spectrum is available we bound the dimension by both the panel participation ratio under the reference correlation and the reference capacity multiplied by estimated coverage. The method specifies the coverage curves. We count a questionnaire composite once. Expanding the VITAL frailty index to 36 items leaves its Intervene score at 0.99%, equal to the original 0.99%.

For each system take the maximum effective dimension across its assays after weighting by participant coverage. Their sum gives **W**. For a positive elapsed gap g in days use min(1, g, 365/g) transition equivalents. Multiply the sum by 1/(1 + reversals) for an ordered input schedule and zero it for unlinked visits. Let R sum the best coverage-weighted dimension times those transitions in each changing system. Then **D = 1 + R/W** and the **Width × Depth Per-Person Index = W × D**. An empty design scores zero. This dimension-weighted depth prevents a daily sensor from turning a one-time molecular panel into daily molecular observations.

### Coordination geometry

An edge requires shared participants. We match visits one to one within half a day for longitudinal bridges. Let o denote the overlapping fraction, K the synchrony weight and T the matched transition equivalents after calendar discounts. Across eligible assay pairs we take the strongest edge **Aᵢⱼ = max oK(1 + T)/(2 + T)**. The second-smallest eigenvalue **λ₂** of the normalized Laplacian **I − Dg⁻¹ᐟ² A Dg⁻¹ᐟ²** measures connectivity, where Dg is the degree matrix. Disconnected graphs and singleton designs have zero connectivity.

Normalized connectivity alone is insensitive to uniform thinning. We therefore compute a second graph with edge strength **max oT/(1 + T)**. Its maximum spanning tree over changing systems has weakest link B. B is zero without a spanning tree or two changing systems. For m observed systems we report **coherence = B × λ₂ × (m − 1)/m** and **coordinated W × D = coherence × W × D**. A broad snapshot retains width and receives zero coordinated longitudinal credit. Sampling connectivity describes the ability to observe coordination. Evidence of physiological coupling still requires measured joint dynamics.

### Information and interventions

For a normal prior of scale τ and inverse sampling variance m, expected fractional variance reduction is **mτ²/(1 + mτ²)**. Observe covers 241 questions about within-system organization, between-system associations and changes on six time scales. Intervene covers 119 questions about average response, joint response and individual response. Each system carries its reference capacity and each pair carries the product. Observed shares scale the credit. Families enter in proportion to their question counts.

The intervention model distinguishes estimable treatment contrasts from shared background drift. It evaluates responses at 1, 28, 180 and 365 days. The typical within-system correlation is 0.354, the between-system correlation 0.076 and the correlation of changes 0.029. We average four effect scales from the empirical scale through one eighth of it. Whole Human averages Observe and Intervene, using zero intervention contribution for observational designs. These quantities describe design potential. Treatment outcome never enters the calculation.

### Resource allocation

For each proposed change we rescore the entire design. Let ΔS be the change in Whole Human. **VOI per $1,000 = 1,000 ΔS / ΔUSD** and **VOI per participant-hour = ΔS / Δhours**. We rank positive priced gains by the geometric mean of these rates. Unit prices and active minutes are editable planning assumptions. Treatment changes without an assay increment have no efficiency estimate. The ranking is a local design comparison and excludes fixed costs, travel, intervention costs and shared collection savings.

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

## Catalogue results

The catalogue includes 73 ranked studies, 47 of them trials. Eligibility requires an independent ethics review, a paper or preprint and at least ten people. The same scoring functions apply to self-experiments, pilots and plans, which appear outside the standard ranking. The examples form a convenience sample. The empirical evaluation above uses task-specific subsets and endpoints.

### Observe

| | Study | People | Score | 90% range | Place |
|---|---|---:|---:|---:|---:|
| 1 | UK Biobank | 502,655 | **9.5** | 9.1 to 10.7 | 1 |
| 2 | HPP | 13,000 | **6.6** | 5.9 to 7.2 | 2 |
| 3 | Rotterdam Study | 17,931 | **4.7** | 3.9 to 5.5 | 3 to 7 |
| 4 | MESA | 6,814 | **4.6** | 4.2 to 5.0 | 3 to 5 |
| 5 | Arivale | 6,223 | **4.5** | 3.8 to 4.7 | 4 to 8 |

### Intervene

| | Study | People | Score | 90% range | Place |
|---|---|---:|---:|---:|---:|
| 1 | DIRECT-PLUS | 294 | **1.29** | 0.88 to 1.51 | 1 |
| 2 | VITAL | 25,871 | **0.99** | 0.69 to 1.24 | 2 to 3 |
| 3 | COSMOS | 21,442 | **0.89** | 0.65 to 1.06 | 2 to 3 |
| 4 | DPP / DPPOS | 3,234 | **0.75** | 0.62 to 0.88 | 4 |
| 5 | PREDIMED | 7,447 | **0.69** | 0.55 to 0.79 | 5 to 6 |

Scores are percentage points. Ranges span the 5th to 95th percentiles of 400 sensitivity runs varying calibration, estimated inputs and overlap. Place refers to rank under those draws.

![Observe and Intervene across eligible study cards. Open circles indicate observational cohorts.](figures/benches.svg)

### Coverage and repeated sampling

| | Study | People | Once | 3 times | 6 times | 10 times |
|---|---|---:|---:|---:|---:|---:|
| 1 | ELITE | 31 | **50.5** | 27 | 5 | 5 |
| 2 | hPOP | 322 | **45.2** | 0 | 0 | 0 |
| 3 | Pioneer 100 | 108 | **41.1** | 36 | 0 | 0 |
| 4 | S3WP | 101 | **39.6** | 35 | 20 | 0 |
| 5 | iPOP | 112 | **37.2** | 37 | 37 | 28 |

The columns report the percentage of reference capacity available on at least the stated number of days per participant. ELITE (50.5%) leads one-day coverage. iPOP (36.7%) leads at three days and iPOP (27.8%) at ten. More participants can improve population precision while leaving individual width unchanged.

### Sampling geometry

These study cards lead on Observe, Intervene, one-day coverage or design W × D. A zero bridge means that paired repeat visits cannot connect all changing systems. Individual pairs may still support forecasting.

| Study | W | D | W × D | λ₂ | Bridge | Coordinated W × D |
|---|---:|---:|---:|---:|---:|---:|
| UK Biobank | 52.41 | 1.08 | 56.44 | 0.861 | 0.000 | 0.00 |
| DIRECT-PLUS | 44.15 | 2.75 | 121.31 | 1.033 | 0.163 | 18.74 |
| ELITE | 89.01 | 7.78 | 692.11 | 1.040 | 0.484 | 323.46 |
| iPOP | 65.46 | 27.49 | 1799.55 | 0.959 | 0.000 | 0.00 |

![Question coverage in the two leading studies. The diagonal shows individual systems. Lower and upper triangles show between-person links and within-person changes on separate scales.](figures/map.svg)

### A trial-design comparison

For each ranked trial we evaluated candidate changes under the stated cost and time assumptions. Adding a system ranked first in 47 of 47 designs. These rankings will change when local prices or collection times change. For the leading trial the five sequential changes together added 1.6 percentage points, compared with 1.2 points summed in isolation.

Leading intervention study · DIRECT-PLUS · marginal costs and gains in percentage points

| Change | USD | Hours | Δ points | Δ / $1k | Δ / hr |
|---|---:|---:|---:|---:|---:|
| Add validated mood scales | 3,528 | 88.2 | 0.0474 | 0.0134 | 0.000538 |
| Add glycan panel | 92,610 | 147.0 | 0.1222 | 0.00132 | 0.000831 |
| Double the number of people | 1,662,679 | 2860.5 | 0.5405 | 0.000325 | 0.000189 |
| Add phone scan of face, eye, tongue and voice | 484,218 | 10760.4 | 0.3715 | 0.000767 | 0.0000345 |

## Interpretation and limitations

The external transfer experiment evaluates a fixed predictor on a common endpoint. The independent-cycle result and the cross-institution failure bound the generalization claim. The WHO comparator uses available proxy variables. The transfer endpoint is a laboratory composite. Prospective prediction of clinical outcomes remains an open question.

Each bootstrap treats the person as the resampling unit. Multiple rows from one person do not create additional independent subjects. A smaller pooled MSE or a larger AUROC can coexist with failure under paired, equal-person loss. The trials, reconstruction tasks and forecasts have different outcomes, so we do not average model errors across tasks. The arithmetic mean of the five indices is sensitive to the large Stanford index.

The reference correlations are borrowed where spectra are absent. Panels from different tissues may have different redundancy. Assumed nested overlap is optimistic. Neither co-sampling nor a favorable design score establishes a causal interaction. Attrition, cluster allocation, carry-over and selective reporting can reduce actual information. Calibration includes iPOP and a plasma-exchange trial. The existing split-half analysis predates this scoring revision. A prospective comparison of design scores with independent replication yield remains outstanding.

## Interests and governance

ANI BIOME PBC funds this work, runs ELITE and GEEF, produces AgeBiotics and a phone scan, and is an XPRIZE Healthspan finalist. Bruno Balen and Nika Pintar are named inventors on patent applications for multispectral measurement, the trial platform and AgeBiotics. Some ELITE coauthors and scientific advisers to ANI lead cohorts in the catalogue. No external endorsement is implied.

Removing the phone scan changes ELITE one-day coverage from 51% to 46%. Capping each layer at 20 participants gives 34%. Study identity and sponsorship carry no score weight.

## Reproducibility

The [method](../docs/METHOD.md), [source](https://github.com/anibiome/anibench-open), [public validation record](../src/anibench/data/validation.json) and [study cards](../docs/STUDY_CARDS.md) specify the calculations. The public record contains aggregate metrics, per-comparator intervals and forecast digests. Participant data and source receipts remain separate. Rebuilding the publication renders recorded model results and recomputes design scores. It does not refit the prediction models.

## References

1. Zhou W. and others. Longitudinal multi-omics of host–microbe dynamics in prediabetes. *Nature*, 2019. [doi:10.1038/s41586-019-1236-x](https://doi.org/10.1038/s41586-019-1236-x)
2. GEEF protocol paper. *Nutrition Research* 131, 96–110, 2024. [edepot.wur.nl/676007](https://edepot.wur.nl/676007). Registered as [NCT05900609](https://clinicaltrials.gov/study/NCT05900609).
3. Lindley D. V. On a measure of the information provided by an experiment. *Annals of Mathematical Statistics*, 1956. [doi:10.1214/aoms/1177728069](https://doi.org/10.1214/aoms/1177728069)
4. Chaloner K., Verdinelli I. Bayesian experimental design: a review. *Statistical Science*, 1995. [doi:10.1214/ss/1177009939](https://doi.org/10.1214/ss/1177009939)
5. Sailani M. R. and others. Deep longitudinal multiomics profiling reveals two biological seasonal patterns in California. *Nature Communications*, 2020. [doi:10.1038/s41467-020-18758-1](https://doi.org/10.1038/s41467-020-18758-1)
6. Fuentealba M. and others. Multi-omics analysis reveals biomarkers that contribute to biological age rejuvenation in response to single-blinded randomized placebo-controlled therapeutic plasma exchange. *Aging Cell*, 2025. [doi:10.1111/acel.70103](https://doi.org/10.1111/acel.70103)
8. Rainforth T., Foster A., Ivanova D. R., Bickford Smith F. Modern Bayesian experimental design. *Statistical Science*, 2024. [doi:10.1214/23-STS915](https://doi.org/10.1214/23-STS915)
10. Kitano H. Systems biology: a brief overview. *Science*, 2002. [doi:10.1126/science.1069492](https://doi.org/10.1126/science.1069492)
