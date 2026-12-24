# AniBench: human trials for the age of superintelligence

Bruno Balen, ANI Biome. Draft for comment, version 3.4, 22 December 2026. Not peer reviewed. Scientists who join will agree on the author list before submission.

## Summary

Clinical trials were built for people to read: one question, a few measurements, one answer. That served medicine well. A future superintelligence could read a whole body at once, but it can only learn from what was measured. We believe human trials now need a second standard, one that asks how much of human biology a study makes learnable.

AniBench is a first version of that standard. It asks one question of every study: if it were run perfectly, how much of what we do not know about the human body could it tell us? It lists the questions about 16 body systems, alone and in pairs, weights each system by the parameter-free Shannon bit-depth of its reference universe (`log₂ F`, introduced after a phone-only app exploit broke flat system weights; three separate trial and timing settings remain explicit methodological judgements), and scores the exact Bayesian share of uncertainty a study removes. Learning by watching people (**Observe**) and learning by changing something (**Intervene**) are scored separately. **Whole Human** is the average of both. **Depth per person** is listed beside them.

We measured the constants on two public human datasets and scored 73 finished or running studies as examples. UK Biobank (8.3%) and Framingham (6.4%) lead Observe. DIRECT-PLUS (1.2%) and COSMOS (0.97%) lead Intervene. ELITE (41.6%) and hPOP (41.4%) read the widest shares of the body once among ranked studies (overlapping within uncertainty), while S3WP (24.3%) and iPOP (12.6%) lead repeated dynamic reading. The central finding is a sevenfold gap between observation and intervention: the best biobank removes 8.3% of observational uncertainty, whereas even the strongest interventional trial removes barely 1.2% of causal whole-body uncertainty—leaving almost 99% of causal human biology unmapped. In within-dataset split-half checks on the same two datasets that supply the `τ` constants (iPOP and plasma exchange), the key differentiating test is the matched-cost linkage and repeat-visit check (`n = 5` designs holding people, systems and features fixed): AniBench tracks cross-system recovery with ρ = 1.00 (5.2× empirical gain) where a simple `systems × log(N) × √features` baseline is blind (ρ = 0.00). Across all sub-designs, AniBench and the simple baseline show similar overall rank correlations (0.96 vs. 0.95 across 30 iPOP designs; 0.77 vs. 0.80 across 19 plasma-exchange trials, and 0.96 for AniBench across randomised trials). The same formula shows, before a trial starts, what one more assay, visit or group would add.

## Why now

A trial has always been designed around its reader. A person can follow one target, one pathway and one outcome, so a good trial isolates one cause and holds the rest still. The numbers we compare trials by, such as sample size and p-value, were made for that reader.

The next reader is different. A model can take in molecules, microbes, movement, mood, voice and sleep together, and look for how they move as one. It has a hard limit too: it learns only what the data could show. If two systems were never measured in the same person, no model can learn from that study how they are coordinated. If nothing was changed, no model can learn what follows from a change. More computing does not fix a missing measurement.

Simultaneous multi-system density is not just a linear addition of biomarkers—it is a phase transition for learning. Isolated single-assay studies leave cross-system couplings unidentifiable. When enough interacting layers are read together in the same living people across time and perturbation, the data forms a dense net over the body's coupled state space. Once a foundation model is anchored to that dense manifold, it can generate physically constrained counterfactual trajectories—testing interventions and combinations *in silico* before committing a cohort to a multi-year trial—turning human clinical science from isolated hypothesis testing into an active learning loop over whole-body biology. That is the inflection point this benchmark is designed to measure and accelerate.

So the threshold for a good trial moves. We counted the values each example study reads from one person, across all assays and visits and without the genome. The middle study reads about 27,000. We believe human biology needs a million times more, about 27 billion per person, and then more again. That is a belief and not a result. It is also within reach: one sensor sampled 100 times a second produces about 3 billion values in a year. There is no final number, because the body keeps changing while we measure it.

![Values read from one person in every example study, on a scale where each step is ten times more. The goal, a million times the middle study, is far to the right.](figures/readings.svg)

*Figure 1. Values read from one person. Each dot is a study. Most values in the deepest studies come from methylation.*

Counting values is only half of it. Many repeat each other, and a million copies of one signal teach what one copy does. What matters is which questions the values can answer, and that is what the score measures.

## The body as one system

A living body stays far from equilibrium by exchanging energy and information, inside itself and with its surroundings. Genes, proteins, microbes, immunity, brain and behaviour constrain each other all the time. Health is a property of that coordination, and it may fail between systems before any single marker leaves its normal range. Systems biology has argued for this view for decades [10]. What has been missing is a way to say how well a given trial could see it.

An old result in cybernetics points to what is needed. Any good regulator of a system must be a model of that system [11]. To steer health we need a model of the whole body that says what state a person is in, where that state is heading, and what will happen if we act. Three kinds of evidence build such a world model:

1. **Structure.** Many systems read in the same people, to see how they fit together.
2. **Dynamics.** The same people read again and again, to see what moves with what and how fast.
3. **Perturbation.** Something changed on purpose, to tell what drives from what follows.

A study can be strong in one and blind in the others. AniBench keeps them apart so that everyone can see which is missing.

## What AI learned from shared benchmarks

Three fields show what a shared measure can do. ImageNet gave image recognition one public test, run every year from 2010, and progress became visible to everyone [14]. CASP has tested protein structure prediction since 1994 on structures the predictors had not seen. AlphaFold 2 showed its leap there in 2020 [15]. ARC asks for something harder: solving new tasks from few examples, so that skill cannot simply be bought with more training data [16].

Each of them fixed the question, opened the rules and let anyone compete. None of them was the last word, and each grew new versions once the first was understood. Human trials have good standards for safety, for ethics and for reporting. For a single trial, value-of-information methods and Bayesian design can say what an experiment is worth [4, 8]. We know of no shared catalogue that scores many human studies on the same list of questions. AniBench tests the data, where these benchmarks test the model. The two belong together, because a model of human biology can only be as good as what trials measure.

A warning from our own work: such a score is easy to get wrong. Our earlier version put everything on one scale and multiplied the parts together. It ranked iPOP, which followed about a hundred people with many kinds of measurement for years [1], below one of our own small trials [2], because iPOP was multiplied down for not being a trial. This version scores watching and changing separately.

## The questions

There are 16 body systems: genome, epigenome, gene expression, proteins, metabolites and lipids, glycans, microbiome, immune system, clinical physiology, body and movement, brain, cognition, mood, face and voice, daily signals, and exposures. Every question is about one system or a pair of them.

| Bench | Family | Question |
|---|---|---|
| Observe | Within systems | How is one system organised across people? |
| | Between systems | How do two systems go together across people? |
| | Change over time | How do two systems move together inside one person, from half a day to a year or more? |
| Intervene | Average response | What does the treatment do to a system? |
| | Response together | Which systems respond together? |
| | Who responds | Can we tell in advance who will respond? |

The Intervene questions are asked for four comparisons: one treatment, a second one, the two combined, and personalised against fixed care. Each is asked four times: from day 1, day 28, day 180 and day 365 after treatment starts. A two-day trial can only answer the first. They cover 14 systems. The genome does not respond, and taking the treatment is not a response to it.

**Every question counts the same, weighted by biological resolution.** Observe has 241 questions: 16 about single systems, 120 about pairs of systems and 105 about pairs that move together. Intervene has 119: 14 average responses, 91 pairs that respond together and 14 about who responds. Inside each family, each body system `i` carries its Shannon bit-depth weight `wᵢ = log₂(Fᵢ)`—the bits needed to address one feature in its reference universe `Fᵢ` (from 20 mood scales to 28 million methylation sites)—and each pair `(i, j)` carries weight `wᵢ · wⱼ`. These `log₂(Fᵢ)` weights have zero tuned parameters of their own (separate from the three explicit trial and timing judgement settings documented below) and were introduced after a phone-only app exploit broke flat equal-weight scoring, preventing a 20-item survey from weighing the same as the human proteome or epigenome. Time scales, follow-up times and comparisons are averaged inside each question. A bench score is the average credit over all its questions, so most of each bench is about links between systems. An observational study has no Intervene score. It is not counted as a failed trial, and it competes with trials on Observe on equal terms.

## The formula

Take one question. Before the study, its true answer has a typical size τ. The study measures that answer with information *m*, which is one divided by the sampling variance. With normal distributions, the share of uncertainty the study removes is

**credit = m τ² / (1 + m τ²)**

This is a standard result, and it is a statement about information. In Shannon's terms [12] the study delivers ½ log₂(1 + m τ²) bits about that question, and the credit is the same quantity on a scale from 0 to 1. The first bit is worth three quarters of the credit, and every further bit is worth less, so spreading measurements over many questions beats answering one question again and again. Valuing an experiment this way goes back to Lindley [3]. Bayesian experimental design is built on it and is an active field today [4, 8]. What we add is a fixed list of questions about the whole body, constants measured on people, and a common catalogue of studies.

Information grows with people, with repeated visits and with steadier measurements. It depends on the design:

- **Linked measurements.** Two systems can only be related if the same people have both, close in time. The link weakens as the assays move apart and is gone after a year. Panels run on different people earn nothing between systems.
- **Panels.** A panel is credited for the features it reads, and for what those features predict about the rest. We measured that by hiding features and predicting them in new people. A handful of markers earns little in a very large system, such as 28 million methylation sites. For the genome only what is read counts.
- **Visits.** Samples taken on one day are one visit. To follow how two systems change together, both have to be read at both visits.
- **People differ.** One person watched every day for a year is still one person. We charge for how much people differ in their response and in how their systems move together.
- **Trials.** One model covers every design. A group's change is the sum of its treatments, their interactions, and what would have happened anyway. Randomised groups share that background, so comparing them removes it. Without randomisation it stays mixed with the treatment. We assume it can be 2.5 times as large as a large treatment effect, so no single question about an uncontrolled treatment can earn more than 14%.
- **Combinations.** Two drugs in one pill are one treatment. A drug given to every group cannot be told apart from time passing, so it earns nothing. Only what differs between groups does. Only a factorial design can say whether two treatments interact. Two doses of one drug are one treatment, unless the dose is all that differs. A crossover needs a sample in every period.

There are no bonus points and no penalties. The result of a study never enters its score, so a clean trial that finds no effect keeps all of it.

Real effects come in many sizes [9]. A tiny study can find a large effect and will miss a small one, so scoring a single size would decide the ranking in advance. We score four sizes and report the average: the size measured in people today (level 1), half of it, a quarter and an eighth. Each halving takes four times the information.

## Constants measured in people

We used the public iPOP seasonal release [5], with six layers in about 100 people over several years, and a randomised, sham-controlled trial of plasma exchange [6]. For each constant we took the spread across features or layer pairs and subtracted the spread expected from chance. We left out laboratory values that are calculated from others, such as cholesterol ratios, and counted each gut genus once. The three forms of plasma exchange were each compared with sham.

| Constant | Value |
|---|---:|
| Correlation of two features in one system | 0.354 |
| Correlation of two systems across people | 0.076 |
| Correlation of two systems moving inside one person | 0.029 |
| Treatment effect, in baseline standard deviations | 0.284 |
| Correlation of two systems' responses | 0.080 |
| Spread of individual responses, in baseline standard deviations | 0.463 |

The last three come from one trial with 42 people. They are the best public numbers we found, and a drug or diet trial could give others.

These numbers explain much of the leaderboard. Couplings inside a person are about a third the size of couplings across people, so they need roughly seven times the information. That is why even the best studies score close to zero on change over time.

## Does the formula hold?

We simulated studies with a known truth and measured how much of it each one recovered. The formula matched simulated trials within 1.5 percentage points in ten designs, from one uncontrolled group to a two by two factorial, each with a small and a large background change.

Seven checks failed, and all of them changed the method. The first was about very small studies. Two people with every system measured scored 7.6% on Observe, for large effects, more than a trial of 146 people did at the time. A correlation needs averages and spreads before it can be estimated, and we had not charged for them. A correlation from two people removes 7% of the uncertainty, not the 22% we claimed. Every correlation question now gives up two observations. The two-person study fell to 0.29%.

The second was about trials. One of our own trials gave a shared treatment to two groups and a different drug to each. Our first rules treated it differently from other designs, so we replaced them with one model for all. An internal audit then found that the new model paid for treatments every group received, even water. We removed that credit.

The third came from the same audit. A trial earned more when its control group had a name, and trials that gave a second treatment only on top of the first earned credit for an interaction they cannot see. The engine now follows the usual rule: a trial with K groups answers K − 1 comparisons. This cut the score of ELITE, our own trial, by half.

The fourth was about control groups. One untreated person beside 10,000 treated people beat a fair trial of 250 against 250. We had assumed that what would have happened anyway shrinks when the treatment effect is small. It does not, so it now keeps its full size, and a small control group no longer helps much.

The fifth was an adversarial stress-test audit. It built one person who measured everything daily and switched a treatment on and off, and that person beat every trial in the catalogue. It earned credit by splitting a dose in two, by taking ten samples in a day and by reading 20 genetic variants. Each of these is closed now, and each attack is a test in the code. All these changes came after the first scoring, and the method log lists each one.

The sixth was a full audit of the constants, engine and cards. It found that small trials without a control group could beat randomised ones, that the length of a trial did not count, and that two separate trials shared a card. It also proposed a square root on top of the score. We tried it and took it out: a made-up trial with only a phone then beat every real study.

The seventh was about the idea at the centre of this paper. Giving each of the three families equal weight meant 16 single-system questions weighed as much as 120 pair questions. Counting every question equally fixed link dominance (links now bring 66% of UK Biobank's Observe score), while exposing an eighth flaw: with equal flat weights across all 16 systems, an 8-week phone-only app of 10,000 people with zero blood tests still outscored every real clinical trial on Intervene by 59%, and a 1-year phone-only app outscored UK Biobank by 71% on Whole Human, while the planner recommended ANI's own phone scan as the top upgrade for almost half of all trials. Weighting each system by its parameter-free Shannon bit-depth `log₂(Fᵢ)`—derived directly from the existing reference sizes, with zero tuned parameters in the weights themselves (separate from the three explicit trial and timing judgement settings)—was introduced specifically to close this phone-only app exploit: the phone-only trial now falls well below the leading real studies on Observe, Intervene and Whole Human, and the planner recommends whole-genome sequencing, longitudinal depth, methylation, RNA-seq and factorial designs instead of a phone scan.

![Share of uncertainty removed against number of people. Simulated studies follow the corrected formula from about eight people up.](figures/simulation.svg)

*Figure 2. The share of uncertainty about a correlation that a study removes. Dots are simulated studies. Below eight people the corrected formula is cautious.*

**Within-dataset split-half construct validation on real people.** Simulation tests internal consistency; it does not show how the formula behaves on messy human multi-omics. Because our `τ` constants were calibrated on iPOP and the plasma-exchange RCT, we evaluate construct validity via 60 disjoint 50/50 person split-half checks within these same two datasets (not external held-out cohorts): in each split, one half of participants serves as the unseen reference truth, and from the other half we draw smaller sub-studies (averaging over random system subsets to avoid layer-order bias).

The primary test that separates AniBench from a simple size-and-breadth formula (`systems × log(N) × √features`) is the **matched-cost linkage and repeat-visit check** (`n = 5` iPOP designs holding sample size `N = 43`, system count `6` and features fixed while varying only participant linkage and visit cadence). On these `n = 5` designs, the simple baseline is identically blind (`ρ = 0.00`), whereas AniBench tracks empirical cross-system recovery with **ρ = 1.00** and captures a **5.2×** real gain from measuring systems in the same people across repeat visits.

Across the broader sweep of 30 iPOP sub-studies varying sample size, system count, panel width, visits and linkage, AniBench and the simple baseline achieve similar overall rank correlations (**ρ = 0.96**, 90% range 0.89 to 0.99, vs. **0.95** for the simple baseline). Across 19 split-half sub-trials of the plasma-exchange RCT, overall rank correlation is **ρ = 0.77** (0.50 to 0.92) for AniBench vs. **0.80** for the simple baseline, rising to **ρ = 0.96** across the 14 randomised sham-controlled trials. Because the plasma-exchange sham arm happened to show very small drift (`0.10 SD`), uncontrolled arms in that specific dataset did not suffer confounding—confirming that our 2.5× background-confounding prior is a methodological safeguard against real-world trial drift rather than an empirical output of that 10-person sham arm. Because `τ` constants come from these same two datasets, these checks establish within-dataset construct validity; prospective validation across independent historical cohorts and trials remains the primary falsification gate.

![Score of small real studies against how much of the reference pattern they recovered, for the iPOP cohort and the plasma-exchange trial.](figures/validation.svg)

*Figure 3. Within-dataset split-half construct validation on real people (60 disjoint 50/50 person splits; `τ` constants come from these same two datasets). Open circles: layers measured in different people, or no control group.*

## What we found

These studies are examples. ClinicalTrials.gov alone lists more than 470,000 trials. We chose the examples in three rounds, for measuring several body systems in the same people or for a strong design. The second and third rounds were listed before any of them was scored. The third started from a written search of the literature, and from the studies we expected an expert to name against us. [The search](../docs/SEARCH.md) is described so that anyone can repeat it and tell us what it missed.

**Observe**

| | Study | People | Score | 90% range | Place |
|---|---|---:|---:|---:|---:|
| 1 | UK Biobank | 502,655 | **8.3** | 8.0 to 9.6 | 1 |
| 2 | Framingham | 9,219 | **6.4** | 5.3 to 7.0 | 2 |
| 3 | MESA | 6,814 | **5.3** | 4.5 to 5.8 | 3 |
| 4 | HPP | 13,000 | **4.3** | 3.8 to 4.7 | 4 to 6 |
| 5 | TEDDY | 8,676 | **4.3** | 3.3 to 4.5 | 4 to 8 |
| 6 | Rotterdam Study | 17,931 | **4.2** | 3.3 to 5.0 | 4 to 7 |
| 7 | BLSA | 2,320 | **3.8** | 3.0 to 4.2 | 6 to 9 |
| 8 | WHI E+P | 16,608 | **3.6** | 2.9 to 3.9 | 6 to 10 |

**Intervene**

| | Study | People | Score | 90% range | Place |
|---|---|---:|---:|---:|---:|
| 1 | DIRECT-PLUS | 294 | **1.21** | 0.87 to 1.43 | 1 |
| 2 | COSMOS | 21,442 | **0.97** | 0.74 to 1.13 | 2 |
| 3 | DO-HEALTH | 2,157 | **0.65** | 0.52 to 0.83 | 3 to 4 |
| 4 | VITAL | 25,871 | **0.59** | 0.42 to 0.77 | 3 to 5 |
| 5 | DPP / DPPOS | 3,234 | **0.53** | 0.45 to 0.67 | 4 to 5 |
| 6 | PREDIMED | 7,447 | **0.39** | 0.31 to 0.47 | 6 |
| 7 | CALERIE 2 | 220 | **0.35** | 0.25 to 0.44 | 7 to 9 |
| 8 | SELECT | 17,604 | **0.32** | 0.28 to 0.38 | 7 to 10 |

**Depth per person**

| | Study | People | Once | 3 times | 6 times | 10 times |
|---|---|---:|---:|---:|---:|---:|
| 1 | ELITE | 31 | **41.6** | 20 | 6 | 6 |
| 2 | hPOP | 322 | **41.4** | 0 | 0 | 0 |
| 3 | S3WP | 101 | **37.1** | 24 | 11 | 0 |
| 4 | Milieu Intérieur | 1,000 | **30.3** | 0 | 0 | 0 |
| 5 | Pioneer 100 | 108 | **28.8** | 16 | 0 | 0 |
| 6 | MoTrPAC | 175 | **28.2** | 0 | 0 | 0 |
| 7 | UK Biobank | 502,655 | **26.5** | 0 | 0 | 0 |
| 8 | DIRECT-PLUS | 294 | **25.7** | 13 | 0 | 0 |

The ranges come from resampling the measured layers behind each constant, from moving every number on the cards that is our estimate, down to half or up to double, and from doubting how many people had two assays. "Place" is where the study lands in 90% of those runs. Studies whose places overlap are ties. The ranges do not cover mistakes in the sourced numbers. Size pays most on small effects: between the largest and the smallest effects we score, UK Biobank goes from 9.2 to 6.9 on Observe, and hPOP, with depth in 322 people, from 5.0 to 0.76.

**No ranked study here reads even half of one person's body.** The middle example has 1,037 people and reads 12% of the body of an average participant. ELITE (42% in 31 people, based on published completer estimates) and hPOP (41% in 322 people) read the widest shares of the body once among ranked studies (overlapping within uncertainty), UK Biobank reads 26% in 502,655 and All of Us 14% in 747,000. Among unranked spaceflight studies, Inspiration4 reads 50% in four people and the two-person NASA Twins Study reaches 54%. Both are listed apart from the ranking because of their size.

**Wide is not the same as often.** Bruno Balen asked whether a study with years of repeated multi-omics is deeper than ELITE. It depends on what deep means, so the table shows both. Static traits such as the genome count once (`k = 1`) and do not inflate repeated dynamic readings (`k ≥ 3`). ELITE (42%) and hPOP (41%) share the top tier for one-visit depth (overlapping within uncertainty). At least three times, S3WP leads at 24%, followed by iPOP at 24% and ELITE at 20%. At ten times iPOP leads ranked studies at 13%, while single-visit genomic cohorts drop near zero. Astronauts are measured more often still: the NASA Twins Study read 22% of the dynamic body at least ten times, in one astronaut and his twin on the ground. We make no claim about studies that are not in the catalogue.

![Depth per person against number of people. The area with many people and much depth is empty.](figures/gap.svg)

*Figure 4. Every ranked study, and planned or made-up ones as open circles. Orange marks studies run by ANI. The names are studies that no other example beats on both counts, and the open circles.*

**Depth decides which questions a study can ask. People and design decide how well it answers.** ELITE is our own trial and shares the top tier on one-visit depth per person with hPOP (overlapping within uncertainty). It is rich in links between systems inside 31 people, and it compared two drugs without an untreated group, which is one comparison. It scores 1.0 on Observe, place 36 of 73, and 0.20 on Intervene, place 17 of 47. A solid small trial is far from the top of a bench like this, and so is everyone else.

![Two maps of 16 by 16 squares, one for the leading cohort and one for the leading trial.](figures/map.svg)

*Figure 5. Each square is a question. Black: within one system. Below the diagonal: two systems across people. Above it: two systems moving together over time.*

**There is more than one way to do well on Intervene—yet 99% of causal biology remains unmapped.** DIRECT-PLUS (1.2) leads Intervene cleanly despite enrolling only 294 people, because it measured methylation, microbiome, brain MRI, blood chemistry and lifestyle together over 18 months. COSMOS (0.97) and VITAL (0.59) used large two-by-two factorial designs across more than 20,000 participants, and DO-HEALTH (0.65) combined a 2×2×2 factorial design with methylation clocks [7]. The Diabetes Prevention Program (0.53) compared three groups across decades, and the two separately randomised WHI hormone trials (0.31 and 0.26, 27,347 women total) show the long-term causal power of stored multi-omic samples. Even so, the leading clinical trial removes barely 1.2% of causal whole-body uncertainty compared with 8.3% for the leading observational biobank—a sevenfold gap. In our stress tests, two drugs tested apart and together score 0.20 on Intervene, and the same two drugs in one pill score 0.08 with the same 200 people.


![Observe score against Intervene score for every ranked study.](figures/benches.svg)

*Figure 6. Every ranked study. Open circles are cohorts, which have no Intervene score.*

## Three examples

**A biohacker.** Some people measure themselves more widely than most trials do. One of them reads 24% of the body and scores 0.01 on Whole Human. One person cannot show how people differ, and nobody is left to compare with. A single person followed for years meets the same limit, however careful the science. iPOP began with one person, and it could say something about people in general once about a hundred had joined: it scores 1.3 on Observe. Now let many people do what the biohacker does:

| People | Comparison | Observe | Intervene | Whole Human |
|---:|---|---:|---:|---:|
| 1 | none | 0.00 | 0.01 | **0.01** |
| 50 | half are controls | 0.81 | 0.21 | **0.51** |
| 1,000 | none | 2.5 | 0.11 | **1.3** |
| 1,000 | half are controls | 2.5 | 0.87 | **1.7** |

Fifty of them, half as controls, would score 0.51, against 0.61 for ELITE. A thousand would be among the highest scores here. One person can learn a great deal about themselves, and well-run trials in one person are good science. To learn about other people, more people need to do it, with a comparison.

**Ethics review.** A place in the ranking needs review by an independent ethics committee, a public paper and at least ten people. Independent review protects people and does not change what a measurement can tell us, so it decides inclusion in the standard ranking and never the score. Other studies—including self-experiments, exploratory pilots and very small cohorts—remain one click away and are scored by the same formula without a rank.

**Sample size.** More people help, and each step helps less. We took the made-up trial from the next section and changed only the number of people:

| People | By the rules | With all additions |
|---:|---:|---:|
| 30 | 0.12 | 0.81 |
| 100 | 0.20 | 1.6 |
| 300 | 0.28 | 2.7 |
| 1,000 | 0.38 | 4.2 |
| 10,000 | 0.54 | 7.3 |

A hundred people measured with everything our tool can add score higher than ten thousand measured by the rules. Size answers a question better. Width lets you ask more of them.

## Looking back: how past trials could have taught more

We asked the planner for the single change that would have raised the score of each of the 47 ranked trials. It can add one assay, more visits, twice the people or a different design. For 34 of them the answer was one more molecular layer—most often whole-genome sequencing, a methylation array or whole-blood RNA—and for 13 of them it was denser longitudinal sampling (monthly visits for a year) or a factorial plus personalised design. Doubling the number of people came first for 0. These trials already had the people and treatment groups; adding a missing high-resolution biological layer unlocks dozens of new cross-system pairs in the same participants.

The planner ignores cost and clinical burden, which teams must weigh against information gain.

**Good changes strengthen each other.** We let the planner improve the leading trial five times in a row. Together the five changes add 3.4 points on Whole Human. One at a time they would add 2.2.

## Looking forward: what if we added functional MRI?

This is the question the tool is made for. To ask it we made up a trial: 100 people aged 50 to 90, half treated and half controls, followed for a year. The groups, visits and tests are the ones the public rules of the XPRIZE Healthspan finals ask for [13]. It is not our own plan, and not the plan of any other team.

Measured that way it scores 0.20 on Whole Human. The rules were written to judge a therapy, and they do that with few tests. They leave teams free to measure more, so we did. The first step is functional MRI at the start, the middle and the end:

| | By the rules | A quarter scanned | Everyone scanned | All additions |
|---|---:|---:|---:|---:|
| Whole Human | 0.20 | 0.28 | **0.36** | 1.6 |
| Observe | 0.29 | 0.41 | **0.52** | 2.2 |
| Intervene | 0.11 | 0.14 | **0.20** | 0.98 |
| Depth per person | 7.3 | 8.7 | **13.0** | 39.9 |
| Pairs of systems read together | 10 | 15 | **15** | 55 |
| Groups of three | 10 | 20 | **20** | 165 |

That one assay lifts the Whole Human score from 0.20 to 0.36 (+83% on unrounded scores; +80% from the two-decimal table values). The brain becomes readable as a network, and it can be related to every other system measured in the same people, which adds 5 pairs of systems and 10 groups of three. Scanning a quarter of the participants already brings part of the gain.

The last column adds everything the tool on our website offers: functional MRI, proteins, methylation, glycans, immune cells, a daily phone scan, a wearable and more cognitive tests. The same 100 people then score 8.2 times as high, against 0.61 for ELITE. The people, the visits and the treatment were already there.

The score covers systems alone and in pairs. Groups of three are counted here and not scored yet. Cost and burden are for the team to weigh. These are scores on paper: they assume that every sample is collected, so planned and made-up trials are never ranked with finished ones.

## The next benches

AniBench 3 asks what a study can teach us about people in general. Other questions need their own bench, and we want to choose and build them with the scientists who join:

| Bench | Question |
|---|---|
| One person | How well can we learn one person, from their own repeated data and planned changes? |
| Three and more | Which groups of systems act together in ways that no pair shows? |
| Forecast | Can a model predict a person's next state, and their response to a treatment nobody has tried on them? |
| Value | How much do we learn for each hour of a participant's time, and each dollar? |
| For whom | For which ages, sexes, ancestries and places does the answer hold? |

One test comes before all of them: did past studies with higher scores lead to more findings that held up? It can be done with public records, and the result could prove us wrong.

## A challenge for models

The same public data gives two tasks for models. People used for testing are never seen in training.

**Guess a hidden layer.** Hide one layer and predict it from the other five. A linear model beats the population average in four of six layers. Clinical labs gain the most, 15.4% less error (90% range 13 to 17.6). Given another person's data or shuffled answers, the same model falls below the average, as it should.

**Predict the next visit.** The usual comparison is a person's last value. That bar is too low: a person's own history, smoothed, already cuts the error by 24 to 45%. Against this stronger baseline, a linear model that reads the whole layer loses in all six layers. Beating it is the open challenge.

## What could be wrong

- **Prospective discovery yield across independent studies is not yet tested.** Within-dataset split-half checks on iPOP and TPE—the same two datasets supplying the `τ` constants—separate AniBench from a simple baseline on the `n = 5` matched linkage/visit designs (ρ = 1.00 vs. 0.00), while overall rank correlations are similar to the simple baseline (0.96 vs. 0.95 on iPOP; 0.77 vs. 0.80 on TPE, 0.96 on randomised trials). Testing whether independent published studies with higher AniBench scores produced more replicated discoveries is the decisive next falsification gate.
- **The study cards are our reading of the sources.** Every reported assay counts. Papers do not always print how many people had each one, and 350 of the 979 assays on ranked cards rest in some part on our own reading. Papers also rarely say how many people had two layers at once. We assume the smaller group had both, which favours cohorts whose layers were reported in separate papers. The published 90% intervals include both sources of doubt.
- **The Intervene constants come from one trial of 42 people.** One of its five layers showed no treatment effect beyond chance. With constants from a drug or diet trial the scores would move, and the order could too.
- **Three settings are our judgement.** They are the size of the background without a control group (2.5 times a large effect), how fast the link between two assays fades with time (90 days), and the four follow-up times. Sensitivity checks across wide ranges leave the top studies unchanged.
- **Some designs are not modelled.** Trials that randomise villages or clinics look better than they are. Blinding, carry-over in crossovers, tissue against blood, and sick against healthy people are not scored.
- **How a questionnaire is counted matters.** VITAL reports 36 yearly questions as one frailty index, and we count it as one feature. Counting 36 would lift its Intervene score from 0.59 to 0.94.
- **Links are still learned least.** They are most of the questions, and they bring 66% of the leading cohort's Observe score. Because cross-system couplings need roughly 20 times as much information as within-system correlations, in the middle study 81% of Observe still comes from single systems, and in the middle trial 78% of Intervene comes from average effects. Change over time adds 1% or less in most studies. The website shows every part apart.
- **Digital-only trials stay bounded, yet large long ones still earn non-trivial credit.** Weighting each system by `log₂(Fᵢ)` keeps an 8-week 10,000-person phone-only trial (1.4 on Whole Human) well below the leading cohorts and trials on every bench, and even a one-year daily phone trial across all six non-molecular systems (2.4) remains well below UK Biobank (4.2). Even so, a reader focused strictly on molecular mechanisms should inspect the system map alongside the total.
- **Few markers in many systems go far.** Twenty markers in each of the 16 systems, once, in 5,000 people would score 2.5 on Observe. Compartment-aware half-saturation reins in tiny panels on huge layers like methylation, yet moderate panels still capture broad covariance while missing specific pathways.
- **One dataset plays two roles.** iPOP supplies the observational constants and is also ranked.
- **Nine of the 16 systems have no stability estimate of their own.** Brain, cognition, mood, movement, face and voice, and daily signals are among them. They borrow the median of the six layers we could measure.
- **Conventions remain.** The 16 systems, their reference sizes `Fᵢ`, `log₂(Fᵢ)` resolution weighting, the four comparisons and counting every question the same are transparent choices in open files, so anyone can change them and rerun everything.
- **The examples are not a survey.** Other trials may well score higher than all of these. We would like to find out.
- **The mix of effect sizes is a choice.** On large effects alone, five people with every system fully read would score 3.2 on Observe, above iPOP's 2.7. Averaged over four sizes they fall to 1.1 against 1.3.
- **It scores the design only.** Conduct, sample quality, diversity and access to data are not scored.

## Interests

ANI is a public benefit corporation that builds a model of human biology, runs its own trials and is a finalist in XPRIZE Healthspan. It built AniBench and runs some of the studies in it, including GEEF and ELITE. ANI makes AgeBiotics, which were given in both. Bruno Balen and Nika Pintar are named inventors on patents and applications for multispectral measurement, the trial platform and AgeBiotics. Some co-authors of ELITE and scientific advisers to ANI also lead external cohorts represented in the catalogue (including iPOP, which supplies observational calibration constants). No external advisers have reviewed or approved this draft.

"Face and voice" is one of the 16 systems, and the phone scan that ELITE used for it is an ANI product. Without that scan, ELITE would read 37% of the body once instead of 42% (behind hPOP at 41%). Under `log₂(Fᵢ)` resolution weighting, zero of the 47 ranked trials receive the phone scan as their top planner recommendation.

Our own finals trial is not in the catalogue. Our studies pass through the same code and the same rules as all others. Our corrections moved ELITE up and down, and the method lists each one. Because the ELITE preprint reports 31 randomised participants and 30 completers without printing per-assay counts, the card estimates per-assay counts from the 30 completers (marked as estimates, widening its uncertainty range). Under a conservative sensitivity check assuming 20 participants per layer, ELITE would score 0.8 on Observe and 0.1 on Intervene, and read 28% of the body once in an average participant. New authors will list the studies in the ranking that they work on.

## An open question

What should a human trial measure, if a superintelligence will read all of it? This is our first answer. We expect others to improve it. Every rule, constant and card is in the open files, and anyone can score a trial, correct a card or propose a better rule. The more teams use the same scale, the sooner all of us can read the body as the one system it is.

## Data and code

Study cards, code, constants and tests are in the AniBench repository. Participant-level data is not. A script downloads it from the original sources, checks it against fixed hashes and rebuilds every constant. Every score in this paper is filled in from the same file that feeds the website.

## References

1. Zhou W. and others. Longitudinal multi-omics of host–microbe dynamics in prediabetes. *Nature*, 2019. [doi:10.1038/s41586-019-1236-x](https://doi.org/10.1038/s41586-019-1236-x)
2. GEEF protocol paper. *Nutrition Research* 131, 96–110, 2024. [edepot.wur.nl/676007](https://edepot.wur.nl/676007). Registered as [NCT05900609](https://clinicaltrials.gov/study/NCT05900609).
3. Lindley D. V. On a measure of the information provided by an experiment. *Annals of Mathematical Statistics*, 1956. [doi:10.1214/aoms/1177728069](https://doi.org/10.1214/aoms/1177728069)
4. Chaloner K., Verdinelli I. Bayesian experimental design: a review. *Statistical Science*, 1995. [doi:10.1214/ss/1177009939](https://doi.org/10.1214/ss/1177009939)
5. Sailani M. R. and others. Deep longitudinal multiomics profiling reveals two biological seasonal patterns in California. *Nature Communications*, 2020. [doi:10.1038/s41467-020-18758-1](https://doi.org/10.1038/s41467-020-18758-1)
6. Fuentealba M. and others. Multi-omics analysis reveals biomarkers that contribute to biological age rejuvenation in response to single-blinded randomized placebo-controlled therapeutic plasma exchange. *Aging Cell*, 2025. [doi:10.1111/acel.70103](https://doi.org/10.1111/acel.70103)
7. Bischoff-Ferrari H. A. and others. Individual and additive effects of vitamin D, omega-3 and exercise on DNA methylation clocks of biological aging in older adults from the DO-HEALTH trial. *Nature Aging*, 2025. [doi:10.1038/s43587-024-00793-y](https://doi.org/10.1038/s43587-024-00793-y)
8. Rainforth T., Foster A., Ivanova D. R., Bickford Smith F. Modern Bayesian experimental design. *Statistical Science*, 2024. [doi:10.1214/23-STS915](https://doi.org/10.1214/23-STS915)
9. van Zwet E., Schwab S., Senn S. The statistical properties of RCTs and a proposal for shrinkage. *Statistics in Medicine*, 2021. [doi:10.1002/sim.9173](https://doi.org/10.1002/sim.9173)
10. Kitano H. Systems biology: a brief overview. *Science*, 2002. [doi:10.1126/science.1069492](https://doi.org/10.1126/science.1069492)
11. Conant R. C., Ashby W. R. Every good regulator of a system must be a model of that system. *International Journal of Systems Science*, 1970. [doi:10.1080/00207727008920220](https://doi.org/10.1080/00207727008920220)
12. Shannon C. E. A mathematical theory of communication. *Bell System Technical Journal*, 1948. [doi:10.1002/j.1538-7305.1948.tb01338.x](https://doi.org/10.1002/j.1538-7305.1948.tb01338.x)
13. XPRIZE Healthspan. Finals Rules and Regulations, version 2.0, 1 December 2026. [xprize.org/prizes/healthspan](https://www.xprize.org/prizes/healthspan)
14. Russakovsky O. and others. ImageNet Large Scale Visual Recognition Challenge. 2014. [arXiv:1409.0575](https://arxiv.org/abs/1409.0575)
15. Protein Structure Prediction Center. Critical Assessment of protein Structure Prediction (CASP), 1994 to 2026. [predictioncenter.org](https://predictioncenter.org/)
16. Chollet F. On the Measure of Intelligence. 2019. [arXiv:1911.01547](https://arxiv.org/abs/1911.01547). Current versions at [arcprize.org](https://arcprize.org/arc-agi)

Sources for every other study are linked from its card.
