# Changelog

## 3.4.0, 22 December 2026

- Each of the 16 body systems is weighted by its Shannon bit-depth `log2(reference_features)` (zero tuned parameters, derived directly from `reference.json`), and each cross-system pair by the product of its two weights.
- Closes the phone-only exploit on every bench: an 8-week 10,000-person phone-only app now scores well below the leading real studies on Observe, Intervene, and Whole Human (and even a 1-year daily phone app stays well below UK Biobank).
- Eliminates planner conflict-of-interest: top recommendations across the 47 ranked trials are now whole-genome sequencing, monthly longitudinal schedules, methylation, factorial+personalised designs, and RNA-seq (`0` of `47` trials default to ANI's phone scan).
- Static traits (genome) count once in Depth per person (`k = 1`) and no longer inflate repeated-visit depth (`3+`, `6+`, `10+` days), so repeated depth cleanly reflects dynamic longitudinal coverage (`S3WP` at 3+, `iPOP` at 6+ and 10+).
- Held-out real-data validation (`calibration/validate.py`) removes arbitrary layer-order bias by averaging over random system subsets across 60 disjoint 50/50 person splits, and adds a matched-cost cross-system linkage/visit benchmark where AniBench tracks empirical recovery with `ρ = 1.00` (`5.2×` empirical recovery gain) while the trivial formula is completely blind (`ρ = 0.00`).

## 3.3.0a1, 22 December 2026

- Every question counts the same. Before, the 16 questions about single systems weighed as much as all 120 questions about pairs, so links between systems hardly moved a score.
- Totals fall by half or more. The same five studies lead each bench.
- New tests: links make up most of the leading cohort's score, and the same assays in the same people beat the same assays in different people.
- Scores below 1 are shown with two decimals.

## 3.2.0a1, 22 December 2026

- The square root of version 3.1 is gone. A score is again the average share of uncertainty removed.
- Nine assays that version 3.1 had dropped from 500FG, VITAL and the WHI trials are back. A test now fails if a card loses an assay.
- The check on small real studies uses people the study has not seen, and stands beside a trivial formula.
- The typical treatment effect is averaged before chance is cut off, which lowers it from 0.305 to 0.284.
- Safety tests that version 3.1 had loosened are strict again, and a phone-only trial may not beat the best real study.

## 3.1.0, 22 December 2026

- Intervene is asked at four follow-up times, so the length of a trial counts.
- The link between two assays fades with the time between them.
- Small trials without a control group no longer beat randomised ones.
- Constants measured on gut genera, on clinical values that are not calculated from others, and on each form of plasma exchange apart.
- The two WHI hormone trials have a card each.
- The study editor keeps several assays in one system.

## 3.0.0a1, 22 December 2026

- Separate benches for observing and intervening, and a combined Whole Human score. Cohorts are no longer penalised for not being trials.
- One formula replaces the earlier mix of weights, caps, penalties and geometric means.
- Constants are measured on public human data and can be rebuilt by anyone.
- GEEF corrected to two molecular layers. iPOP no longer credited with a wearable that its paper does not describe.
- Only sourced facts are ranked.
- New website, study planner, import from ClinicalTrials.gov, model challenge and paper.
- Correlations give up two observations, after our own stress test showed that two people could outscore a trial.
- One statistical model reads every trial design. It replaces separate rules, one of which let a trial score lower for being randomised.
- The main score is the average over four effect sizes. Each size can still be viewed alone.
- ELITE, GEEF, Oh My Gut! and TRIAL I checked against inventories of measured data. Missing sources found for eleven other studies, and wrong counts corrected.
- The ranking holds studies with ethics approval. A switch adds biohacking and internal pilots, without a place.
- New slider: what a study would teach us with more people, or with a comparison group. Also `anibench score johnson --people 1000 --compare half`.
- The planner shows the best changes in a row, and whether they strengthen each other.
- Bryan Johnson, the Blueprint group study and Michael Lustgarten added. ELITE cites its preprint.
- A treatment given to every group of a trial no longer earns credit. This moved ELITE from first to second on Intervene.
- Each question uses the best assay for it, so an extra assay cannot lower a score, and more people cannot either, apart from rounding to whole people. No study on the board changed.
- The slider keeps every treatment group of a trial, uses whole people, and searches up to a million of them.
- Every assay a study reports counts, for every study. Where a paper does not print the number of people, the card says whose number is used.
- New ranking: depth per person, the share of one participant's body that a study reads.
- Filters for number of people, paper and ethics approval. A place in the ranking needs approval, a public paper and at least 10 people.
- Add your own study on the website, from a study card, a spreadsheet, a trial number or a blank form. It stays in your browser.
- The website and the paper no longer use hand-picked studies as examples.
- New home page that explains why, with graphs, examples and a tool that shows what one more assay would add. The rankings and the planner have their own page.
- 23 studies by other teams added, listed before any of them was scored. Fifteen older cards corrected against their papers.
- New paper with the case for a second standard for human trials, a look back at past trials and a worked design example. New two-minute explainer.
- The worked design example is a made-up trial that follows the public rules of the XPRIZE Healthspan finals.
- A trial with K groups answers K − 1 comparisons. Nested trials no longer earn credit for an interaction, and naming the control group no longer helps. ELITE moved from fourth to ninth on Intervene.
- Cards can say which arms had an assay. STEP 2 and PEARL list their doses.
- What would have happened without a treatment keeps its full size when small effects are scored. A token control group no longer helps.
- An assay done in some arms is read as a trial of those arms. The `block` field is gone.
- The website searches every trial on ClinicalTrials.gov, reads your own design, and helps to turn a paper into a card.
- New pages: about, method, contribute, terms of use and privacy.
- The paper adds AI benchmarks, biohackers, ethics approval, sample size and the next benches.
- New name mark and colours.

Version 2 used another method. Its scores cannot be compared with these.
- An attack on our own benchmark by a hostile reviewer, and nine new rules against what it found. Each one is a test. See change 18 in the method.
- Depth per person is shown for one reading and for at least 3, 6 and 10.
- Every ranked study has a range of places, so ties are visible. The ranges include doubt about our own readings of the papers.
- A third round of studies: spaceflight, years of multi-omics, single people, the largest cohorts and long trials. Substudies became whole trials. The search is described and can be run again with `scripts/search.py`.
- A page for studies we missed, and a test that refuses claims we cannot back.
- Interests stated in full, including those of the scientists we invite.
