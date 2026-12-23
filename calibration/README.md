# Calibration

The constants in the score are measured on two public human datasets. Anyone can rebuild them. You need R, Python and about 200 MB.

```bash
pip install -e ".[calibrate]"
```
```bash
python calibration/fetch.py --out private/calibration
```
```bash
python calibration/calibrate.py --data private/calibration --out src/anibench/data
```

The first script checks every download against a fixed hash. The second takes about 15 seconds and writes `constants.json` and `models.json`. If git shows no change afterwards, you have reproduced our numbers exactly.

| Dataset | Used for | Source |
|---|---|---|
| iPOP seasonal release, about 100 people, six layers | stability, panel curves, couplings, model tasks | Sailani and others 2020, [doi:10.6084/m9.figshare.12376508](https://doi.org/10.6084/m9.figshare.12376508.v1), CC BY 4.0 |
| Plasma-exchange trial, randomised, with sham | treatment effects and responses | Fuentealba and others 2025, [github.com/msfuentealba/lyfspn](https://github.com/msfuentealba/lyfspn) |

Both hold data about individual people. They stay in `private/`, which git ignores. Only averages are committed.
