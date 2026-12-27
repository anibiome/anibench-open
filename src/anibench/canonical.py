"""Normalize measurement identities without changing the source card or visit chronology."""

import json
import re
import unicodedata
from functools import lru_cache

ALIASES = {
    "fi 36": "frailty index",
    "fi36": "frailty index",
    "36 item frailty index": "frailty index",
    "frailty index from yearly questionnaires": "frailty index",
    "hgb": "hemoglobin",
    "hb": "hemoglobin",
    "haemoglobin": "hemoglobin",
    "alanine aminotransferase": "alt",
    "alanine transaminase": "alt",
    "aspartate aminotransferase": "ast",
    "c reactive protein": "crp",
    "high sensitivity c reactive protein": "hscrp",
    "hs crp": "hscrp",
    "glycated hemoglobin": "hba1c",
    "hb a1c": "hba1c",
    "a1c": "hba1c",
    "complete blood count": "cbc",
    "full blood count": "cbc",
    "proteomics panel": "protein panel",
    "proteomic panel": "protein panel",
    "nmr metabolomics": "nmr metabolites",
    "interleukin 6": "il6",
    "il 6": "il6",
}
INSTRUMENT = re.compile(r"\b(questionnaires?|survey|frailty index|composite score|phq ?\d+|[a-z]+ scale)\b")


@lru_cache(maxsize=8192)
def fold(text):
    return " ".join(unicodedata.normalize("NFKC", text).lower().replace("ß", "ss").replace("ς", "σ").split())


@lru_cache(maxsize=8192)
def canonical_name(text):
    name = re.sub(r"[\s_‐‑‒–—−-]+", " ", fold(text)).strip()
    return ALIASES.get(name, name)


def _key(value):
    return json.dumps(value, ensure_ascii=False, separators=(",", ":"), sort_keys=True)


def _layer(row, people):
    x = dict(row, n=row.get("n", people))
    for k in ("assay_id", "cohort_id", "period_id", "output_id"):
        if k in x:
            if not isinstance(x[k], str) or not fold(x[k]):
                raise ValueError(f"Invalid {k}")
            x[k] = fold(x[k])
    assay = canonical_name(x.get("assay_id", x.get("assay", "")))
    x["assay"] = assay
    x["cohort"] = fold(x.get("cohort_id", x.get("cohort", "")))
    x["kind"] = fold(x.get("kind", ""))
    if INSTRUMENT.search(assay) or x["system"] == "mood":
        x["kind"] = "questionnaire"
    if "analytes" in x:
        x["analytes"] = sorted(set(map(canonical_name, x["analytes"])))
        if not all(x["analytes"]):
            raise ValueError("Empty output identifier")
        x["features"] = len(x["analytes"])
    if x["kind"] == "questionnaire":
        x["features"] = 1
    if "eigenvalues" in x:
        x["eigenvalues"] = sorted(x["eigenvalues"], reverse=True)
    if "arms" in x:
        x["arms"] = sorted(x["arms"])
    return x


def canonicalize(study):
    from .engine import visit_days

    seen, merged, episodes = set(), {}, []
    for event in study.get("episodes", []):
        label = fold(event.get("event_id", event.get("what", "")))
        systems = sorted(set(event["systems"]))
        fingerprint = (tuple(systems), tuple(visit_days(event)), event["n"])
        if (label or fingerprint) in seen:
            raise ValueError("Duplicate episode")
        seen.add(label or fingerprint)
        episodes.append(dict(event, systems=systems))
    arms = study.get("design", {}).get("arms", [])
    for raw in study.get("layers", []):
        x = _layer(raw, study["n"])
        # Anonymous legacy panels may have distinct resolutions in nested samples.
        instrument = x["assay"] or _key([x.get("analytes"), x["features"], x["n"]])
        key = (x["system"], instrument, x["cohort"], x.get("period_id", ""), tuple(x.get("arms", [])))
        old = merged.get(key)
        if old is None:
            merged[key] = x
            continue
        if any(
            old.get(k) != x.get(k) for k in ("features", "kind", "n", "analytes", "eigenvalues", "output_id")
        ) or old.get("linked", True) != x.get("linked", True):
            raise ValueError("Contradictory assay descriptions")
        if old.get("days", [0]) != x.get("days", [0]):
            for y in (old, x):
                d = y.get("days", [0])
                if isinstance(d, list) and d != sorted(d):
                    raise ValueError("Ambiguous visit order across duplicate rows")
            old["days"] = sorted(set(visit_days(old)) | set(visit_days(x)))

    layers, groups = [], {}
    for key, x in sorted(merged.items()):
        if not x.get("arms"):
            layers.append(x)
            continue
        n = sum(arms[int(i) - 1]["n"] for i in x["arms"])
        if n != x["n"] or not n:
            layers.append(x)
            continue
        # Only combine exhaustive, disjoint arm samples at the same visits.
        group = (
            *key[:-1],
            _key([x.get(k) for k in ("days", "features", "kind", "analytes", "eigenvalues", "output_id")]),
            x.get("linked", True),
        )
        if group in groups:
            prev = groups[group]
            if set(prev["arms"]) & set(x["arms"]):
                raise ValueError("Overlapping assay arm rows")
            prev["n"] += n
            prev["arms"] = sorted(prev["arms"] + x["arms"])
        else:
            groups[group] = x
            layers.append(x)
    for x in groups.values():
        if len(x["arms"]) == len(arms) and x["n"] == study["n"]:
            del x["arms"]
    result = dict(study, layers=layers)
    if episodes:
        result["episodes"] = sorted(episodes, key=_key)
    return result
