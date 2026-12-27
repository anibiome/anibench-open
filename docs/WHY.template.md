# AniBench 4.1.0 in two minutes

A trial measures immune markers at enrollment and physical function six months later. Did they change together? To find out, measure both in the same people at both visits. AniBench shows where a study misses connections like this while there is still time to change the design.

## What a participant contributes

**Width** counts distinct signals per person. Ten copies of one signal still count once. The calculator estimates redundancy from a panel’s measured correlations or a reference panel. A questionnaire composite counts once.

**Depth** counts linked observations over time. In width × depth, a daily sensor earns credit for its own repetitions. A blood test taken only at enrollment counts once.

**Coordination** asks whether the sampling schedule connects the systems. Measuring muscle function and metabolism together on repeated visits lets researchers track how both change. If one changing system has no such link, the coordinated score falls to zero.

## Design a trial

Enter participants, assays and visits in the [calculator](../site/explore.html#plan). Observe estimates the information about states and changes. Intervene adds treatment contrasts. Among {{studies}} ranked examples, {{leader.observe.1}} led Observe and {{leader.intervene.1}} led Intervene.

The planner estimates how much each change adds to Whole Human, the average of the two scores, per $1,000 and per participant-hour. Adjust prices and times for your site. A study can score highly even if its intervention has no effect.

## What the rerun found

Version 4.1.0 publishes fresh [calibration estimates](METHOD.md#prediction-and-calibration) from iPOP and a plasma-exchange trial. The iPOP models used five outer and three inner folds, keeping each person’s visits together. Only training data determined feature selection, ranks and tuning. Only measured targets counted.

At the same visit, five layers helped predict hidden clinical tests. The gain over the training mean was **+19.7% [+16.9, +22.0]** (90% interval). At the next visit, **each marker’s own history beat the whole-layer model**. Whole-layer gains were clinical −11.0%, immune −26.4%, microbiome −16.3%, metabolome −22.4%, proteome −8.5% and transcriptome −1.0%. Negative gains mean more error.

## Intelligence Bench

Can a model predict recovery and the effort it takes? Tests verify the [protocol](../site/explore.html#intelligence), task and answer schemas, forecast lock and grading arithmetic. **Independent entry is open.** No external team has locked in a forecast against a sealed key of unseen human outcomes tracked over time.

ANI funds the benchmark and runs some listed studies. The [paper](../paper/paper.md) gives the full results and the [disclosure](ABOUT.md) lists the interests involved.
