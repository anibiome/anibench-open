# Calibration for AniBench 4.1.0

Version 4.1.0 publishes the [calibration constants](../src/anibench/data/constants.json) and [12 iPOP model results](../src/anibench/data/models.json) from a fresh run on both pinned public releases.

| Dataset | Used for | Source |
|---|---|---|
| iPOP seasonal release, six layers | Stability, panel curves, correlations and prediction | Sailani and others 2020, [doi:10.6084/m9.figshare.12376508](https://doi.org/10.6084/m9.figshare.12376508.v1), CC BY 4.0 |
| Randomized plasma-exchange trial with sham control | Treatment effects, joint responses and response variation | Fuentealba and others 2025, [github.com/msfuentealba/lyfspn](https://github.com/msfuentealba/lyfspn) |

## Prediction on held-out people

The iPOP models and panel curves use five outer and three inner person-disjoint folds. All visits for a person stay together. Each training split determines eligible features and rank transforms. Inner folds select ridge penalties. Only observed targets contribute to fitting, tuning, scoring and the 1,000 person bootstrap samples. The descriptive population estimates stay separate from model fitting.

Predicting hidden clinical measurements from the other five layers gave a gain over the training mean of **+19.7% [+16.9, +22.0]**. At the next visit, each marker’s last value and running mean beat whole-layer ridge in all six layers. Ridge gains were clinical **−11.0%**, immune **−26.4%**, microbiome **−16.3%**, metabolome **−22.4%**, proteome **−8.5%** and transcriptome **−1.0%**. The [method](../docs/METHOD.md#prediction-and-calibration) gives the denominators and 90% intervals.

The [blind protocol](../docs/METHOD.md#intelligence-bench) has separate tests for its contracts, schemas, forecast freeze and grading arithmetic. Independent entry remains open. No external entrant has submitted a pre-committed forecast against a sealed key of unseen longitudinal human outcomes.

## Reproduce the aggregates

Use R, Python and about 200 MB of storage. Set `CAL_DATA` to a directory outside the checkout for participant data. The fetcher checks each archive against its pinned SHA-256 digest before extraction.

```bash
unset PYTHONPATH
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
export KMP_USE_SHM=FALSE KMP_DUPLICATE_LIB_OK=TRUE
python -m pip install -e ".[calibrate]"
python calibration/fetch.py --out "${CAL_DATA:?Set CAL_DATA outside the checkout}"
python calibration/calibrate.py --data "$CAL_DATA" --out build/calibration
cmp build/calibration/constants.json src/anibench/data/constants.json
cmp build/calibration/models.json src/anibench/data/models.json
```

Both aggregate files use seed 20261221. The [reference panels](../src/anibench/data/reference.json) use the six measured within-layer correlations and the pooled value for the other ten systems. The engine adds the reference file’s planning costs and minutes to the calibration export for the v4 planner. The [split-half record](../src/anibench/data/validation.json) describes an earlier design-score experiment.
