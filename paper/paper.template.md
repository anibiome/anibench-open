# AniBench 4.0. Measuring coverage and coordination in human studies

Bruno Balen · ANI Biome · 26 December 2026 · Research draft, version 4.0.0 · Awaiting peer review

## Abstract

A trial can sample thousands of correlated molecular features and still miss the temporal relationship between metabolism and physical function. AniBench quantifies this distinction with three complementary measurements. Effective width estimates the number of independent dimensions observed in a participant. Depth measures repeat observations linked in elapsed time. A graph measures how well the sampling design connects the systems.

Across {{studies}} eligible catalogue studies, {{leader.observe.1}} led the observational benchmark and {{leader.intervene.1}} led the intervention benchmark. The planner estimates marginal information per $1,000 and per participant-hour. In a separate five-cohort prediction evaluation, no primary track cleared every comparator. A frozen model transferred between NHANES cycles on the full panel but lost to a single clock under blood restriction and failed at Stanford.

## Study design and the human-body world model

Changes in energy supply, immune signalling and physical activity evolve on different time scales. To test a coupled dynamical model, an investigator needs to know whether two states were observable in the same person, which measurements preceded a perturbation, and what was available at prediction time. Two panels acquired in different participants supply marginal distributions. They cannot identify within-person co-movement.

AniBench provides an evaluation framework for a human-body world model. An investigator can first audit a design, then freeze a forecast and test it against simpler models in held-out people. ANIPedia serves as an external evidence node for interpreting hypotheses. It contributes no observations, training labels or credit to the scores presented here.

### Effective dimensionality and the per-person index

For nonnegative eigenvalues of a standardized assay correlation matrix, let pᵢ = λᵢ / Σλ. The participation ratio **d_eff = 1 / Σpᵢ²** is bounded by spectral effective rank **exp(−Σpᵢ ln pᵢ)**. A rank-one assay has one effective dimension regardless of probe count. Our reference ceiling for a system with F variables and root-mean-square off-diagonal correlation ρ is **C = F / [1 + (F − 1)ρ²]**, from the trace and squared trace norm of the correlation matrix. We use six layer-specific correlation estimates and a pooled estimate elsewhere.

The catalogue contains study descriptions. Where no spectrum is available we bound the dimension by both the panel participation ratio under the reference correlation and the reference capacity multiplied by estimated coverage. The method specifies the coverage curves. We count a questionnaire composite once. Expanding the VITAL frailty index to 36 items leaves its Intervene score at {{attack.vital}}%, equal to the original {{vital.intervene}}%.

For each system take the maximum effective dimension across its assays after weighting by participant coverage. Their sum gives **W**. For a positive elapsed gap g in days use min(1, g, 365/g) transition equivalents. Multiply the sum by 1/(1 + reversals) for an ordered input schedule and zero it for unlinked visits. Let R sum the best coverage-weighted dimension times those transitions in each changing system. Then **D = 1 + R/W** and the **Width × Depth Per-Person Index = W × D**. An empty design scores zero. This dimension-weighted depth prevents a daily sensor from turning a one-time molecular panel into daily molecular observations.

### Coordination geometry

An edge requires shared participants. We match visits one to one within half a day for longitudinal bridges. Let o denote the overlapping fraction, K the synchrony weight and T the matched transition equivalents after calendar discounts. Across eligible assay pairs we take the strongest edge **Aᵢⱼ = max oK(1 + T)/(2 + T)**. The second-smallest eigenvalue **λ₂** of the normalized Laplacian **I − Dg⁻¹ᐟ² A Dg⁻¹ᐟ²** measures connectivity, where Dg is the degree matrix. Disconnected graphs and singleton designs have zero connectivity.

Normalized connectivity alone is insensitive to uniform thinning. We therefore compute a second graph with edge strength **max oT/(1 + T)**. Its maximum spanning tree over changing systems has weakest link B. B is zero without a spanning tree or two changing systems. For m observed systems we report **coherence = B × λ₂ × (m − 1)/m** and **coordinated W × D = coherence × W × D**. A broad snapshot retains width and receives zero coordinated longitudinal credit. Sampling connectivity describes the ability to observe coordination. Evidence of physiological coupling still requires measured joint dynamics.

### Information and interventions

For a normal prior of scale τ and inverse sampling variance m, expected fractional variance reduction is **mτ²/(1 + mτ²)**. Observe covers {{asked.observe}} questions about within-system organization, between-system associations and changes on six time scales. Intervene covers {{asked.intervene}} questions about average response, joint response and individual response. Each system carries its reference capacity and each pair carries the product. Observed shares scale the credit. Families enter in proportion to their question counts.

The intervention model distinguishes estimable treatment contrasts from shared background drift. It evaluates responses at 1, 28, 180 and 365 days. The typical within-system correlation is {{tau_within}}, the between-system correlation {{tau_between}} and the correlation of changes {{tau_change}}. We average four effect scales from the empirical scale through one eighth of it. Whole Human averages Observe and Intervene, using zero intervention contribution for observational designs. These quantities describe design potential. Treatment outcome never enters the calculation.

### Resource allocation

For each proposed change we rescore the entire design. Let ΔS be the change in Whole Human. **VOI per $1,000 = 1,000 ΔS / ΔUSD** and **VOI per participant-hour = ΔS / Δhours**. We rank positive priced gains by the geometric mean of these rates. Unit prices and active minutes are editable planning assumptions. Treatment changes without an assay increment have no efficiency estimate. The ranking is a local design comparison and excludes fixed costs, travel, intervention costs and shared collection savings.

{{empirical_v4}}

## Catalogue results

The catalogue includes {{studies}} ranked studies, {{trials}} of them trials. Eligibility requires an independent ethics review, a paper or preprint and at least ten people. The same scoring functions apply to self-experiments, pilots and plans, which appear outside the standard ranking. The examples form a convenience sample. The empirical evaluation above uses task-specific subsets and endpoints.

### Observe

{{table.observe.5}}

### Intervene

{{table.intervene.5}}

Scores are percentage points. Ranges span the 5th to 95th percentiles of 400 sensitivity runs varying calibration, estimated inputs and overlap. Place refers to rank under those draws.

![Observe and Intervene across eligible study cards. Open circles indicate observational cohorts.](figures/benches.svg)

### Coverage and repeated sampling

{{table.person_depth.5}}

The columns report the percentage of reference capacity available on at least the stated number of days per participant. {{leader.person_depth.1}} leads one-day coverage. {{leader.repeat3.1}} leads at three days and {{leader.repeat10.1}} at ten. More participants can improve population precision while leaving individual width unchanged.

### Sampling geometry

These study cards lead on Observe, Intervene, one-day coverage or design W × D. A zero bridge means that paired repeat visits cannot connect all changing systems. Individual pairs may still support forecasting.

{{table.geometry}}

![Question coverage in the two leading studies. The diagonal shows individual systems. Lower and upper triangles show between-person links and within-person changes on separate scales.](figures/map.svg)

### A trial-design comparison

For each ranked trial we evaluated candidate changes under the stated cost and time assumptions. Adding a system ranked first in {{lookback.systems}} of {{trials}} designs. These rankings will change when local prices or collection times change. For the leading trial the five sequential changes together added {{road.leader.together}} percentage points, compared with {{road.leader.alone}} points summed in isolation.

{{table.voi}}

## Interpretation and limitations

The external transfer experiment evaluates a fixed predictor on a common endpoint. The independent-cycle result and the cross-institution failure bound the generalization claim. The WHO comparator uses available proxy variables. The transfer endpoint is a laboratory composite. Prospective prediction of clinical outcomes remains an open question.

Each bootstrap treats the person as the resampling unit. Multiple rows from one person do not create additional independent subjects. A smaller pooled MSE or a larger AUROC can coexist with failure under paired, equal-person loss. The trials, reconstruction tasks and forecasts have different outcomes, so we do not average model errors across tasks. The arithmetic mean of the five indices is sensitive to the large Stanford index.

The reference correlations are borrowed where spectra are absent. Panels from different tissues may have different redundancy. Assumed nested overlap is optimistic. Neither co-sampling nor a favorable design score establishes a causal interaction. Attrition, cluster allocation, carry-over and selective reporting can reduce actual information. Calibration includes iPOP and a plasma-exchange trial. The existing split-half analysis predates this scoring revision. A prospective comparison of design scores with independent replication yield remains outstanding.

## Interests and governance

ANI BIOME PBC funds this work, runs ELITE and GEEF, produces AgeBiotics and a phone scan, and is an XPRIZE Healthspan finalist. Bruno Balen and Nika Pintar are named inventors on patent applications for multispectral measurement, the trial platform and AgeBiotics. Some ELITE coauthors and scientific advisers to ANI lead cohorts in the catalogue. No external endorsement is implied.

Removing the phone scan changes ELITE one-day coverage from {{elite.depth}}% to {{noscan.elite}}%. Capping each layer at 20 participants gives {{elite20.person_depth}}%. Study identity and sponsorship carry no score weight.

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
