# AniBench 4.0 scoring method

How much of a human being can a study observe as a coupled, changing system? The calculation separates breadth, repeated measurement and opportunities to study coordination. Observe and Intervene estimate how well a design can answer specified questions. The planner compares changes to that design. All scores use study descriptions. Testing biological interactions and predicting outcomes require participant data.

## Width × Depth per person

For a standardized panel with technical replicates consolidated, let λᵢ be its nonnegative correlation eigenvalues and pᵢ = λᵢ / Σλ. Use 0 ln 0 = 0. An all-zero spectrum contributes zero.

**d<sub>eff</sub> = (Σλ)² / Σλ² = 1 / Σpᵢ² ≤ exp(−Σpᵢ ln pᵢ)**

This participation ratio is bounded by spectral entropy rank. One nonzero mode gives one effective dimension. Equal nonzero modes contribute one each. For a correlation matrix of size F, the trace is F and the squared Frobenius norm is F + F(F − 1)ρ², where ρ is the root mean square (RMS) of its off-diagonal correlations. Thus the reference capacity is

**C(F, ρ) = F / [1 + (F − 1)ρ²].**

The identity is exact for the matrix’s own ρ. Catalogue values are assumptions. Six systems use the corresponding within-system estimates in [constants.json](../src/anibench/data/constants.json). The others use the pooled 0.3543. [reference.json](../src/anibench/data/reference.json) gives the 16 reference sizes and correlations. Write Cᵢ for system i’s capacity.

### Counting an assay

1. Count distinct analytes after quality control. If supplied, trimmed, lowercased `analytes` identifiers replace the reported `features` count f. Merge aliases and technical replicates before submission.
2. A questionnaire composite counts once. Use `kind: questionnaire`. The engine also treats mood as one construct and recognizes legacy names containing questionnaire(s), survey, frailty index, composite score, numbered PHQ or a word followed by “scale”. A nonzero instrument counts once even when its items or spectrum are supplied.
3. For other measured spectra the credited dimension is min(Cᵢ, f, d<sub>eff</sub>). Without a spectrum, use min(C(f, ρᵢ), Cᵢ × known), with the following coverage estimate.

```
seen  = min(1, f / F)
known = seen + (1 − seen) × ceiling × f / (f + max(half, 0.25 × √F))
```

The six fitted curves estimate recovery of hidden features from random panels. The tuning split for the first fold is reused across folds, so some optimism is possible. Other systems use default ceiling 0.564 and half 31.5, except the genome (direct coverage only) and epigenome (RNA curve). The square-root floor is a design choice to limit extrapolation to large reference panels.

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
| `tau_within` | 0.3543 | Within-system correlation |
| `tau_between` | 0.0764 | Between-system correlation and baseline prediction prior |
| `tau_change` | 0.0287 | Correlation of changes |
| `tau_effect` | 0.284 | Treatment effect in baseline standard deviations |
| `tau_together` | 0.0804 | Correlation of responses |
| `tau_personal` | 0.4627 | Person-to-person response spread in baseline standard deviations |

## Value of information

Rescore each proposed change. ΔS is the change in Whole Human on a 0–1 scale. For each system, assay name, cohort, arm set and participant count, charge each distinct study day once. Subtract baseline totals to get ΔUSD and aggregate Δhours. [Editable units](../src/anibench/data/constants.json) cover assay costs and active minutes per participant-day. They exclude treatment, setup, recruitment, travel and possible shared-draw savings.

**VOI per $1,000 = 1,000 ΔS / ΔUSD** and **VOI per participant-hour = ΔS / Δhours**.

The website and CLI text multiply by 100 for percentage points. A nonpositive denominator gives an undefined rate. Positive gains with two positive denominators come first, ordered by the geometric mean of the rates. Other changes have zero ranking efficiency. Break ties by gain then name. The sequential planner selects up to five distinct changes with gain above 0.00005, rescoring at each step. This greedy search can miss better combinations.

The main schedule is the longest with at most 24 visits, defaulting to day zero. Standard additions use this schedule, except genome at baseline and daily signals and appearance daily through at least day seven. Other options include doubling enrollment, a day-28 repeat for snapshots, 13 visits 30 days apart and balanced parallel comparisons. Resizing uses whole participants with proportional allocation. The control scenario splits enrollment between active care and controls. The crossover scenario repeats positive visits for each treatment and control period.

## Catalogue and uncertainty

The standard ranking requires a completed or ongoing study, independent ethics approval, a paper or preprint and at least ten participants. Other cards remain available separately. Every reported assay enters the card. Evidence grades and count estimates accompany [study cards](STUDY_CARDS.md).

The [build](../scripts/build.py) uses seed 20261221. In 400 draws it resamples measured values within each prior, the default stability (upper middle of six resampled values) and a measured panel curve for the default. A zero resampled prior falls back to one quarter of its original scale. It multiplies estimated feature counts and estimated participant counts by independent log-uniform factors from 0.5 to 2, capping participants at eligible enrollment. Each study draws one uniform z for overlap. Report the sorted values at zero-based positions 20 and 380 for scores and places. These are sensitivity ranges. Overlap does not imply a statistical tie. Separately, 4,000 draws of independent exponential family weights test which study leads.

## Limits and provenance

The [Python](../src/anibench/engine.py) and [browser](../site/engine.mjs) engines implement the same assumptions. Earlier split-half checks used the calibration datasets and predate the current geometry. They cannot validate discovery yield across independent cohorts. Attrition, specimen handling, cluster allocation, carry-over and data access are outside the model. The sensitivity ranges exclude uncertainty in system definitions, reference correlations and unit costs.
