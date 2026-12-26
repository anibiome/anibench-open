# AniBench 4.0. Measuring coverage and coordination in human studies

Bruno Balen · ANI Biome · 26 December 2026 · Research draft, version 4.0.0 · Awaiting peer review

## Abstract

A trial can sample thousands of correlated molecular features and still miss the temporal relationship between metabolism and physical function. AniBench quantifies this distinction with three complementary measurements. Effective width estimates the number of independent dimensions observed in a participant. Depth measures repeat observations linked in elapsed time. A graph measures how well the sampling design connects the systems.

Across 73 eligible catalogue studies, UK Biobank (9.5%) led the observational benchmark and DIRECT-PLUS (1.3%) led the intervention benchmark. The planner estimates marginal information per $1,000 and per participant-hour.

## Study design and the human-body world model

Changes in energy supply, immune signalling and physical activity evolve on different time scales. To test a coupled dynamical model, an investigator needs to know whether two states were observable in the same person, which measurements preceded a perturbation, and what was available at prediction time. Two panels acquired in different participants supply marginal distributions. They cannot identify within-person co-movement.

AniBench provides an open benchmark for evaluating how relevant a clinical trial or human dataset is for training a whole-human biological world model. An investigator can audit an existing study or plan a new one before committing budget and participant burden.

### Effective dimensionality and the per-person index

For nonnegative eigenvalues of a standardized assay correlation matrix, let pᵢ = λᵢ / Σλ. The participation ratio **d_eff = 1 / Σpᵢ²** is bounded by spectral effective rank **exp(−Σpᵢ ln pᵢ)**. A rank-one assay has one effective dimension regardless of probe count. Our reference ceiling for a system with F variables and root-mean-square off-diagonal correlation ρ is **C = F / [1 + (F − 1)ρ²]**, from the trace and squared trace norm of the correlation matrix. We use six layer-specific correlation estimates and a pooled estimate elsewhere.

The catalogue contains study descriptions. Where no spectrum is available we bound the dimension by both the panel participation ratio under the reference correlation and the reference capacity multiplied by estimated coverage. The method specifies the coverage curves. We count a questionnaire composite once. Expanding the VITAL frailty index to 36 items leaves its Intervene score at 0.99%, equal to the original 0.99%.

For each system take the maximum effective dimension across its assays after weighting by participant coverage. Their sum gives **W**. For a positive elapsed gap g in days use min(1, g, 365/g) transition equivalents. Multiply the sum by 1/(1 + reversals) for an ordered input schedule and zero it for unlinked visits. Let R sum the best coverage-weighted dimension times those transitions in each changing system. Then **D = 1 + R/W** and the **Width × Depth Per-Person Index = W × D**. An empty design scores zero. This dimension-weighted depth prevents a daily sensor from turning a one-time molecular panel into daily molecular observations.

### Coordination geometry

An edge requires shared participants. We match visits one to one within half a day for longitudinal bridges. Let o denote the overlapping fraction, K the synchrony weight and T the matched transition equivalents after calendar discounts. Across eligible assay pairs we take the strongest edge **Aᵢⱼ = max oK(1 + T)/(2 + T)**. The second-smallest eigenvalue **λ₂** of the normalized Laplacian **I − Dg⁻¹ᐟ² A Dg⁻¹ᐟ²** measures connectivity, where Dg is the degree matrix. Disconnected graphs and singleton designs have zero connectivity.

Normalized connectivity alone is insensitive to uniform thinning. We therefore compute a second graph with edge strength **max oT/(1 + T)**. Its maximum spanning tree over changing systems has weakest link B. B is zero without a spanning tree or two changing systems. For m observed systems we report **coherence = B × min(1, λ₂(m − 1)/m)** and **coordinated W × D = coherence × W × D**. A broad snapshot retains width and receives zero coordinated longitudinal credit. Sampling connectivity describes the ability to observe coordination. Evidence of physiological coupling still requires measured joint dynamics.

### Information and interventions

For a normal prior of scale τ and inverse sampling variance m, expected fractional variance reduction is **mτ²/(1 + mτ²)**. Observe covers 241 questions about within-system organization, between-system associations and changes on six time scales. Intervene covers 119 questions about average response, joint response and individual response. Each system carries its reference capacity and each pair carries the product. Observed shares scale the credit. Families enter in proportion to their question counts.

The intervention model distinguishes estimable treatment contrasts from shared background drift. It evaluates responses at 1, 28, 180 and 365 days. The typical within-system correlation is 0.354, the between-system correlation 0.076 and the correlation of changes 0.029. We average four effect scales from the empirical scale through one eighth of it. Whole Human averages Observe and Intervene, using zero intervention contribution for observational designs. These quantities describe design potential. Treatment outcome never enters the calculation.

### Resource allocation

For each proposed change we rescore the entire design. Let ΔS be the change in Whole Human. **VOI per $1,000 = 1,000 ΔS / ΔUSD** and **VOI per participant-hour = ΔS / Δhours**. We rank positive priced gains by the geometric mean of these rates. Unit prices and active minutes are editable planning assumptions. Treatment changes without an assay increment have no efficiency estimate. The ranking is a local design comparison and excludes fixed costs, travel, intervention costs and shared collection savings.


## Catalogue results

The catalogue includes 73 ranked studies, 47 of them trials. Eligibility requires an independent ethics review, a paper or preprint and at least ten people. The same scoring functions apply to self-experiments, pilots and plans, which appear outside the standard ranking. The examples form a convenience sample.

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
