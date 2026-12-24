# AniBench in two minutes

## Why

Clinical trials were built for people to read. One question, a few measurements, one answer. That served medicine well.

A future superintelligence could read a whole body at once. It can only learn from what was measured, in the same person, over time. So human trials need a second standard: how much of human biology does this trial make learnable?

We believe the answer needs a million times more data per person, and then more again. The middle study among our examples reads about 27,000 values from one person. A million times that is 27 billion.

![Values read from one person in every example study.](../paper/figures/readings.svg)

## How it works

The body works as one system, so we ask about it as one. AniBench lists the questions about 16 body systems: each one alone, every pair, at rest, over time and after a treatment. For every question it works out how much of our uncertainty a trial could remove:

**credit = m τ² / (1 + m τ²)**

Here τ is how large the true answer usually is, measured in two public human datasets. The information *m* grows with more people, more visits, steadier measurements, tighter co-timing, longer follow-up and a fair comparison. Each body system carries a parameter-free Shannon bit-depth weight `log₂(reference features)` (introduced after a phone-only app exploit broke flat system weights; three separate trial and timing settings remain explicit methodological judgements), so a 20-item mood survey never outweighs the human proteome or epigenome. Every question counts the same, and most of them ask how two systems work together.

In within-dataset split-half checks on the same two datasets that supply the `τ` constants (iPOP and plasma exchange), the key differentiating test is the matched-cost linkage and repeat-visit check (`n = 5` iPOP designs holding people, systems and features fixed): AniBench tracks cross-system recovery with ρ = 1.00 (5.2× gain) while a simple `systems × log(N) × √features` baseline is blind (ρ = 0.00). Across all sub-designs, AniBench and the simple baseline show similar overall rank correlations (0.96 vs. 0.95 across 30 iPOP designs; 0.77 vs. 0.80 across 19 plasma-exchange trials, and 0.96 for AniBench across randomised trials).

| Score | What it says |
|---|---|
| **Observe** | How well could we see how the systems are organised, fit together and change? |
| **Intervene** | How well could we see what a treatment changes, which systems respond together, and who responds? |
| **Whole Human** | The average of both |
| **Depth per person** | How much of one participant's body is read, once and again, whatever the size of the study |

## What the examples show

We scored 73 published studies as examples, and we show [how we looked for them](SEARCH.md). There are hundreds of thousands of others. Name one that is missing, and you can score it on the website in a few minutes.

- The highest score on Observe is 8.3% (UK Biobank (8.3%)) and on Intervene 1.2% (DIRECT-PLUS (1.2%))—leaving almost 99% of causal whole-body biology still unmapped.
- No ranked study here reads even half of one person's body.
- For 34 of 47 past trials, the highest-leverage single upgrade is adding one missing molecular layer (most often whole-genome sequencing, methylation or whole-blood RNA), and for 13 it is denser longitudinal sampling or a stronger factorial/personalised design.

![Depth per person against number of people.](../paper/figures/gap.svg)

## Design the next one

Take a made-up trial of 100 people for one year, measured as the public rules of the XPRIZE Healthspan finals ask. It is not the plan of any team. What would functional MRI add? And everything else in our tool?

| | By the rules | A quarter scanned | Everyone scanned | All additions |
|---|---:|---:|---:|---:|
| Whole Human | 0.20 | 0.28 | **0.36** | 1.6 |
| Observe | 0.29 | 0.41 | **0.52** | 2.2 |
| Intervene | 0.11 | 0.14 | **0.20** | 0.98 |
| Depth per person | 7.3 | 8.7 | **13.0** | 39.9 |
| Pairs of systems read together | 10 | 15 | **15** | 55 |
| Groups of three | 10 | 20 | **20** | 165 |

Adding functional MRI alone lifts Whole Human from 0.20 to 0.36 (+83% on unrounded scores; +80% from the two-decimal table values), and with all additions the same people score 8.2 times as high. You can ask the same about your trial, before it starts, while the design can still change.

## Use it

1. **Describe your trial.** One line per assay: what you measure, in how many people, on which days. Or search for any trial on ClinicalTrials.gov and complete the draft.
2. **Score it.** Your design stays in your browser.
3. **Share it.** Send the card to the public list, so that others can learn from it.

The filters choose which examples you see: number of people, type of paper and ethics review. One switch adds self-experiments, exploratory pilots and very small studies. No filter changes a score.

## One biohacker, or a thousand

One person who measures more than almost any trial does scores 0.01 on Whole Human. A thousand people doing the same, half of them as controls, would score 1.7. One person can learn a lot about themselves. To learn about others, more people need to do it, with a comparison.

## What it does not say

It scores what a trial could teach, never whether the treatment worked. The 16 systems and their `log₂(F)` resolution weights sit in open files so anyone can inspect or change them. Within-dataset split-half checks on real iPOP and plasma-exchange data (the same two datasets supplying the `τ` constants) test construct validity; testing prospectively whether independent studies with higher scores yielded more replicated discoveries is the decisive next step.

## Who we are

ANI is a public benefit corporation building a model of human biology. We run our own trials and are a finalist in XPRIZE Healthspan. Our trials follow the same rules as all others. ELITE (41.6%) and hPOP (41.4%) read the widest shares of the body once among ranked examples (overlapping within uncertainty), ELITE places number 36 on Observe and 17 on Intervene, and S3WP (24.3%) and iPOP (12.6%) lead repeated dynamic reading. [Our interests](ABOUT.md) are listed in full. We want to start this conversation, and we want your trial to beat ours.

We are inviting scientists who run human studies to shape the next version and publish it with us.

[The paper and the maths](../paper/paper.md) · [Every rule](METHOD.md) · [How to add a study](../CONTRIBUTING.md)
