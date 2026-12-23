# How we look for studies

AniBench holds examples, not every study. ClinicalTrials.gov alone lists more than 470,000 trials. So we never say that a study is the deepest or the best in the world. We say where it stands among the studies we have read, and we show here how we chose them.

## Did we miss one?

You do not have to wait for us. [Search the trial](../site/explore.html#plan) on the website, complete the draft and see its score next to the others. It takes one line per assay.

Then send the card with its source to [info@ani.ai](mailto:info@ani.ai), or open a [pull request](../CONTRIBUTING.md). We add every published human study that measured at least three body systems in the same people, whatever its score and whoever ran it. If it beats a study that leads today, the ranking changes. That is what it is for.

## How the examples were chosen

1. **First round, 21 December 2026.** Studies that the author knew, including studies by ANI.
2. **Second round, 22 December 2026.** Published studies by other teams, known for measuring several body systems in the same people or for a strong design. The list was written before any of them was scored.
3. **Third round, 22 December 2026.** Three lists, also written before scoring:
   - studies an expert would name against us: years of multi-omics, spaceflight, single people followed for years, the largest cohorts and long trials
   - studies found by the search below
   - running trials that plan to measure more than most finished ones

We keep studies that score low. Nothing was removed because of its score.

## The search

We searched Europe PMC on 22 December 2026 with four questions. All of them asked for multi-omics or deep phenotyping in people, in the title or abstract. Mouse and rat studies and reviews were excluded by title.

| Question | Papers |
|---|---:|
| Trials with repeated measurements | 211 |
| Dense sampling of the same people over time | 173 |
| Diet, exercise, fasting, coaching and spaceflight | 325 |
| Drugs, vaccines, supplements and surgery | 178 |
| **Different papers in total** | **734** |

A program then read every abstract and counted which of 14 kinds of measurement it names. Seventeen papers name six or more and also mention repeated visits. We looked at each of them:

- **Scored:** 2000HIV, the Human Phenotype Project, vegan against ketogenic diet, plasma exchange, and interval training in fatty liver disease.
- **Not scored yet:** BHARAT, BARIA, the Bergen brain and gut study, Omouma, COVRES, a mother and infant cohort, a study of surgery, and a study of severe infection.
- **Not a study of its own, or a plan without fixed assays:** three reviews and the CAMPUS protocol.

The search words and the counting rule are in [`scripts/search.py`](../scripts/search.py), so anyone can run them again.

## What this search misses

- Papers that never use a word like "multi-omics" in the abstract. Many large cohorts and drug trials do not, and we added those by name.
- Abstracts that do not list their assays.
- Studies that have not published, and studies in other languages.
- Papers we could not open. Where we only read an abstract, the card says so.

## Well-known studies not scored yet

Generation Scotland, the Nurses' Health Study, the China Kadoorie Biobank, FinnGen, the Estonian Biobank, the Human Connectome Project, the full Lifelines cohort, STEP-HFpEF, TRIIM-X and CANTOS. A study is on this list because we have not read it, not because of what it would score.
