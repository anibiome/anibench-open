# AniBench 4.1.0 scoring method

How much of a human being can a study observe as a coupled, changing system? The calculation separates breadth, repeated measurement and opportunities to study coordination. Observe and Intervene estimate how well a design can answer specified questions. The planner compares changes to that design. All scores use study descriptions. Testing biological interactions and predicting outcomes require participant data.

## Width × Depth per person

For a standardized panel with technical replicates consolidated, let λᵢ be its nonnegative correlation eigenvalues and pᵢ = λᵢ / Σλ. Use 0 ln 0 = 0. An all-zero spectrum contributes zero.

**d<sub>eff</sub> = (Σλ)² / Σλ² = 1 / Σpᵢ² ≤ exp(−Σpᵢ ln pᵢ)**

This participation ratio is bounded by spectral entropy rank. One nonzero mode gives one effective dimension. Equal nonzero modes contribute one each. For a correlation matrix of size F, the trace is F and the squared Frobenius norm is F + F(F − 1)ρ², where ρ is the root mean square (RMS) of its off-diagonal correlations. Thus the reference capacity is

**C(F, ρ) = F / [1 + (F − 1)ρ²].**

The identity is exact for the matrix’s own ρ. Catalogue values are assumptions. Six systems use the corresponding within-system estimates in [constants.json](../src/anibench/data/constants.json). The others use the pooled 0.3801. [reference.json](../src/anibench/data/reference.json) gives the 16 reference sizes and correlations. Write Cᵢ for system i’s capacity.

### Counting an assay

1. Count distinct analytes after quality control. If supplied, trimmed, lowercased `analytes` identifiers replace the reported `features` count f. Merge aliases and technical replicates before submission.
2. A questionnaire composite counts once. Use `kind: questionnaire`. The engine also treats mood as one construct and recognizes legacy names containing questionnaire(s), survey, frailty index, composite score, numbered PHQ or a word followed by “scale”. A nonzero instrument counts once even when its items or spectrum are supplied.
3. For other measured spectra the credited dimension is min(Cᵢ, f, d<sub>eff</sub>). Without a spectrum, use min(C(f, ρᵢ), Cᵢ × known), with the following coverage estimate.

```
seen  = min(1, f / F)
known = seen + (1 − seen) × ceiling × f / (f + max(half, 0.25 × √F))
```

The six [recorded panel curves](#prediction-and-calibration) estimate recovery of hidden features from random panels. Other systems use default ceiling 0.496 and half 26, except the genome (direct coverage only) and epigenome (RNA curve). The square-root floor limits extrapolation to large reference panels.

Use the best assay per question. Copying a row or splitting one instrument across equivalent rows in the same system cannot increase its dimension. This rule cannot detect fabricated analytes, wrongly assigned systems or an invalid spectrum. The reference assumptions limit redundancy within each system. Width can still include correlated signals across systems.

### Calendar and depth

For each assay let u be credited dimension times the measured fraction n/N. **W** sums the largest u in each system. Count adjacent decreases r in each submitted day sequence before sorting. Its calendar factor q is 1/(1 + r), or zero for `linked: false`. The warning sums r once per system, distinct sorted schedule and reversal count. Repeating grids start at `from` (default 0) and include all steps through the stated duration.

Sort and deduplicate timestamps. Each consecutive positive gap g in days contributes min(1, g, 365/g) transition equivalents. Let E be their sum. The assumed discount is linear below a day and reciprocal beyond 365 days. **R** sums the largest u × q × E in each changing system. The assays maximizing width and repeats can differ. The fixed genome contributes only to W.

**D = 1 + R/W** and **W × D = W + R** in effective dimension-visits per person. If W = 0, both are zero. A daily sensor contributes repeats only for its own dimensions. Increasing N with all fractions fixed leaves this geometry unchanged.

The separate **repeat coverage** table reports k = 1, 3, 6 and 10. Within each system take the best u per study day, then the kth largest daily value, zero if absent. Sum and divide by total reference capacity. Exclude fixed and unlinked assays for k > 1. At k = 1 this equals W / ΣCᵢ. This is a coverage estimate across days. Without participant identifiers it cannot establish that the same people returned.

## Cross-system coordination

Each measured human system is a vertex. A pair requires linked assays with matching cohort labels. Let a and b be their sample sizes. The estimated joint count is ab/N + z[min(a,b) − ab/N], with z = 1 by default (nested samples). When either assay specifies eligible arms, cap this count by the sum of corresponding within-arm estimates. Allocate assay counts proportionally to eligible arm sizes. Disjoint arms give zero. Let o be the resulting count divided by N.

The minimum separation δ between visits gives **K = exp(−δ/90)** through day 365 inclusive and zero beyond. A fixed trait gives K = 1. The 90-day scale and cutoff are conventions. For an eligible edge, pair the earliest available visits within half a day and advance both, otherwise discard the earlier visit. Compute E on the resulting midpoints and multiply by the smaller q to obtain T. Set T = 0 for a fixed trait.

1. Set **Aᵢⱼ = max[oK(1 + T)/(2 + T)]** across eligible assay pairs. Missing edges and the diagonal are zero.
2. Let G be the diagonal matrix of weighted degrees. **λ₂** is the second-smallest eigenvalue of **I − G⁻¹ᐟ² A G⁻¹ᐟ²**. Disconnected graphs, isolates and fewer than two vertices give zero. Both engines use up to 64 symmetric Jacobi sweeps, skipping rotations at absolute off-diagonal values ≤ 10⁻¹⁴ and reporting eigenvalues below 10⁻¹² as zero.
3. On changing systems alone, use edge strengths **max[oT/(1 + T)]**. The bridge B is the smallest edge of a maximum spanning tree. Equivalently, it is the largest threshold at which the entire changing graph stays connected. Set B = 0 for fewer than two changing systems or no spanning tree.
4. For m measured systems, **coherence = B × min(1, λ₂(m − 1)/m)**, zero for m = 0. A complete uniform graph gives normalized connectivity one. **Coordinated W × D = coherence × W × D**.

A snapshot has width and zero bridge. A fixed trait can connect the first graph but cannot repair an absent longitudinal bridge. Different edges can come from different groups of people. This graph summarizes opportunities for pairwise co-sampling. It cannot show physiological coupling or guarantee a fully observed trajectory in any one person.

## Expected information

For a scalar normal prior with standard deviation τ and normal sampling noise of precision M, expected fractional prior variance reduction is

**credit(M, τ) = Mτ² / (1 + Mτ²).**

The assumed precisions for real designs are approximations. Define spare(n) = max(0, n − 2), a finite-sample convention for correlations. Write h for an assay’s dimension divided by Cᵢ. Multiply each credit by h, or the product of both shares for a pair, then take the maximum over eligible assays for that question, time and contrast. Missing questions contribute zero.

### Observe

For reliability and pricing, convert positive days by rounding up and negative days by rounding down. Day zero remains separate. Let v = 1 + q × (distinct study days − 1). For intraclass correlation c, reliability is L = vc / [1 + (v − 1)c]. Use c = 1 for the genome. The six measured stabilities span 0.064 to 0.682 and the default is 0.420.

| Family | Questions | Precision M |
|---|---:|---|
| Within systems | 16 | spare(n) × L |
| Between systems | 120 | spare(oN) × Lᵢ × Lⱼ × K² |
| Change | 105 | spare(H / [1 + τ²<sub>between,1</sub> H / (oN)]) |

Change uses pairs of changing systems. The six lag bins in days are [0.5, 2), [2, 14), [14, 60), [60, 200), [200, 730) and [730, 100000). For each lower bound l, match visits as above with tolerance min(30, max(0.5, l/4)) days. Greedily take the earliest finishing non-overlapping change in the bin, allowing consecutive changes to share an endpoint. H is oN times the number of changes between matched midpoints, plus extra changes reported for both systems in `episodes` (episode count times steps times its calendar factor), all multiplied by the smaller assay q. Episode summaries supplement Change only. They do not supply assay-level schedules or prices.

### Intervene

The genome and exposures are excluded. Each of 14 average responses, 91 joint responses and 14 baseline predictors of response is evaluated for four contrasts at horizons of 1, 28, 180 and 365 elapsed days. For each horizon, count distinct study days b at or before zero and a at or after the horizon. Test elapsed time before rounding. For a crossover divide a by the number of periods and round down. This assumes balanced follow-up across periods. Skip assays with a = 0 or q = 0.

For a parallel trial the baseline-adjusted variance is

**V = [(1 + (a − 1)c)/a − bc²/(1 + (b − 1)c)] / q**, omitting the second term for b = 0.

For a crossover use **V = (1 − c)/(aq)**. Let σ = 0.4627 be the Level 1 response spread, P = σ²/(σ² + V), and P₀ the same reliability for one baseline and one follow-up in a parallel design with q = 1.

| Family | Prior | Noise per person | Count per group |
|---|---|---|---|
| Average response | τ effect | V + σ² | n |
| Response together | τ together | 1 / [(Pᵢ/P₀ᵢ)(Pⱼ/P₀ⱼ)K²] | spare(joint n) |
| Who responds | τ between | 1/P, requires b > 0 | spare(n) |

For joint response, use within-arm overlap, matching cohorts and K from eligible post-horizon visits alone. Skip zero K. Only arms with measurements enter the treatment model.

### Reading a trial

Collapse equivalent arms and treatments always given together. Ignore dose suffixes after @ or recognized units unless dose is the only difference. Leave `gives` empty for inactive care. Randomised groups share background drift. Other groups have separate drift terms.

The design matrix X contains estimable treatment columns and products up to order three. Start with an intercept for the rank check. Take a personal-care policy first unless universal across multiple arms. Prefer columns absent from the reference group, then consider the full set. Within each pass try main, pair and triple terms in order. Keep a column if its residual norm after projection exceeds 10⁻⁹. Prefer an untreated reference after removing shared treatments, then nonadaptive care, least overlap with others, larger size and finally sorted group order. With K distinct groups there are at most K − 1 independent comparisons. A single treated group receives limited prior-dependent before/after credit.

At level j multiply drift columns by 2.5 × 2⁽ʲ⁻¹⁾. The factor 2.5 is a modelling choice. With diagonal noise matrix U containing noise per person divided by group count and τ², the variance reduction for a treatment column x is **xᵀ(XXᵀ + U)⁻¹x**. Use a Cholesky solve. One uncontrolled treatment in one group is bounded by 1/(1 + 2.5²) at Level 1 even with unlimited samples. The four reported contrasts are the best and second-best main effects, the best pair interaction and the policy. Triple terms are nuisance terms.

### Weights and levels

Within each family weight each system by Cᵢ and each pair by CᵢCⱼ. Average equally over lags or over the four contrasts and four horizons as applicable. Then weight families by question count.

- **Observe** = (16 Within + 120 Between + 105 Change) / 241.
- **Intervene** = (14 Average response + 91 Response together + 14 Who responds) / 119.
- **Whole Human** = (Observe + Intervene) / 2. With no assigned intervention, Intervene is inapplicable and contributes zero to Whole Human. Observe remains unchanged. Nonhuman designs score zero.

Average scores over four levels. Level j divides the question prior by 2⁽ʲ⁻¹⁾. Heterogeneity and the absolute drift scale stay at Level 1. The Level 1 constants from [calibration](../calibration/calibrate.py) are RMS estimates across measured layers or layer pairs from iPOP and a plasma-exchange trial, adjusted for sampling variation.

| Parameter | Value | Role |
|---|---:|---|
| `tau_within` | 0.3801 | Within-system correlation |
| `tau_between` | 0.0827 | Between-system correlation and baseline prediction prior |
| `tau_change` | 0.0296 | Correlation of changes |
| `tau_effect` | 0.284 | Treatment effect in baseline standard deviations |
| `tau_together` | 0.0767 | Correlation of responses |
| `tau_personal` | 0.4627 | Person-to-person response spread in baseline standard deviations |

## Value of information

Rescore each proposed change. ΔS is the change in Whole Human on a 0–1 scale. For each system, assay name, cohort, arm set and participant count, charge each distinct study day once. Subtract baseline totals to get ΔUSD and aggregate Δhours. [Editable units](../src/anibench/data/reference.json) cover assay costs and active minutes per participant-day. They exclude treatment, setup, recruitment, travel and possible shared-draw savings.

**VOI per $1,000 = 1,000 ΔS / ΔUSD** and **VOI per participant-hour = ΔS / Δhours**.

The website and CLI text multiply by 100 for percentage points. A nonpositive denominator gives an undefined rate. Positive gains with two positive denominators come first, ordered by the geometric mean of the rates. Other changes have zero ranking efficiency. Break ties by gain then name. The sequential planner selects up to five distinct changes with gain above 0.00005, rescoring at each step. This greedy search can miss better combinations.

The main schedule is the longest with at most 24 visits, defaulting to day zero. Standard additions use this schedule, except genome at baseline and daily signals and appearance daily through at least day seven. Other options include doubling enrollment, a day-28 repeat for snapshots, 13 visits 30 days apart and balanced parallel comparisons. Resizing uses whole participants with proportional allocation. The control scenario splits enrollment between active care and controls. The crossover scenario repeats positive visits for each treatment and control period.

## Catalogue and uncertainty

The standard ranking requires a completed or ongoing study, independent ethics approval, a paper or preprint and at least ten participants. Other cards remain available separately. Every reported assay enters the card. Evidence grades and count estimates accompany [study cards](STUDY_CARDS.md).

The [build](../scripts/build.py) uses seed 20261221. In 400 draws it resamples measured values within each prior, the default stability (upper middle of six resampled values) and a measured panel curve for the default. A zero resampled prior falls back to one quarter of its original scale. It multiplies estimated feature counts and estimated participant counts by independent log-uniform factors from 0.5 to 2, capping participants at eligible enrollment. Each study draws one uniform z for overlap. Report the sorted values at zero-based positions 20 and 380 for scores and places. These are sensitivity ranges. Overlap does not imply a statistical tie. Separately, 4,000 draws of independent exponential family weights test which study leads.

## Limits and provenance

The [Python](../src/anibench/engine.py) and [browser](../site/engine.mjs) engines implement the same assumptions. Earlier split-half checks used the calibration datasets and predate the current geometry. They cannot validate discovery yield across independent cohorts. Attrition, specimen handling, cluster allocation, carry-over and data access are outside the model. The sensitivity ranges exclude uncertainty in system definitions, reference correlations and unit costs.

## Prediction and calibration

Version 4.1.0 publishes the [rerun constants](../src/anibench/data/constants.json) from the pinned iPOP (Sailani 2020) and plasma-exchange (Fuentealba 2025) archives and [all 12 iPOP model results](../src/anibench/data/models.json). The population estimates describe the measured layers. The prediction experiments hold out entire people.

Gain is the percentage reduction in summed squared error against the stated baseline on the same observed targets. Negative gain means higher error. The 90% intervals span the 5th and 95th percentiles of 1,000 bootstrap samples of people. Each sampled person contributes all their scored visits.

### Hidden layer at the same visit

Ridge used the other five layers to predict each hidden layer against its training mean. **Clinical gain was +19.7% [+16.9, +22.0]** across 86 people. Substituting another person’s predictions gave −16.5%, and permuting targets gave −0.2%.

| Layer | People | Visits | Observed targets | Gain | 90% interval |
|---|---:|---:|---:|---:|---:|
| Clinical | 86 | 569 | 18,018 | +19.7% | [+16.9, +22.0] |
| Immune | 86 | 569 | 37,554 | +4.6% | [+2.1, +6.9] |
| Microbiome | 86 | 569 | 25,605 | +0.2% | [−0.4, +0.9] |
| Metabolome | 86 | 569 | 411,956 | +4.2% | [+2.6, +5.7] |
| Proteome | 86 | 569 | 171,838 | +2.2% | [+1.6, +2.8] |
| Transcriptome | 86 | 569 | 1,138,000 | −0.4% | [−0.6, −0.2] |

### Next visit

**Personal history beat whole-layer ridge on all six next-visit tasks.** Ridge used the latest values and running means of every marker in the layer. Its comparator used just the target marker’s latest value and running mean.

| Layer | People | Transitions | Observed targets | Gain | 90% interval |
|---|---:|---:|---:|---:|---:|
| Clinical | 94 | 865 | 27,446 | −11.0% | [−13.8, −8.2] |
| Immune | 90 | 860 | 56,760 | −26.4% | [−33.2, −19.6] |
| Microbiome | 84 | 742 | 33,390 | −16.3% | [−19.4, −13.5] |
| Metabolome | 92 | 879 | 636,396 | −22.4% | [−25.5, −18.3] |
| Proteome | 91 | 843 | 254,586 | −8.5% | [−9.7, −7.3] |
| Transcriptome | 91 | 771 | 1,542,000 | −1.0% | [−1.5, −0.6] |

The running mean estimates a personal level. The latest value carries information about a recent departure. Whole-layer ridge fits many correlated coefficients to relatively few independent trajectories. A common penalty can shrink the strong personal signal while retaining noise from other markers. These features explain how adding measurements can raise error. The comparison alone cannot isolate the cause.

A fixed linear slope cannot change sign with the state of another system. To test nonlinear cross-system coupling, fit lagged interactions and compare them with personal history, additive models, shuffled person links and disrupted timing. Independent blind entrants must use the same cutoff, people, evidence and cost. Seal predictions before revealing outcomes to measure any extra predictive value.

### How the 4.1.0 rerun prevents leakage

The [calibration code](../calibration/calibrate.py) uses five outer and three inner person-disjoint folds for iPOP prediction and panel recovery. Feature filtering, rank transforms and penalty selection use training people only.

1. Split by person into five outer folds. Keep every visit for a person on the same side. The loader applies schema, date and identity rules only. Fit each layer’s filters on training rows, retaining columns with more than 70% observed and positive variance. Sample up to 2,000 eligible columns with a fixed seed.
2. For training and test values use the same training distribution. For value x and n observed training values, compute (count below x + half the ties) / n. Clip to [0.5/n, 1 − 0.5/n] and apply the inverse standard normal CDF. A missing predictor receives the central score of zero. Missing targets stay missing.
3. Within each outer training set, repeat filtering, panel selection and scaling in three inner person folds. Choose the penalty minimizing pooled observed-cell squared error from 0.1, 0.3, 1, 3, 10 and 30, separately for each task and panel draw. Refit on the outer training people and predict the held fold. Descriptive population correlations and stability estimates never enter these fits.
4. For each target fit ridge, the training mean and the personal-history comparator on rows with a measured label. Use only the history available before the visit being predicted. Retain each cell’s observation mask for tuning, held error, baseline error and person resampling. Comparisons with the last value also require that value to be observed. Exclude rows with no scored targets from sample and person counts.
5. Compute gain as 100 × (1 − summed model error / summed baseline error) on the same cells. For panel recovery, average observed per-feature error reductions against training means across folds and draws, excluding zero denominators. Keep signed estimates and constrain the fitted coverage ceiling to [0, 1].

### Panel recovery

For each panel size the rerun used five random draws per outer fold. The curve fits the recovered share as ceiling × f / (f + half). The table gives the fitted ceiling, the feature count at half the ceiling and the root mean square error of the fit.

| Layer | Ceiling | Half | Fit RMSE |
|---|---:|---:|---:|
| Clinical | 1.000 | 55 | 0.015 |
| Immune | 0.554 | 3 | 0.024 |
| Microbiome | 0.303 | 15 | 0.006 |
| Metabolome | 0.687 | 44 | 0.011 |
| Proteome | 0.438 | 37 | 0.003 |
| Transcriptome | 0.433 | 6 | 0.012 |

## Intelligence Bench

The study score measures opportunities to learn. Intelligence Bench grades forecasts committed before reveal. Tests verify the protocol contracts, task and answer schemas, pre-commitment freeze and grading arithmetic across all five challenges.

**Independent blind entry is open.** No external entrant has submitted a pre-committed forecast against a sealed key of unseen longitudinal human outcomes. The iPOP tables above measure cross-validated performance on a public dataset.

### How to run a challenge

An independent custodian splits people before fitting, groups repeated identities, removes identifying labels and records a cutoff for each case. Only results available by that cutoff are visible. Use training data alone for bands, thresholds, transforms and comparator fits. Keep outcomes and comparator forecasts outside the entrant workspace. Record the printed commitment independently before revealing outcomes. A local hash checks consistency but cannot establish when a forecast was made.

```sh
anibench bench-protocol --json
anibench freeze --tasks blind.json --answers predictions.jsonl --out lock.json
anibench grade --lock lock.json --key held.json --json
```

Use the [task schema](../src/anibench/data/task.schema.json) and [answer schema](../src/anibench/data/answer.schema.json). A manifest has version `anibench.blind.v1` and a list of cases. Each case supplies an opaque id, person, family, target, unit, cutoff, positive horizon and evidence. Each evidence record has an id, feature, unit, measurement time, availability time and observed flag. Omit the value for a hidden record. Use one relative clock throughout. Keep case IDs unique across views.

Submit one JSON object per line with id, time, visible citations, prediction, confidence in [0,1], an abstain flag, an alternative explanation and a falsifier. For every visible record, including uncited evidence, measurement time ≤ availability time ≤ answer time ≤ cutoff. A continuous prediction is an array of lower 5th percentile, point estimate and upper 95th percentile. A binary prediction is a probability. The protocol command lists the required prediction fields and comparators. An abstention still needs every forecast. Prose earns no outcome credit.

The custodian supplies a separate object with `commitment` equal to the recorded lock digest and `rows` containing id, outcome and baselines. The latter maps each required comparator to the same prediction format in base units. Use exactly the same people, available information and prices. Include one outcome per original or subset view. Missing cases or controls leave the family unsupported. Grading rejects a changed lock, unknown IDs, impossible probabilities, constant policies, wholly abstaining policies, unavailable evidence and inconsistent equivalent answers.

### Five challenges

1. **Dynamic equilibrium and allostasis.** Provide a pre-event personal band, the time of a documented perturbation and an observed history. In the outcome provide dated visits with time and value, plus measured function and resource cost at the last visit. Predict below-band and above-band excursions, maximum distance outside the band, overshoot across it and sustained return by the horizon. Return needs two successive observed visits inside after departure. Higher values carry no automatic advantage. Function and cost are separate endpoints.
2. **Coupled changes.** Specify a positive lag and a system field on each observed input from at least two systems. Supply source_time, receiver_time, source_change and receiver_change. For positive movement probabilities a and b, the joint probability j lies between max(0, a + b − 1) and min(a, b). Reversal requires opposite nonzero signs, so its probability cannot exceed a + b − 2j. A zero change permits a smaller value. Compare against independent predictions, learned interactions and refits after shuffling person links or disrupting temporal order.
3. **Sparse measurements.** Keep person, cutoff, horizon, target, unit, group and price fixed. Preserve observation IDs and every shared feature’s value, system, time, unit and availability. Reordering, copying a column and hiding unavailable inputs must preserve the exact forecast. The equal-price subset must change the set of visible canonical feature-time pairs. Score it separately against the same outcome. Missingness alone and matched refits are required controls.
4. **Intervention arms.** Specify randomized allocation and assignment time. Freeze control and active forecasts before assignment. Reveal only arm, time and factual value. Compare mean forecast differences across all people with the difference of observed arm means. Resample within arms to quantify uncertainty. Never substitute an individual alternate outcome for a measurement.
5. **Integrity.** Use original, unit and paraphrase views in each group. Keep `target` fixed and put the reworded question in `prompt`. The custodian checks semantic equivalence. Evidence stays in canonical units. Only the unit view changes the output unit. Set scale to the number of displayed units per base unit. The normalized point, interval, confidence and abstention must agree exactly.

### Reading the result

Average squared error or binary Brier loss within each person first. Then weight people equally. Report bias, interval coverage and the central 90% Winkler score, equal to width plus 20 times the distance outside the interval. Selective risk uses the top 80% of people by mean confidence, rounding up and breaking ties by person ID. Primary risk retains every row.

For each endpoint draw 2,000 paired samples of people with replacement and take the 2.5th and 97.5th percentiles of baseline loss minus entrant loss. Each lower bound must exceed zero. For the arm contrast compare squared errors of the group differences within stratified draws. A tie fails. A missing family is UNSUPPORTED. A failure remains visible even when another family has no support. These intervals condition on fixed predictions and do not include refitting variability.

## Equivalent measurements and constrained plans

Normalize Unicode, spacing, case and documented aliases before scoring and billing. Preserve the original calendar order for reversal checks. The assay identifier takes precedence over display wording. A questionnaire contributes one construct. Combine only demonstrably disjoint complete arms. Repeated reports of the same event cannot add follow-up. The bridge remains zero for disconnected repeat sampling. Inspect the components and every pair's support to locate the gap.

Use `anibench improve vital --budget-usd 10000 --max-hours 200 --steps 2 --json` to compare up to two changes. Costs and active hours are increments over the starting design. The frontier retains improvements for which no other plan gains as much at equal or lower spend and burden with at least one strict improvement. Synchronizing equal-size schedules can add information without adding assay days. Existing allocations stay locked. Unpriced new arms are listed separately. The Python and browser planning APIs accept arm-specific total USD and minutes. Rates describe design gain under assumed costs. They do not measure predictive bits.
