# AniBench in two minutes

## Why

Clinical trials were built for people to read. One question, a few measurements, one answer. That served medicine well.

A future superintelligence could read a whole body at once. It can only learn from what was measured, in the same person, over time. So human trials need a second standard: how much of human biology does this trial make learnable?

We believe the answer needs a million times more data per person, and then more again. The middle study among our examples reads about {{median.readings}} values from one person. A million times that is {{median.million}}.

![Values read from one person in every example study.](../paper/figures/readings.svg)

## How it works

The body works as one system, so we ask about it as one. AniBench lists the questions about 16 body systems: each one alone, every pair, at rest, over time and after a treatment. For every question it works out how much of our uncertainty a trial could remove:

**credit = m τ² / (1 + m τ²)**

Here τ is how large the true answer usually is, measured in two public human datasets. The information *m* grows with more people, more visits, steadier measurements, tighter co-timing, longer follow-up and a fair comparison. Each body system carries its Shannon bit-depth weight `log₂(reference features)` (zero tuned parameters), so a 20-item mood survey never outweighs the human proteome or epigenome. Every question counts the same, and most of them ask how two systems work together.

In held-out split-half checks on real human data, the score tracks empirical recovery across {{val.obs.n}} iPOP designs (ρ = {{val.obs.rho}}, and ρ = {{val.obs.matched_rho}} with a {{val.obs.linkage_gain}}× gain on matched linkage and repeat-visit designs where trivial formulas are blind) and {{val.int.n}} plasma-exchange trials (ρ = {{val.int.rho}} overall, {{val.int.rct_rho}} across randomised trials).

| Score | What it says |
|---|---|
| **Observe** | How well could we see how the systems are organised, fit together and change? |
| **Intervene** | How well could we see what a treatment changes, which systems respond together, and who responds? |
| **Whole Human** | The average of both |
| **Depth per person** | How much of one participant's body is read, once and again, whatever the size of the study |

## What the examples show

We scored {{studies}} published studies as examples, and we show [how we looked for them](SEARCH.md). There are hundreds of thousands of others. Name one that is missing, and you can score it on the website in a few minutes.

- The highest score on Observe is {{top.observe}}% ({{leader.observe.1}}) and on Intervene {{top.intervene}}% ({{leader.intervene.1}})—leaving almost 99% of causal whole-body biology still unmapped.
- No ranked study here reads even half of one person's body.
- For {{lookback.systems}} of {{trials}} past trials, the highest-leverage single upgrade is adding one missing molecular layer (most often whole-genome sequencing, methylation or whole-blood RNA), and for {{lookback.design}} it is denser longitudinal sampling or a stronger factorial/personalised design.

![Depth per person against number of people.](../paper/figures/gap.svg)

## Design the next one

Take a made-up trial of {{finals-example.n}} people for one year, measured as the public rules of the XPRIZE Healthspan finals ask. It is not the plan of any team. What would functional MRI add? And everything else in our tool?

{{table.design}}

The same people would score {{design.times}} times as high. You can ask the same about your trial, before it starts, while the design can still change.

## Use it

1. **Describe your trial.** One line per assay: what you measure, in how many people, on which days. Or search for any trial on ClinicalTrials.gov and complete the draft.
2. **Score it.** Your design stays in your browser.
3. **Share it.** Send the card to the public list, so that others can learn from it.

The filters choose which examples you see: number of people, type of paper and ethics approval. One switch adds biohacking, meaning self-experiments, pilots and very small studies. No filter changes a score.

## One biohacker, or a thousand

One person who measures more than almost any trial does scores {{johnson.whole}} on Whole Human. A thousand people doing the same, half of them as controls, would score {{whatif.johnson.1000.whole.half}}. One person can learn a lot about themselves. To learn about others, more people need to do it, with a comparison.

## What it does not say

It scores what a trial could teach, never whether the treatment worked. The 16 systems and their `log₂(F)` resolution weights sit in open files so anyone can inspect or change them. Held-out split-half checks verify construct validity on real iPOP and plasma-exchange data; testing prospectively whether independent studies with higher scores yielded more replicated discoveries is the decisive next step.

## Who we are

ANI is a public benefit corporation building a model of human biology. We run our own trials and are a finalist in XPRIZE Healthspan. Our trials follow the same rules as all others. {{leader.person_depth.1}} reads the widest share of the body once among ranked examples, ELITE reads {{elite.depth}}% (widest among interventional trials here, number {{place.elite.observe}} on Observe and {{place.elite.intervene}} on Intervene), and {{leader.repeat3.1}} and {{leader.repeat10.1}} lead repeated dynamic reading. [Our interests](ABOUT.md) are listed in full. We want to start this conversation, and we want your trial to beat ours.

We are inviting scientists who run human studies to shape the next version and publish it with us.

[The paper and the maths](../paper/paper.md) · [Every rule](METHOD.md) · [How to add a study](../CONTRIBUTING.md)
