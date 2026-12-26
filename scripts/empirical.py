"""Extract the public, aggregate-only v4 record from hash-pinned local inputs."""
import argparse
import hashlib
import json
from pathlib import Path

RECEIPTS = {
    "anibench_v4_receipt.json": "75661ab68a8f407704417731e8af2ba5abfab07fa444d385eedfb2ae786f952c",
    "external_replication_receipt.json": "e8a5b956b752ca356a598cd7d5115c80f6bca4bd142431c174bd81341c431fec",
    "sanofi_3808_3809_receipt.json": "2a7ff85ef5993eea9b97ae6c4cf8bf254771405604b5ee716a8cbaca7a5b8686",
}
VALIDATION = Path(__file__).resolve().parents[1] / "src/anibench/data/validation.json"


def verify(path, expected):
    if hashlib.sha256(path.read_bytes()).hexdigest() != expected:
        raise ValueError(f"SHA-256 mismatch for {path.name}")


def audit_calendar(paths, receipt):
    """Recompute the calendar audit separately from the receipt's larger target panel."""
    import pandas as pd

    expected = {Path(k).name: v for k, v in receipt["data_sha256"].items()}
    hashes = {}
    for f in paths:
        verify(f, expected[f.name])
        hashes[f.name] = expected[f.name]
    calendar = pd.read_excel(paths[0], sheet_name="S3_SampleList")
    dates = calendar[~calendar.SampleID.duplicated(keep=False) & calendar.Cytokines.eq(1)].dropna(subset=["Days_Since_Start"])
    clinical, cytokines, gut = [pd.read_parquet(f, columns=["subject_id", "visit_id"]).drop_duplicates() for f in paths[1:]]
    common = cytokines.merge(clinical).merge(gut)
    dated = common.merge(dates, left_on="visit_id", right_on="SampleID", validate="1:1")
    order = dated.visit_id.str.split("-").str[1].str.replace("_", ".", regex=False).astype(float)
    diffs = dated.assign(ordinal=order).sort_values(["subject_id", "ordinal"]).groupby("subject_id").Days_Since_Start.diff()
    panel = cytokines[cytokines.subject_id.isin(common.subject_id)].merge(dates, left_on="visit_id", right_on="SampleID", validate="1:1")
    steps = panel.sort_values(["subject_id", "Days_Since_Start"]).groupby("subject_id").Days_Since_Start.diff().dropna()
    case = receipt["tracks"]["iPOP"]["cases"]["next"]
    if not (steps.gt(0).all() and len(steps) == case["rows"] and len(panel) == receipt["protocol"]["iPOP"]["dated_visits"]):
        raise ValueError("Dated transitions disagree with receipt")
    return {"matched_dated": len(dated), "reversals": int(diffs.lt(0).sum()), "dated_visits": len(panel), "source_sha256": hashes}


def project(files, calendar):
    for path, (name, digest) in zip(files, RECEIPTS.items(), strict=True):
        if path.name != name:
            raise ValueError(f"Expected {name}")
        verify(path, digest)
    cv, external, additional = [json.loads(f.read_bytes()) for f in files]
    tracks = {}
    for name in ("NHANES", "iPOP", "HMP2", "GSE130588", "GEEF"):
        source = cv["tracks"][name]
        track = {k: source[k] for k in ("primary", "status", "index")}
        track["endpoint"] = cv["protocol"][name]["endpoint"]
        track["cases"] = {}
        for key, row in source["cases"].items():
            fields = ("persons", "rows", "width", "depth", "index", "min_gap", "events", "status", "failed_against",
                      "metrics", "paired_bootstrap_ci", "oof_sha256", "times_sha256", "measured_cells_per_person")
            case = {k: row[k] for k in fields if k in row}
            case["folds"] = [{k: f[k] for k in ("train_persons", "test_persons", "test_sha256", "rows")} for f in row["folds"]]
            track["cases"][key] = case
        tracks[name] = track
    transfer = {k: external[k] for k in ("frozen_parameter_hash", "endpoint", "cohorts", "gates", "bootstrap_draws", "required", "metric")}
    transfer["source_persons"] = external["source"]["n_unique_persons"]
    transfer["missing_features"] = sorted(set(external["source"]["columns"]) - set(external["ipop_mapping"].values()))
    trajectory = additional["sanofi_3808"]["psoriasis_trajectory"]
    fields = ("n_unique_persons", "n_rows", "status", "candidate_metrics", "baseline_metrics", "fail_reasons", "paired_bootstrap_ci")
    psoriasis = {k: trajectory["gate"][k] for k in fields}
    psoriasis["mse_by_week"] = trajectory["mse_by_week"]
    return {"receipts": RECEIPTS, **{k: cv[k] for k in ("aggregate_index", "index_rule", "n_splits", "n_bootstrap", "one_line", "status", "gate")},
            "calendar_audit": audit_calendar(calendar, cv), "tracks": tracks, "external_replication": transfer, "GSE11903": psoriasis}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("receipts", nargs=3, type=Path, help="v4, external, then trajectory JSON")
    parser.add_argument("--calendar", nargs=4, type=Path, required=True, help="S3 workbook, clinical, cytokine and gut parquet files")
    parser.add_argument("--write", action="store_true")
    args = parser.parse_args()
    record = project(args.receipts, args.calendar)
    validation = json.loads(VALIDATION.read_text())
    if args.write:
        validation["empirical_v4"] = record
        VALIDATION.write_text(json.dumps(validation, indent=1, ensure_ascii=False, allow_nan=False) + "\n")
    elif validation.get("empirical_v4") != record:
        raise SystemExit("Public record differs from pinned inputs")
    print("Verified three receipts and calendar inputs. Five-track mean", record["aggregate_index"])
