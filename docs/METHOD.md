# Method

**First fixed on 21 December 2026, before any study was scored with it, and changed many times since.** Every change is listed at the end, with what it did to the scores.

## The question

> If you ran this study perfectly, how much of what we do not know about human biology could it tell us?

AniBench scores what a study is *able* to teach. It does not score whether the treatment worked. A clean trial with a null result keeps its full score.

## One formula

Take one question, for example "does this treatment move blood proteins?". Before the study, the true answer could be anything of typical size `tau`. The study measures it with information `m`, meaning one divided by the sampling variance. For a normal prior and normal noise, the share of uncertainty the study removes is

```
credit(m, tau) = m·tau² / (1 + m·tau²)
```

It is 0 with no data, one half when the noise equals the signal, and approaches 1 but never reaches it. There are no bonus points, penalties or caps anywhere in the score. Small studies score low because `m` is small, not because a rule says so.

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

**How questions are weighted in 3.4.** Each system has weight `log₂(reference_features)`. A pair has the product of the two system weights. Within a family, we take the weighted average over all eligible systems or pairs. Then each family contributes in proportion to how many questions it contains. The [Python implementation](../src/anibench/engine.py) and [browser implementation](../site/engine.mjs) use the same rules.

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

All are measured by [calibrate.py](../calibration/calibrate.py) on two public human datasets: iPOP (about 100 people followed for years, six layers) and a randomised, sham-controlled plasma-exchange trial, where each form of exchange is compared with sham. Clinical values that are calculated from others are left out, and each gut genus counts once.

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

## Depth per person

Observe and Intervene both grow with the number of people, so a small study that reads almost everything in each person looks modest on them. Depth per person shows that side. For each of the 16 systems it takes the share of the system the study reads, times the share of its participants who had that assay, and takes the weighted average across all 16 systems using the same resolution weights. It does not depend on how many people took part. It is shown beside the benches and is not part of any other score.

Wide is not the same as often. So we show the same number again for what was read on at least 3, 6 and 10 different days. The genome contributes once and adds nothing to repeated depth. A study can lead on the first and not on the others.

## What if more people did it?

The slider takes a study and gives it a different number of people, each measured on the same schedule. It assumes they are different people. A thousand copies of one person would teach us nothing about how people differ. There are three comparisons: as the study was done, with a random half who change nothing, and with everyone going through every treatment and a period without one, in random order. Each of those periods is as long as the original study, with the same visits. A trial with several treatment groups keeps them all. Groups are always whole people. A programme of a hundred supplements counts as one treatment, so no number of people can show which part of it works.

`road` picks the best single change, applies it, and picks again. It compares the total with what the same changes would give one at a time. It always takes the best next step, so a different set of five could do slightly better.

## Uncertainty

Each constant rests on 5 to 15 measured layers or layer pairs. We resample them. In the same runs we move every number on a card that is our estimate, down to half or up to double, and we let the number of people who had two assays fall as low as chance would give. Then we rescore every study and report the 90% range of its score and of its place. Studies whose places overlap are ties. We also redraw the family weights at random, to show which rankings depend on the choice of family weights.

## What this does not tell you

- On large effects alone (level 1), very small and very deep studies do well. Five people with every system fully read reach 3.2 on Observe, above iPOP's 2.7. Averaged over all four sizes they reach 1.1 against 1.3.
- The four effect sizes and their equal weights are a choice. The sizes were fixed before any scoring. Averaging them was decided afterwards, when we had already seen rankings. We do not know the true mixture for every system.
- The model also learns a little from the change inside a treated group, so it matters which group was untreated. Calling the untreated group a treatment gained nothing in our tests with two or three groups, or with equal groups. With four groups that differ up to four times in size it gained up to about 8%, and about 30% in extreme cases, such as 5 untreated people and thousands of treated ones. In a trial with two groups, naming the smaller one lowers the score a little. Cards that list a placebo as a treatment are refused.
- The Intervene constants come from one trial of plasma exchange in 42 people, and one of its five layers showed no effect beyond chance. Constants from a drug or diet trial would move the scores.
- Clusters are not modelled. Two villages of 1,000 people score like 2,000 people randomised one by one, which is far too high. The same goes for blinding, carry-over, tissue against blood, and sick against healthy people: none of them changes a score.
- Twenty markers in each of 16 systems, once, in 5,000 people would score 2.5 on Observe. Our panels were that redundant. Such a study would see broad patterns and miss specific ones.
- How a questionnaire is counted matters. VITAL asked 25,000 people 36 questions and reports them as one frailty index. We count the index as one feature. Counting 36 would lift its Intervene score from 0.59 to 0.94.
- DASH-Sodium also compared three salt levels within each person. The engine reads only the comparison of the two diets, so its score is too low.
- **What the validation tests.** The [within-dataset split-half checks](../src/anibench/data/validation.json) compare design scores with empirical recovery in people held aside from each split, using the same two datasets (iPOP and plasma exchange) that supplied the `τ` constants. On the `n = 5` matched-cost iPOP designs varying only participant linkage and visit cadence (holding people, systems and features fixed), AniBench achieved `ρ = 1.00` (5.2× cross-system recovery gain) while a simple `systems × log(N) × √features` baseline was blind (`ρ = 0.00`). Across all sub-designs, overall rank correlations for AniBench versus the simple baseline were `0.96` vs. `0.95` on iPOP, and `0.77` vs. `0.80` on plasma exchange (`0.96` for AniBench within the 14 randomised trials). It remains open whether higher scores predict more replicated discoveries in independent studies.
- Papers rarely say how many people had two layers at once. We assume the smaller group had both. That is an upper bound, and it favours cohorts whose layers come from separate papers. If the overlap were only what chance gives, no study would lose more than 0.8 points on Observe or 0.06 on Intervene. The published ranges include this doubt.
- Links are harder to learn than single systems. They need about 20 times as much information, because their true size is smaller. The middle study reads 9 of the 16 systems, so it can see at most 36 of the 120 pairs. That is why 81% of its Observe score still comes from single systems, and 78% of the middle trial's Intervene score from average effects. In the leading cohort 66% of the score comes from links. Changes over time add 1% or less in most studies.
- Our hypothetical eight-week phone-only trial with 10,000 people scores 1.44 on Whole Human, compared with 4.17 for UK Biobank. A phone can cover some systems in depth while providing no molecular measurements. Inspect the system map alongside the total. ANI makes a phone scan.
- Three settings of the trial and timing rules are our choices: the size of the background (2.5), the 90 days and the four follow-up times. We tried a background of 1 and 4, 30 and 270 days, and a single follow-up time. The same five studies led each bench every time, though their order on Intervene can change.
- Some numbers of people per assay are not printed in the paper (including for ELITE and several large cohorts). Where absent, cards use estimates from the published cohort size and mark them as estimates, which widens their uncertainty ranges.
- iPOP supplies most of the constants and is also one of the ranked studies.
- It scores the design, not the execution, data quality, sample handling or access.
- The sixteen systems, their reference sizes, the four contrasts and resolution weights are conventions. They are in the open files so that you can change them.
- Constants come from blood, stool and nose samples. Brain, cognition, mood, movement, appearance and daily signals borrow the median of the measured layers until someone measures them.
- Panels are calibrated inside one platform, which makes neighbouring features look a little more predictable than they are.
- Diversity and number of sites are listed, not scored, because we have no measured constant for them.

## Changes since 21 December

1. **Sourced facts only (same day, after the first scoring).** The first run ranked estimates and sourced facts alike. One cohort then reached 11% without a single checked fact. The formula did not change. The rule lowered ANI's own ELITE study from 11.1 to 3.7 on Observe.
2. **Two observations per correlation (same day).** Our own stress test caught this. Two people with everything measured scored 7.6 on Observe, above a trial of 146. A simulation showed that a correlation from two people removes 7% of the uncertainty where the formula claimed 22%. We now subtract two observations from every correlation question. The two-person study fell to 0.3. Among ranked studies the largest move was 0.6 points, for the iPOP study of a single person. No other moved by more than 0.3.
3. **One model for every trial (same day).** Bruno Balen asked why ELITE, with drugs in both groups, scored below GEEF. Part of the answer was our mistake. With every layer counted, ELITE scored 1.5 on Intervene as the randomised trial it is, and 2.0 if we ignored its randomisation. Randomising must not lower a score. The old rule gave no credit for what both groups received. The separate rules for each kind of design are now one model, described under "Reading a trial", and checked against simulations.
4. **Average over effect sizes (same day).** The headline used to be level 1, the size measured today. It favoured very small, deep studies, which our stress test had already shown. It is now the average over all four levels. This lowers every score, and small studies most: iPOP from 9.7 to 5.6 on Observe, and ELITE from 12.5 to 5.5.
5. **Better sources (same day).** Study cards were checked against published protocols and preprints. ELITE gained RNA, tongue microbiome and other layers that had no source before, and its protein panel and methylation site counts were corrected. GEEF rose to 144 and 133 people for its two molecular layers, from 138 and 82.

6. **Sources for other studies (same day).** Checking only our own studies would have been unfair, so we searched for the missing sources of twelve others. On Observe, TwinsUK rose from 2.6 to 10.9, MESA from 0 to 9.0, BLSA from 1.8 to 9.5, UK Biobank from 12.7 to 16.7 and CALERIE 2 from 1.9 to 5.4. We also found our own errors. HPP fell from 9.1 to 7.5, because we had marked panel sizes as sourced that its abstract does not give. MoTrPAC measured proteins in 44 people, not 175. In the plasma-exchange trial we had counted a label column as a person, and a third visit that most of the public files do not contain. The constants were not affected.

7. **Adversarial audit (same day).** An internal audit tested the first version for edge cases. It found that the ClinicalTrials.gov import split people evenly between groups even when the results give the numbers, and gave every system the latest visit of any outcome. Both are fixed. A study without any sourced layer is now shown as waiting for sources instead of scoring zero. A phone-only trial of 10,000 people joined the stress tests.

8. **Oversight filters and the ELITE preprint (same day).** Bruno Balen asked for committee-reviewed published studies only by default, with a separate toggle for self-run studies and exploratory pilots. We verified oversight records for every ranked study. ELITE now cites its public preprint, with protein panels matching the preprint (1,034 and 120 proteins instead of 938 and 123, which moved no score by 0.1). The planner now offers cohorts the same trial designs it offers trials.
9. **No credit for what every group received (same day).** An audit showed that writing "water" next to both groups of a trial raised its Intervene score, in our test from 0.25 to 0.47. In a trial with several groups, a treatment that everyone got is now part of the background and earns nothing. This reverses a part of change 3. ELITE was the only study on the board that gained from the old rule. It fell from 1.86 to 1.80 on Intervene, so DO-HEALTH, at 1.84, now comes first.
10. **Two assays of one system (22 December 2026).** An audit found a made-up trial that lost points when people were added. We used to pick one assay per system and use it for every question. In a large trial, a wide panel taken once could push out a smaller panel taken four times, and Intervene fell to zero. Each question is now answered by the best assay for it, so an extra assay can never lower a score. No study on the board changed. The same audit also found that the slider's comparisons merged the groups of a trial with several treatments into one, and could split a person in two. Both are fixed.
11. **No favourites, in either direction (22 December 2026).** Bruno Balen said that the page favoured ANI's trials and that stronger trials were missing. He was right. GEEF and ELITE were the fixed reference lines on the charts, ANI's planned trial opened the planner, and Bryan Johnson opened the slider. The page now picks its examples by rank, and a test fails if the code names a study. Our first attempt at a fix was wrong: it left out every assay whose number of people was not printed, and ELITE, then ranked first for depth per person in the catalogue, fell to almost zero. A study should not lose an assay that it ran. Now every reported assay counts for every study, which replaces change 1. Independent ethics review, a public paper and 10 people decide who gets a place. Depth per person has its own ranking.
12. **More outside trials, and a check of our own cards (22 December 2026).** We wrote down 24 studies by other teams before scoring any of them. The rule was: published human studies known for measuring several body systems in the same people, or for a strong design. All but one are in. For Look AHEAD we found no published study of proteins, which was the reason to list it. Several new studies came in above ours: DIRECT-PLUS and COSMOS now lead Intervene, and GEEF went from third to tenth there. We also checked older cards against their papers and corrected DO-HEALTH, PREDICT 1, CALERIE 2, PEARL, hPOP, HPP, TwinsUK, MESA, All of Us, BLSA, MoTrPAC, SHARP, the semaglutide study and GEEF. The formula did not change.
13. **Values per person (22 December 2026).** The home page and the paper now show how many values a study reads from one person: features times visits, weighted by the share of people who had the assay, without the genome. It is there to explain the goal of a million times more data per person. It does not enter any score, because many values repeat each other.
14. **A made-up trial as the worked example (22 December 2026).** The design example on the website and in the paper is a hypothetical one-year trial that follows the public rules of the XPRIZE Healthspan finals. It is marked as made up, scored on paper and never ranked. Panel sizes that the rules do not give are our assumptions.
15. **One comparison fewer than groups (22 December 2026).** An audit of the engine and the cards found five problems. All five were real. (a) Trials that gave a second treatment only on top of the first earned credit for an interaction they cannot see. (b) Giving the control group a name raised a two-group trial from 1.63 to 2.77 on Intervene. Trials without an untreated group gained from this, and our own ELITE most of all. (c) An assay done in one group was spread over all groups. (d) STEP 2 merged two doses into one treatment, and INTERVAL compared men with women. We found the same dose error in PEARL. (e) The notes of nine cards said that an assay was left out although it was counted. The rule is now the usual one: K groups answer K − 1 comparisons. DIRECT-PLUS went from 3.5 to 3.0 and still leads. ELITE went from 1.8 to 0.9, from fourth to ninth. This reverses the rest of change 3: with 31 people, one uncontrolled group would score 1.1, because it asks an easier question of twice as many people.
16. **Control groups that are too small (22 December 2026).** A follow-up audit of change 15 found four more problems. All four were real. (a) One untreated person beside 10,000 treated people beat a trial of 250 against 250. We had let "what would have happened anyway" shrink together with the treatment effect. It now keeps its full size. We had listed this as a limit and should have fixed it. (b) When an assay was done in one of two equal groups, the score depended on the alphabetical order of the treatment names. Each assay is now read as a trial of the groups that had it. (c) Splitting one trial into men and women raised its score by 45%. The field for separate randomisation is gone, and INTERVAL now names its donation gaps by how much shorter they are. (d) The checks missed names such as "oral placebo", and let a card put more people into an arm than it has. A fifth remark, on the number of people with proteins in STEP 2, did not hold: the paper reports 595 with samples at both visits, across its groups. The order of the first four on Intervene is unchanged. DIRECT-PLUS went from 3.0 to 2.8, PREDICT 1 from 1.2 to 0.7, INTERVAL from 1.0 to 1.1. ELITE stays at 0.9 and moved from ninth to eighth, because PREDICT 1 fell.
17. **Any registered trial, and a place for the rest (22 December 2026).** The website searches ClinicalTrials.gov and drafts a card from the record. Terms of use, privacy, licences, conflicts of interest and the way to become a co-author are written down. No score changed.

18. **An attack on our own benchmark, and many more studies (22 December 2026).** Bruno Balen asked whether a study with years of multi-omics is deeper than ELITE, and said that anyone else could ask the same. So we ran an adversarial stress-test audit, and we looked for the studies an expert would name.

    *Rules.* (a) One person who measured everything daily and switched a treatment on and off beat every trial. How much people differ in their response, and in how their systems move together, is now part of the noise. That person fell from 2.99 to 0.25 on Intervene. (b) Samples taken on one day are one visit. (c) A crossover needs a sample in every period. (d) Two doses of a drug are one treatment, unless the dose is all that differs. (e) A few genetic variants no longer count as a genome. (f) Taking the treatment is not a response to it, so "exposure" left Intervene, which now covers 14 systems. (g) Two assays more than a year apart are not a pair. (h) Personal care that every group gets is not a comparison. (i) The ranges now include doubt about our own readings of the papers.

    *Effect on the studies already ranked.* The largest falls were 1.9 points on Observe (TwinsUK) and 0.9 on Intervene (PREDIMED metabolomics). HPP went from 18.1 to 16.4 and iPOP from 5.6 to 4.8 on Observe. DIRECT-PLUS went from 2.8 to 1.9 and ELITE from 0.9 to 0.7 on Intervene.

    *Depth.* A single depth ranking hid how often measurements were repeated. Depth is now shown for one reading and for at least 3, 6 and 10. In that earlier version ELITE led on one reading. iPOP and S3WP read far more of the body again and again.

    *Cards.* The third round of studies was written down before scoring. How we chose them is on the [search page](SEARCH.md). We also completed older cards. UK Biobank gained its body scans, retinal photographs and antibodies, iPOP its lipids and smartwatches, and COSMOS, DO-HEALTH, VITAL, PREDIMED, STEP 1 and STEP 2 are now scored as whole trials instead of parts of them. The protein panel for the brain in ELITE was filed under immune system and is now split by the maker's own list. These cards changed the leaders: UK Biobank passed HPP on Observe, and the WHI hormone trials, VITAL and the Diabetes Prevention Program passed DIRECT-PLUS on Intervene.

19. **An audit of the constants, the engine and the cards (22 December 2026).** A systematic audit reviewed everything after change 18 and released the result as version 3.1. What we kept:

    *Constants.* (a) The microbiome is now measured on 45 gut genera. The old table held phyla, classes and genera at once, which made it look far too predictable. (b) Fifteen clinical values that are calculated from others were removed, which leaves 32. (c) The three forms of plasma exchange are each compared with sham. Before, they were pooled.

    *Engine.* (a) A handful of markers earns little in a very large system. (b) The link between two assays fades with the time between them. Before, it was complete for a year and then stopped. (c) Two assays with different schedules are matched the same way in both directions. (d) Who responds needs a baseline, and linked responses need visits close in time. (e) Intervene is asked at four follow-up times, so the length of a trial counts. (f) The background without a control group is 2.5 times a full-size effect. Before, small uncontrolled trials could beat randomised ones.

    *Cards.* The two WHI hormone trials were randomised separately and now have a card each. Telomere length moved from epigenome to clinical.

20. **What we took back from version 3.1 (22 December 2026).** We checked version 3.1 the same day and changed four things.

    *A square root on every family score.* It lifted all totals, but it paid most for the first weak answer in a family. A made-up trial with only a phone and 10,000 people scored 19.7 on Whole Human, above every real study (UK Biobank had 17.7). Five safety tests had been loosened to let it pass. The root is gone and the tests are strict again. A score is once more the average share of uncertainty removed.

    *Nine assays had been dropped* from 500FG, VITAL and the WHI trials. They are back, because every reported assay counts. A test now fails if a card loses an assay.

    *The check against real data* compared small studies with a truth that contained the same people. It now uses people the study has not seen, stands next to a trivial formula, and says what it cannot show.

    *The size of a treatment effect.* Cutting negative values to zero for each form of exchange pushed the average up. We now average first. `tau_effect` went from 0.305 to 0.284.

    *Effect.* After this change UK Biobank (19.2), HPP (15.6) and Framingham (15.5) led Observe, and VITAL (2.2), COSMOS (2.1), DPP (2.0) and DIRECT-PLUS (2.0) led Intervene. ELITE was 30th of 73 on Observe (4.8) and 22nd of 47 on Intervene (0.4), and first on depth per person at one visit.

21. **Every question counts the same (22 December 2026).** The body works as one system, but our score did not say so. We gave the three families of a bench the same weight. So the 16 questions about single systems weighed as much as all 120 questions about pairs, and one link counted 7.5 times less than one system. In the middle study 97% of Observe came from single systems. The earlier audit was right to raise this, though the square root (change 20) was the wrong repair.

    *How we chose.* We wrote down eight conditions first. The rule must stay a plain average, follow from one sentence, make links count, keep the phone-only trial below 90% of the best real study, pass every strict test, agree with the check on real people, give a similar order when its settings change, and not lean on change over time, which we could not measure well. Then we compared six alternatives, with ANI's own studies hidden. Counting every question the same met all eight and has nothing to tune.

    *Effect.* The order hardly moved (rank correlation 1.00 on Observe and 0.99 on Intervene), and the same five studies lead each bench. Totals fell by half or more, because links are harder and few studies are built to see them: UK Biobank from 19.2 to 8.7, HPP from 15.6 to 6.7. DIRECT-PLUS (0.90), VITAL (0.84), DPP (0.82) and COSMOS (0.78) lead Intervene, too close to call. All of Us rose from 11th to 6th on Observe. ELITE went from 30th to 31st on Observe (1.2), from 22nd to 18th on Intervene (0.20) and from 34th to 35th on Whole Human. The phone-only trial went from fourth place to level with second on Whole Human.

    *What we tried and left out.* Counting each time scale as a question of its own would let a phone-only trial beat every study. Weights set by how hard each family is depend on an imagined reference study, and the order of the trials changed with it. Leaving change over time out, or giving it half its weight, does not change who leads.

22. **Biological-resolution weighting `log₂(Fᵢ)` and dynamic repeated depth (22 December 2026).** Version 3.3 fixed link dominance, but equal flat weights across all 16 systems left two open flaws: (a) an 8-week phone-only app of 10,000 people with zero blood tests beat every real clinical trial on Intervene (`1.44` vs `0.90`, `+59%`), and a 1-year phone-only app beat UK Biobank by `+71%` on Whole Human (`7.39` vs `4.33`); and (b) the planner recommended ANI's own phone scan as the #1 upgrade for 22 of 47 ranked trials. In addition, counting the static genome at `k ≥ 3` visits let single-visit genomic cohorts tie longitudinal studies at 10+ visits.

    *Rules.* (a) Each body system `i` now carries its parameter-free Shannon bit-depth weight `wᵢ = log₂(reference_features)` (derived directly from `reference.json` with zero tuned parameters of its own; the three trial/timing settings—2.5× background prior, 90-day decay and four follow-up horizons—remain explicit methodological judgements), and each pair `(i, j)` carries weight `wᵢ · wⱼ`. This was introduced specifically after the phone-only app exploit broke equal weights. (b) In `Depth per person`, static traits (genome) count once (`k = 1`) and do not inflate repeated dynamic readings (`k = 3, 6, 10`). (c) `calibration/validate.py` removes arbitrary layer-order bias by averaging across random system subsets over 60 disjoint 50/50 person splits (on the same two datasets that supply the `τ` constants), and adds a matched-cost cross-system linkage/visit benchmark (`n = 5` designs) alongside the overall sweep and simple baseline.

    *Effect.* The phone-only app (`ch-phone`) fell from `1.44` to `0.66` on Intervene (`0.55×` DIRECT-PLUS) and from `3.44` to `1.44` on Whole Human (`0.35×` UK Biobank); even a 1-year full phone-only app stays well below UK Biobank (`0.54×` Observe, `0.71×` Whole Human). The strict phone-only test now enforces `< 0.9×` on Observe, Intervene and Whole Human alike. Zero of the 47 ranked trials now receive the phone scan as their top planner recommendation (whole genome, monthly visits, methylation, factorial+personalised designs and RNA-seq lead instead). On Observe, UK Biobank (`8.34`), Framingham (`6.35`), MESA (`5.29`), HPP (`4.27`) and TEDDY (`4.26`) lead. On Intervene, DIRECT-PLUS (`1.21`) and COSMOS (`0.97`) lead cleanly ahead of DO-HEALTH (`0.65`), VITAL (`0.59`) and DPP (`0.53`). On repeated dynamic depth, S3WP (`24.3%`) leads at 3+ visits and iPOP (`23.6%` at 6+, `12.6%` at 10+) leads at 6+ and 10+ visits. Within-dataset split-half validation achieves `ρ = 1.00` vs. `0.00` for the simple baseline (`5.2×` recovery gain) on the `n = 5` matched linkage/visit designs, and overall `ρ = 0.96` vs. `0.95` on iPOP and `ρ = 0.77` vs. `0.80` on plasma exchange (`0.96` on randomised trials).

23. **Public card cleanup (23 December 2026).** Removed internal per-assay inventory counts from `studies/elite.json` so the card relies strictly on the published preprint cohort completion count (30 of 31 randomised participants, marked as estimates, widening its uncertainty range), removed unreleased internal study cards, and aligned validation and parameter-free wording across the paper, explainer and website. The scoring formula did not change.

Changes 3 and 5 raised ELITE, a study run by the people who built this benchmark. Changes 4, 9, 15, 18, 21 and 22 lowered its raw scores. The rules in every change apply identically to every study.
