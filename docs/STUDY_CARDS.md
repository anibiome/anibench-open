# Study cards

A card says what a study measured, in whom, when, and who got which treatment. The score uses nothing else.

```json
{
 "id": "my-trial",
 "name": "My trial",
 "short": "My trial",
 "status": "completed",
 "oversight": "approved",
 "approval": "Name of the committee, 2026-001",
 "publication": "peer-reviewed",
 "organism": "human",
 "n": 120,
 "url": "https://doi.org/...",
 "summary": "One sentence in plain words.",
 "layers": [
  {"system": "proteome", "assay": "Olink Explore", "features": 2900, "n": 110, "days": [0, 56], "evidence": "paper"},
  {"system": "daily", "assay": "Wearable", "features": 20, "n": 95, "days": {"every": 1, "for": 56}, "evidence": "paper"}
 ],
 "design": {"randomised": true, "arms": [{"n": 60, "gives": ["rapamycin"]}, {"n": 60, "gives": []}]}
}
```

| Field | Rule |
|---|---|
| `status` | `completed`, `ongoing`, `planned`, `hypothetical` or `draft`. A running study whose assays are only known from its protocol is `planned` until it reports them |
| `system` | one of the 16 ids in [reference.json](../src/anibench/data/reference.json) |
| `features` | Distinct outputs after quality control. Count one reported composite once. Merge technical replicates |
| `kind` | Use `questionnaire` for a reported questionnaire instrument. Reformatting its items cannot increase credit |
| `analytes` | Optional array of stable, distinct output names. Repeated names count once |
| `eigenvalues` | Optional nonnegative spectrum of the deduplicated correlation matrix. Capped at the distinct output count and reference capacity. Supply its provenance in `source` |
| `linked` | Set to `false` when repeat visits lack participant linkage. Use elapsed days in acquisition order so calendar reversals can be audited |
| `n` in a layer | people with usable data, not people enrolled |
| `days` | days from the start of treatment, or a repeating schedule. Day 0 and earlier count as before treatment. Positive days round up and negative days down for collection counts. Elapsed horizons and co-sampling use exact times. Supply at most 100,001 visits. Put a late scan on its real day: two assays more than a year apart are not read together. A crossover needs a sample in every period |
| `cohort` | only when panels were run on different people. Layers with different labels are never linked |
| `gives` | everything that arm received. Leave it empty for placebo or usual care. Write a dose after the name, as in `rapamycin 5 mg` or `sessions @ weekly`. Two doses of one drug count as one treatment, unless the dose is all that differs between the groups. If men and women were randomised separately to the same options, use the same names for both |
| `arms` in a layer | only when some arms had the assay and others did not. The arms that had it, counted from 1 |
| `adaptive` | `true` on an arm where care is personalised |
| `design` | leave it out if nobody was assigned a treatment |
| `oversight` | `approved` if an independent ethics committee approved the study, `self-run` for self-experiments and internal or exploratory pilots. Needed for finished and running studies |
| `approval` | the committee and, if known, the approval number. Say so if you could not find it. Needed when `oversight` is `approved` |
| `publication` | `peer-reviewed`, `preprint` or `none`. Needed for finished and running studies |

## Where an assay was read

Every reported assay counts, whatever the grade. The grade tells a reader where to look.

| `evidence` | Meaning |
|---|---|
| `paper` | the paper, its supplement or its public data reports the assay |
| `abstract` | the abstract reports it |
| `web` | the people who ran the study state it in public, for example on their website |
| `team` | the study team told us |
| `estimate` | our own reading, still without a source |

If the paper reports the assay but not how many people have it, add `n_source`: `team` or `estimate`. If one assay was read in a different paper from the rest of the card, add `source` with its link. Neither field changes a score.

## From a spreadsheet

Open the [CSV template](../site/template.csv) in the [calculator](../site/explore.html#plan). The required columns are `system`, `features` and `people`. With no treatment arms the largest assay count sets enrollment. Use JSON if enrollment differs. Files stay in your browser.

- Optional `assay` names the panel. `days` defaults to 0. Use `0 28 56`, `daily 56` or `weekly 84`. Durations are days, including baseline and any visit at the endpoint.
- Optional `cohort`, `kind` and `linked` follow the card rules. Separate `analytes` with pipes and `eigenvalues` with spaces.
- For parallel groups include **all four** columns `arm`, `arm_n`, `gives` and `randomised`. Write one row per arm and assay. Repeat the arm label, size and treatments consistently. Separate active treatments with pipes. Leave `gives` empty for control. Use true or false for flags.
- The importer counts each arm once and combines identical panels across arms when the same fraction was measured. Use JSON for more complex designs. Separate arm-specific panels are scored separately.
- Use comma, semicolon or tab delimiters. Quote fields containing the delimiter. Double a quote inside a quoted field.

## Conventions

- One card holds one whole study, with the people of each assay on its own line. A paper on a part of a trial adds lines to the card of that trial.
- Pooled samples count as pools, not as people.
- An assay counts from the day its results are reported. Planned assays make the study `planned`.
- If a paper gives no panel size: 16S is 300, shotgun metagenomics is 1,000, a methylation array is 850,000, RNA sequencing is 20,000 genes, whole-genome sequencing is 5,000,000 variants and genotyping with imputation is 500,000. Any other panel needs a source.
- Cytokine and inflammation panels go to `immune`. Broad protein panels go to `proteome`.
- Two assays of one system do not add up. The better one counts.
- If both arms got the same extra treatment, write it in both. Only the difference between the arms earns credit.

Check a card with `anibench validate my-trial.json`.
