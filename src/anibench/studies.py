"""The study catalogue, and the checks every card must pass."""
from __future__ import annotations

import json
import math
import re
from importlib.resources import files
from pathlib import Path

from .engine import reference

EVIDENCE = {"paper": "the paper or its public data reports the assay", "abstract": "the abstract reports it",
            "web": "stated in public by the people who ran the study", "team": "told to us by the study team", "estimate": "our reading; needs a source"}
N_SOURCE = {"team": "people per assay from the study team", "estimate": "people per assay estimated by us"}    # when the paper does not print it
PUBLICATION = {"peer-reviewed": "in a journal", "preprint": "public, not yet reviewed", "none": "no paper"}
MIN_PEOPLE = 10
OVERSIGHT = {"approved": "an independent ethics committee approved it", "self-run": "self-experiments and internal or exploratory pilots"}
STATUS = ("completed", "ongoing", "planned", "hypothetical", "draft")


def folder() -> Path:
    packaged = files("anibench").joinpath("studies")
    return Path(str(packaged)) if packaged.is_dir() else Path(__file__).resolve().parents[2] / "studies"


def studies() -> list[dict]:
    return [json.loads(f.read_text()) for f in sorted(folder().glob("*.json"))]


def load(what: str) -> dict:
    path = Path(what) if Path(what).is_file() else folder() / f"{what}.json"
    if not path.is_file():
        raise SystemExit(f"No study card called {what!r}. Try `anibench rank --all`.")
    return json.loads(path.read_text())


def begun(s: dict) -> bool:
    return s["status"] in ("completed", "ongoing")


INERT = re.compile(r"\b(placebos?|sham|(usual|standard|routine) care|no (treatment|intervention)|untreated|wait(ing)?[- ]?list|controls?( (group|arm))?$)\b|^controls?\b", re.I)


def standard(s: dict) -> bool:
    """Ranked: a finished or running study with ethics approval, a public paper and at least ten people."""
    return begun(s) and s.get("oversight") == "approved" and s.get("publication") in ("peer-reviewed", "preprint") and s["n"] >= MIN_PEOPLE


def check(s: dict) -> list[str]:
    """Problems with a card, in plain words. An empty list means it can be scored."""
    if not isinstance(s, dict):
        return ["this is not a study card"]
    out = [f"missing '{k}'" for k in ("id", "name", "status", "n", "layers") if s.get(k) is None]
    if out:
        return out
    systems = {x["id"] for x in reference()["systems"]}
    good = lambda x: isinstance(x, (int, float)) and not isinstance(x, bool) and math.isfinite(x)
    if not isinstance(s["layers"], list):
        return ["'layers' must be a list"]
    if not good(s["n"]) or s["n"] < 0:
        return ["'n' must be a number of people"]
    if s["status"] not in STATUS:
        out.append(f"status must be one of {', '.join(STATUS)}")
    if s["status"] in ("completed", "ongoing") and not str(s.get("url", "")).startswith("https://"):
        out.append("a real study needs a source link")
    if s["status"] in ("completed", "ongoing"):
        if s.get("oversight") not in OVERSIGHT:
            out.append(f"oversight must be one of {', '.join(OVERSIGHT)}")
        elif s["oversight"] == "approved" and not s.get("approval"):
            out.append("an approved study needs 'approval': the committee and, if known, the number")
        if s.get("publication") not in PUBLICATION:
            out.append(f"publication must be one of {', '.join(PUBLICATION)}")
    for i, x in enumerate(s["layers"], 1):
        if not isinstance(x, dict):
            out.append(f"layer {i}: each layer must be an object")
            continue
        at = f"layer {i} ({x.get('assay', '?')})"
        if x.get("system") not in systems:
            out.append(f"{at}: unknown system {x.get('system')!r}")
        if not good(x.get("features")) or x["features"] <= 0:
            out.append(f"{at}: 'features' must be above 0")
        if not good(x.get("n", s["n"])) or not 0 <= x.get("n", s["n"]) <= s["n"]:
            out.append(f"{at}: 'n' must lie between 0 and the study's {s['n']}")
        if "eigenvalues" in x:
            v = x["eigenvalues"]
            if not isinstance(v, list) or not v or not all(good(k) and k >= 0 for k in v):
                out.append(f"{at}: eigenvalues must be a non-empty list of non-negative numbers")
        if "analytes" in x:
            v = x["analytes"]
            if not isinstance(v, list) or not v or not all(isinstance(k, str) and k.strip() for k in v):
                out.append(f"{at}: analytes must be a non-empty list of identifiers")
        if "linked" in x and type(x["linked"]) is not bool:
            out.append(f"{at}: linked must be true or false")
        d = x.get("days", [0])
        if isinstance(d, dict) and not (good(d.get("every")) and d["every"] > 0 and good(d.get("for")) and d["for"] >= 0 and good(d.get("from", 0))):
            out.append(f"{at}: a repeating schedule needs 'every' and 'for'")
        if not isinstance(d, dict) and not (isinstance(d, list) and d and all(good(v) for v in d)):
            out.append(f"{at}: 'days' must be a list of numbers")
        if x.get("evidence", "estimate") not in EVIDENCE:
            out.append(f"{at}: evidence must be one of {', '.join(EVIDENCE)}")
        if x.get("n_source", "team") not in N_SOURCE:
            out.append(f"{at}: n_source must be one of {', '.join(N_SOURCE)}")
    design = s.get("design")
    if design is not None and not isinstance(design, dict):
        out.append("'design' must be an object")
        return out
    arms = (design or {}).get("arms", [])
    if not isinstance(arms, list):
        out.append("'arms' must be a list")
        return out
    for i, x in enumerate(s["layers"], 1):
        if not isinstance(x, dict):
            continue
        arm_ns = [a.get("n") if isinstance(a, dict) else None for a in arms]
        if "arms" in x and not (isinstance(x["arms"], list) and x["arms"] and all(type(a) is int and 1 <= a <= len(arms) for a in x["arms"]) and len(set(x["arms"])) == len(x["arms"]) and not (design or {}).get("crossover")):
            out.append(f"layer {i} ({x.get('assay', '?')}): 'arms' lists the arms that had this assay, counted from 1, each once. Not for a crossover")
        elif "arms" in x and good(x.get("n", s["n"])) and all(good(arm_ns[a - 1]) for a in x["arms"]) and x.get("n", s["n"]) > sum(arm_ns[a - 1] for a in x["arms"]) * 1.02:
            out.append(f"layer {i} ({x.get('assay', '?')}): more people had the assay than there are in its arms")
    inert = sorted({g for a in arms if isinstance(a, dict) for g in (a.get("gives") or []) if isinstance(g, str) and INERT.search(g)})
    if inert:
        out.append(f"{', '.join(inert)}: leave 'gives' empty for people who got no active treatment")
    if arms and not all(isinstance(a, dict) and good(a.get("n")) and a["n"] >= 0 for a in arms):
        out.append("every arm needs a number of people")
    elif arms and not all(isinstance(a, dict) and isinstance(a.get("gives"), list) and all(isinstance(g, str) for g in a["gives"]) for a in arms):
        out.append("every arm needs 'gives', a list of names")
    elif arms and not (design or {}).get("crossover") and sum(a["n"] for a in arms) > s["n"] * 1.02:
        out.append("the arms add up to more people than the study")
    return out
