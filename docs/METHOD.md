# AniBench 4.0 scoring method

AniBench separates design capacity, resource efficiency and empirical prediction. A study card specifies which questions the design can address. Held-out outcomes test a model separately. ANIPedia supplies external evidence for interpreting candidate mechanisms in a human-body world model.

## Width × Depth Per-Person Index

For a standardized panel, use the nonnegative eigenvalues of its correlation matrix after consolidating technical replicates. Normalize them to probabilities pᵢ = λᵢ / Σλ. An all-zero spectrum contributes zero.

**d_eff = (Σλ)² / Σλ² = 1 / Σpᵢ² ≤ exp(−Σpᵢ ln pᵢ)**

The right side is the spectral entropy ceiling. A single mode gives one dimension. Equally weighted orthogonal modes each contribute one. The reference capacity of system i is the participation ratio of its F-variable reference panel with off-diagonal RMS correlation ρ.

**Cᵢ = F / [1 + (F − 1)ρ²]**

The denominator follows from the sum of squared correlations, including F diagonal ones. Six systems use the corresponding within-system calibration estimate in [constants.json](../src/anibench/data/constants.json). Other systems use the pooled RMS 0.3543. [reference.json](../src/anibench/data/reference.json) records each value. The assumptions limit the influence of redundant high-density panels.

- An assay spectrum supplies min(Cᵢ, d_eff). For a legacy card without eigenvalues, use the smaller of the panel participation ratio at its own size and Cᵢ times the coverage estimate below. These are estimates conditional on the reference correlations.
- Count unique analyte identifiers if supplied. A reported questionnaire composite counts once, including the 36-item VITAL frailty index. Mood is treated as one construct. Mark instruments explicitly in new cards. The legacy text rule also recognizes questionnaire, survey, frailty index, composite score, PHQ and scale descriptions.
- Use the best assay for each question. Copying or splitting the same instrument into rows for the same visits adds no dimensions. Consolidate technical replicates before estimating a spectrum.

Let u be the assay dimension multiplied by the fraction of participants measured. W sums the maximum u in each system. Ordered study days are deduplicated for duration calculations. For each positive gap g in days, add min(1, g, 365/g). The sum counts transition equivalents. Multiply by q = 1/(1 + number of backward steps in the submitted sequence). Unlinked visits have q = 0. Sorting restores chronology after the audit. Duplicate timestamps add nothing. Fractional days earn fractional resolution and gaps over a year receive less weight.

Let R sum the maximum u times discounted transition equivalents for each changing system. **D = 1 + R/W** and **W × D = W + R**. Both are zero for empty designs. A one-time genome contributes only to W. Reversal discounts also reduce repeated reliability, change counts and treatment precision. Explicitly unlinked panels cannot establish paired observations or intervention response.

## Cross-system coherence and coordination geometry

Each measured system is a vertex. Different cohorts and disjoint treatment arms share no edge. Within a cohort, o is the estimated joint participant count divided by total enrollment. The default is nested overlap, limited by shared arms. Sensitivity draws interpolate between chance and nested overlap. K is the time synchrony weight defined under visits and links. Match visits one to one within half a day, then compute T from the resulting midpoints using the elapsed-time rule and the smaller q. A fixed trait has T = 0.

1. Take the strongest edge **Aᵢⱼ = max oK(1 + T)/(2 + T)** over assays. The diagonal is zero.
2. With degree matrix Dg, compute the second-smallest eigenvalue **λ₂** of **L = I − Dg⁻¹ᐟ² A Dg⁻¹ᐟ²**. The Fiedler value is zero for disconnected graphs, isolated vertices or fewer than two systems. Both engines use symmetric Jacobi rotations.
3. Construct a longitudinal graph on changing systems with edges **max oT/(1 + T)**. Its weakest-link bridge B is the smallest edge in a maximum spanning tree. Without two connected changing systems spanning the full dynamic set, B is zero.
4. For m vertices, **coherence = B × min(1, λ₂(m − 1)/m)**. The factor normalizes a complete uniform graph. **Coordinated W × D = W × D × coherence**. A one-visit design or a disconnected longitudinal design has zero coordinated index.

This geometry describes co-sampling opportunities. Testing physiological coupling requires joint measurements. The coordinated index is separate from the information scores so a valid cross-sectional design can retain its observational credit.

## Trial design and value of information

For each addition, rescore all systems and interactions. Let ΔS be the change in Whole Human on a 0–1 scale. Count assay days across the participants who receive each assay. Identical rows count once. Subtract baseline resources to get incremental USD and aggregate participant-hours.

**VOI per $1,000 = 1,000 ΔS / ΔUSD**

**VOI per participant-hour = ΔS / Δhours**

The website and CLI multiply rates by 100 for percentage points. Positive changes are ranked by the geometric mean of both rates. Zero denominators have undefined rates. Group changes with no extra panels are unpriced. Sequential planning recomputes gains and costs after each change. This greedy procedure can miss combinations that are better together.

The [default units](../src/anibench/data/constants.json) are illustrative USD and active minutes per participant per assay day. They exclude treatments, setup, recruitment and travel. Shared draws may cost less. Edit both inputs for local scenarios. Results are conditional on those assumptions.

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

## Expected information

Take one question, for example "does this treatment move blood proteins?". Before the study, the true answer could be anything of typical size `tau`. The study measures it with information `m`, meaning one divided by the sampling variance. For a normal prior and normal noise, the share of uncertainty the study removes is

```
credit(m, tau) = m·tau² / (1 + m·tau²)
```

It is 0 with no data, one half when the noise equals the signal, and approaches 1 but never reaches it. This scalar credit enters a weighted average across the reference questions.

A question about a correlation needs averages and spreads first. Those use up two observations, so correlation questions get `m − 2`. Two people alone therefore teach nothing about what goes with what.

## Six families of questions

There are 16 body systems, from genome to daily signals ([reference.json](../src/anibench/data/reference.json)).

| Bench | Family | Question | Number of questions | Information `m` |
|---|---|---|---|---|
| **Observe** | Within systems | How is one system organised across people? | 16 | people × stability |
| | Between systems | How do two systems go together across people? | 120 pairs | people measured on both × both stabilities |
| | Change | How do two systems move together inside a person? | 105 pairs × 6 time scales | non-overlapping changes at that time scale, limited by the number of people |
| **Intervene** | Average response | What does the intervention do to a system? | 14 × 4 contrasts × 4 follow-up times | arm sizes ÷ (outcome variance + how much people differ in their response) |
| | Response together | Which systems respond together? | 91 pairs × 4 contrasts × 4 follow-up times | arm sizes, same people in both, measured close in time after treatment starts |
| | Who responds | Can we tell from baseline who will respond? | 14 × 4 contrasts × 4 follow-up times | arm sizes × reliability of one person's response. Needs a measurement before treatment |

Intervene leaves out two systems. The genome does not respond, and taking the medicine or following the diet is the treatment, not a response to it.

**Question weights.** Each system carries its reference capacity Cᵢ. Assay coverage for scoring is its credited dimension divided by Cᵢ. A pair has the product of the two system weights. Within a family, we take the weighted average over all eligible systems or pairs. Then each family contributes in proportion to how many questions it contains. The [Python implementation](../src/anibench/engine.py) and [browser implementation](../site/engine.mjs) use the same rules.

- **Observe** has 241 questions: 16 about single systems, 120 about pairs of systems, and 105 about pairs that move together. The genome does not move, so it is not in the last group.
- **Intervene** has 119: 14 average responses, 91 pairs that respond together, and 14 about who responds.
- Time scales, follow-up times and contrasts are parts of a question. We average over them inside it.

The Observe score is `(16 × Within + 120 × Between + 105 × Change) / 241`. Intervene uses `(14 × Average response + 91 × Response together + 14 × Who responds) / 119`. Questions the study cannot ask count as 0. The website shows how many points each family adds. **Whole Human** is the average of the two benches.

- An observational cohort has no Intervene score. It shows as "not applicable", not as a zero, and it is not penalised for it on Observe.
- A trial also observes people, so it gets both.
- Whole Human asks for both kinds of knowledge, so a study that does one kind can reach 50% at most.

The four contrasts are one intervention, a second one, the interaction of the two, and personalised versus fixed care. The next section says how a trial is turned into these four.

## Reading a trial

One statistical model covers every design. Each group's average change is the sum of

- the treatments that group received,
- the interactions between them, up to three at a time, and
- what would have happened anyway: time, expectation and regression to the mean.

Before the trial the treatments and their interactions are uncertain, with typical size `tau`. What would have happened anyway is 2.5 times as uncertain as a full-size treatment effect, also when we score smaller effects. The 2.5 is our choice. We then ask how much of the uncertainty about each treatment the group results remove. With normal distributions the answer is exact: `x' (X X' + noise)⁻¹ x`, where `X` is the table of who got what and `x` is the column for one treatment. For one treatment in one group it becomes the credit formula above, with the background as extra noise.

Everything else follows, without separate rules:

- **Randomised groups share the same background.** Comparing them removes it, so a large trial can approach full credit.
- **Without randomisation each group has its own background.** Because it is 2.5 times as uncertain as a full-size effect, one question about an uncontrolled treatment cannot earn more than 14%, however many people take part. For smaller effects the limit is much lower. The sham arm we measured drifted far less than that (0.10 against a treatment effect of 0.28), but it had 7 to 10 people, so we do not lean on it.
- **Four follow-up times.** Every Intervene question is asked from day 1, day 28, day 180 and day 365 after treatment starts. A two-day trial can answer only the first. An 18-month trial can answer all four.
- **Who responds needs a baseline.** Without a measurement before treatment nobody can say how much a person changed.
- **Linked responses need visits close in time.** Two systems earn credit for responding together only if the same people had both measured close in time after treatment started.
- **Doses of one drug are one treatment**, unless the dose is all that differs between the groups. Write the dose after the name, as in "rapamycin 5 mg", or after an @ sign.
- **Things always given together are one treatment.** Two drugs in one pill cannot be told apart.
- **A treatment that every group received** earns nothing in a trial with several groups. It cannot be told apart from time passing, so it is part of the background.
- **A trial with K groups answers K − 1 comparisons**, whatever its groups are called. One group is the reference: the untreated one, or else the one that shares least with the others, or else the largest. A question counts only if the groups can tell it apart from the others.
- **Only a design with each treatment alone and together** can answer whether they interact. If green tea was only given on top of a diet, the trial compares two diets and says nothing about an interaction.
- **A token control group is worth little.** One untreated person beside 10,000 treated people scores like no control group at all.
- **Splitting a trial by sex or site adds nothing.** If men and women were randomised separately to the same options, the card uses the same names for both.
- **People respond differently.** The average response of a few people says little about everyone, however well each one is measured. We add the measured spread between people (0.463 SD) to the noise.
- **A crossover needs a sample in every period.** With two treatments and one sample after the start, nothing can be compared.
- **An assay done in some groups compares only those groups.** Done in one group, it counts as a before and after reading of that group.

"First" and "second" are the two best-answered treatments, "interaction" is the best-answered pair, and "policy" is personalised care.

## How much of a system does a panel read?

A 92-protein panel does not read 11,000 proteins, but proteins predict each other. So

```
known = seen + (1 − seen) · ceiling · f / (f + max(half, 0.25·√full))
```

where `seen` is the fraction of the system measured directly, `f` is the number of features, `full` is the size of the whole system, and `ceiling` and `half` are measured: we hide features of a layer and predict them, in people the model has not met, from random panels of growing size. The setting of the linear model is chosen on the same people, so the ceilings are slightly optimistic. The term `0.25·√full` is our choice. It keeps four methylation sites from standing for 28 million.

Two systems follow a rule instead. For the genome only what is read counts, because variants say little about each other. For the epigenome we borrow the curve of gene expression, the closest assay we could measure.

We first planned a logarithmic rule. A saturating curve fitted better in five of the six measured layers, so we replaced it before the freeze.

## Where the constants come from

The six prior scales are measured by [calibrate.py](../calibration/calibrate.py) on two public human datasets: iPOP (about 100 people followed for years, six layers) and a randomised, sham-controlled plasma-exchange trial, where each form of exchange is compared with sham. Clinical values that are calculated from others are left out, and each gut genus counts once.

| Constant | Value | Meaning |
|---|---|---|
| `tau_within` | 0.354 | true correlation of two features in one system |
| `tau_between` | 0.076 | true correlation across two systems, between people |
| `tau_change` | 0.029 | true correlation of two systems moving inside one person |
| `tau_effect` | 0.284 | true treatment effect against sham, in baseline SD |
| `tau_together` | 0.080 | true correlation of two systems' responses |
| `tau_personal` | 0.463 | true person-to-person spread of response, in baseline SD |

"True" means that the spread expected from chance alone was measured by shuffling, or from the standard error, and subtracted. Each value is the root mean square over the measured layers. Stability (the share of a feature's variance that belongs to the person) runs from 0.68 for immune cytokines and 0.67 for clinical labs to 0.06 for blood RNA.

## Visits and links

Samples taken on one day count as one visit. They count apart only for the question of how systems move together within a day.

Two assays in the same people count as a pair if they were run close in time. The link fades as `exp(−days apart / 90)` and is gone after a year. The 90 days are our choice. The genome does not change, so it links across any gap. For Change, both assays have to be read at both visits, within a tolerance that grows with the time scale from half a day to 30 days.

People differ in how their systems move together. We assume this spread is as large as the typical link between two systems across people (0.076), because we could not measure it. So one person followed every day for a year earns little on Change, and a hundred people with seven visits lose almost nothing.

## Large and small effects

Biology has large effects and small ones. A study of five people can find a large effect and will miss a small one. If we scored one size only, that choice would decide the ranking.

So the main score is the average over four sizes: the size measured in people today, half of it, a quarter and an eighth. Each halving takes four times the information. In statistical terms this is a prior that spreads over scales, instead of betting on one. Surveys of real trials also find that effects follow a mixture of sizes, not one.

The four sizes are called levels 1 to 4, and each can be viewed alone.

## Every reported assay counts

If a study reports that it ran an assay, the assay counts. We never leave one out because a detail is missing. Each card says where we read about the assay: the *paper* or its public data, the *abstract*, a public statement on the *web*, the *study team*, or our own *estimate*. When a paper reports an assay but does not print how many people have it, we use the study team's number if we have it and otherwise our own reading. The card says which. Panel sizes follow one convention where a paper gives none: 16S counts as 300 taxa, shotgun sequencing as 1,000, a methylation array as 850,000 sites. Planned studies are scored as planned and listed separately.

A false card gives a false score. We link every source so that a reader can check it.

## The standard ranking, and the filters

A place in the ranking needs three things: review by an independent ethics committee, a public paper (peer reviewed or a preprint) and at least 10 people. Self-experiments, exploratory pilots and very small studies are one click away under "Include self-run & pilots". They are scored by the same formula and shown without a place. Readers can also filter by number of people, by paper and by ethics review.

None of these filters changes a score. Approval protects people, but it does not change what a measurement can tell us.

## Coverage at repeated visits

Observe and Intervene both grow with the number of people, so a small study that reads almost everything in each person looks modest on them. Depth per person shows that side. For each of the 16 systems it takes the share of the system the study reads, times the share of its participants who had that assay, and takes the weighted average across all 16 systems using the same effective capacities. It does not depend on how many people took part. It is shown beside the benches and is not part of any other score.

Wide is not the same as often. So we show the same number again for what was read on at least 3, 6 and 10 different days. The genome contributes once and adds nothing to repeated depth. A study can lead on the first and not on the others.

## What if more people did it?

The slider takes a study and gives it a different number of people, each measured on the same schedule. It assumes they are different people. A thousand copies of one person would teach us nothing about how people differ. There are three comparisons: as the study was done, with a random half who change nothing, and with everyone going through every treatment and a period without one, in random order. Each of those periods is as long as the original study, with the same visits. A trial with several treatment groups keeps them all. Groups are always whole people. A programme of a hundred supplements counts as one treatment, so no number of people can show which part of it works.

`road` picks the best single change, applies it, and picks again. It compares the total with what the same changes would give one at a time. It always takes the best next step, so a different set of five could do slightly better.

## Uncertainty

Each constant rests on 5 to 15 measured layers or layer pairs. We resample them. In the same runs we move every number on a card that is our estimate, down to half or up to double, and we let the number of people who had two assays fall as low as chance would give. Then we rescore every study and report the 90% range of its score and of its place. Studies whose places overlap are ties. We also redraw the family weights at random, to show which rankings depend on the choice of family weights.

## Limits and provenance

Calibration uses the same iPOP resource that contributes one of the model tasks. Earlier split-half results in the validation file describe the previous scoring version. The five-cohort evaluation measures prediction and transfer. A prospective test of whether higher design scores predict more replicated discoveries remains open.

The model does not adjust for cluster randomization, carry-over, specimen handling, access or attrition. The published sensitivity ranges cover estimated counts and calibration uncertainty. They exclude uncertainty in the choice of systems, reference correlations and costs. [Study cards](STUDY_CARDS.md) document evidence and [the changelog](../CHANGELOG.md) records revisions.
