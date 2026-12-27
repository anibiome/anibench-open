"""The study catalogue, and the checks every card must pass."""
from __future__ import annotations

import json
import re
import sys
from importlib.resources import files
from pathlib import Path

from .canonical import canonicalize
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
    return json.loads(path.read_text(encoding="utf-8-sig"))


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
    if not isinstance(s["layers"], list) or not all(isinstance(x, dict) for x in s["layers"]):
        return ["'layers' must be a list of assays"]
    design = s.get("design", {})
    if not isinstance(design, dict) or not isinstance(design.get("arms", []), list) or not all(isinstance(a, dict) for a in design.get("arms", [])):
        return ["'design' must describe a list of arms"]
    arms = design.get("arms", [])
    if "design" in s and not arms:
        out.append("provide treatment arms or omit design")
    for k in ("id", "name", "short", "organism"):
        if k in s and not (isinstance(s[k], str) and s[k].strip()):
            out.append(f"'{k}' must be text")
    if any(k in design and type(design[k]) is not bool for k in ("randomised", "crossover")):
        out.append("randomised and crossover must be true or false")
    good = lambda x: type(x) in (int, float) and abs(x) <= sys.float_info.max
    count = lambda x: good(x) and 0 <= x <= 2**53 - 1 and x == int(x)
    days_ok = lambda d: isinstance(d, list) and 0 < len(d) <= 100_001 and all(good(v) and abs(v) <= 2**53 - 1 for v in d)
    if not count(s["n"]) or not s["n"]:
        out.append("'n' must be a positive whole number of people")
        return out
    if s["status"] not in STATUS:
        out.append(f"status must be one of {', '.join(STATUS)}")
    if s["status"] in ("completed", "ongoing") and not str(s.get("url", "")).startswith("https://"):
        out.append("a real study needs a source link")
    if s["status"] in ("completed", "ongoing"):
        if s.get("oversight") not in tuple(OVERSIGHT):
            out.append(f"oversight must be one of {', '.join(OVERSIGHT)}")
        elif s["oversight"] == "approved" and not s.get("approval"):
            out.append("an approved study needs 'approval': the committee and, if known, the number")
        if s.get("publication") not in tuple(PUBLICATION):
            out.append(f"publication must be one of {', '.join(PUBLICATION)}")
    for i, x in enumerate(s["layers"], 1):
        at = f"layer {i} ({x.get('assay', '?')})"
        for key in ("assay", "cohort", "kind"):
            if key in x and not isinstance(x[key], str):
                out.append(f"{at}: '{key}' must be text")
        if not isinstance(x.get("system"), str) or x["system"] not in systems:
            out.append(f"{at}: unknown system {x.get('system')!r}")
        if not count(x.get("features")) or not x["features"]:
            out.append(f"{at}: 'features' must be a positive integer")
        if not count(x.get("n", s["n"])) or not 0 <= x.get("n", s["n"]) <= s["n"]:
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
        if isinstance(d, dict) and not (good(d.get("every")) and d["every"] > 0 and good(d.get("for")) and d["for"] >= 0 and good(d.get("from", 0))
                                        and abs(d.get("from", 0)) + d["for"] <= 2**53 - 1 and d["for"] / d["every"] < 100_001):
            out.append(f"{at}: a repeating schedule needs positive 'every', nonnegative 'for' and at most 100,001 visits")
        if not isinstance(d, dict) and not days_ok(d):
            out.append(f"{at}: 'days' must be a list of numbers")
        if x.get("evidence", "estimate") not in tuple(EVIDENCE):
            out.append(f"{at}: evidence must be one of {', '.join(EVIDENCE)}")
        if x.get("n_source", "team") not in tuple(N_SOURCE):
            out.append(f"{at}: n_source must be one of {', '.join(N_SOURCE)}")
    episodes = s.get("episodes", [])
    if not isinstance(episodes, list) or not all(
        isinstance(e, dict) and count(e.get("n")) and days_ok(e.get("days")) and isinstance(e.get("systems"), list)
        and all(isinstance(k, str) and k in systems for k in e["systems"]) and type(e.get("linked", True)) is bool for e in episodes
    ):
        out.append("episodes need counts, days and a list of known systems")
    if any(not isinstance(a.get("gives"), list) or not all(isinstance(g, str) and g.strip() and "\x01" not in g for g in a["gives"]) for a in arms):
        return out + ["every arm needs 'gives', a list of nonempty names"]
    if any("adaptive" in a and type(a["adaptive"]) is not bool for a in arms):
        out.append("adaptive must be true or false")
    for i, x in enumerate(s["layers"], 1):
        if "arms" in x and not (isinstance(x["arms"], list) and x["arms"] and all(count(a) and 1 <= a <= len(arms) for a in x["arms"]) and len(set(x["arms"])) == len(x["arms"]) and not s["design"].get("crossover")):
            out.append(f"layer {i} ({x.get('assay', '?')}): 'arms' lists the arms that had this assay, counted from 1, each once. Not for a crossover")
        elif "arms" in x and good(x.get("n", s["n"])) and all(good(arms[int(a) - 1].get("n")) for a in x["arms"]) and x.get("n", s["n"]) > sum(arms[int(a) - 1]["n"] for a in x["arms"]):
            out.append(f"layer {i} ({x.get('assay', '?')}): more people had the assay than there are in its arms")
    inert = sorted({g for a in arms for g in a.get("gives", []) if INERT.search(g)})
    if inert:
        out.append(f"{', '.join(inert)}: leave 'gives' empty for people who got no active treatment")
    if arms and not all(count(a.get("n")) and a["n"] <= s["n"] for a in arms):
        out.append("every arm needs a number of people")
    elif arms and not any(a["n"] for a in arms):
        out.append("at least one arm needs participants")
    elif arms and not design.get("crossover") and sum(a["n"] for a in arms) > s["n"]:
        out.append("the arms add up to more people than the study")
    if not out:
        try:
            canonicalize(s)
        except (TypeError, AttributeError, ValueError) as exc:
            out.append(str(exc))
    return out
