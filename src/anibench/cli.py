"""Command line: anibench rank | score | improve | draft | validate"""
from __future__ import annotations

import argparse
import json
import re
import sys
import urllib.request
from pathlib import Path

from . import __version__
from .engine import INTERVENE, OBSERVE, questions, score
from .plan import draft, improve, plan, resize
from .reasoning import freeze, grade, protocol
from .studies import MIN_PEOPLE, PUBLICATION, begun, check, load, standard, studies
from .tasks import loads

NAMES = {"within": "Within systems", "between": "Between systems", "change": "Change over time",
         "response": "Average response", "together": "Response together", "personal": "Who responds"}


def pct(x) -> str:
    return "n/a" if x is None else f"{100 * x:.{2 if 0 < x < .00995 else 1}f}"        # small scores need a second decimal


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="anibench", description="How much human biology can a study teach us?")
    ap.add_argument("--version", action="version", version=__version__)
    sub = ap.add_subparsers(dest="do", required=True)
    r = sub.add_parser("rank", help="rank the study catalogue")
    r.add_argument("--bench", choices=["observe", "intervene", "whole", "person_depth", "wxd", "coordinated_wxd", "coherence"], default="observe", help="person_depth: how much of one participant is read")
    r.add_argument("--all", action="store_true", help="include planned and stress-test studies")
    r.add_argument("--biohacking", action="store_true", help="also show self-experiments, exploratory pilots, unpublished studies, or very small studies")
    r.add_argument("--min-people", type=int, default=0, help="hide smaller studies")
    r.add_argument("--publication", choices=list(PUBLICATION), action="append", help="show only these; repeat for more than one")
    for name, text in [("score", "score a study card (file or catalogue id)"), ("improve", "find the changes that add most"), ("validate", "check a study card")]:
        s = sub.add_parser(name, help=text)
        s.add_argument("study")
        if name != "validate":
            s.add_argument("--json", action="store_true")
            s.add_argument("--people", type=int, help="what if this many people were studied the same way?")
            s.add_argument("--compare", choices=["half", "switch"], help="half carry on as before, or everyone does it with and without")
    planner = sub.choices["improve"]
    planner.add_argument("--budget-usd", type=float)
    planner.add_argument("--max-hours", type=float)
    planner.add_argument("--steps", type=int, choices=(1,2))
    d = sub.add_parser("draft", help="draft a card from ClinicalTrials.gov")
    d.add_argument("nct")
    for s in sub.choices.values():
        s.add_argument("--level", type=int, choices=[1, 2, 3, 4], help="one effect size only (default: the average over all four)")
    lock = sub.add_parser("freeze", help="commit to blind predictions before reveal")
    for option in ("--tasks","--answers","--out"):
        lock.add_argument(option,type=Path,required=True)
    g = sub.add_parser("grade", help="compare a commitment with a held-out key")
    for option in ("--lock","--key"):
        g.add_argument(option,type=Path,required=True)
    g.add_argument("--json", action="store_true")
    sub.add_parser("bench-protocol").add_argument("--json",action="store_true")
    a = ap.parse_args(argv)
    if a.do in ("freeze","grade","bench-protocol"):
        try:
            if a.do=="freeze":
                result = freeze(loads(a.tasks.read_text()),[loads(line) for line in a.answers.read_text().splitlines() if line.strip()])
                with a.out.open("x") as file:
                    json.dump(result,file,sort_keys=True,allow_nan=False)
                print(result["sha256"])
            else:
                result = protocol() if a.do=="bench-protocol" else grade(loads(a.lock.read_text()),loads(a.key.read_text()))
                print(json.dumps(result,indent=2,allow_nan=False))
        except (ValueError,TypeError,KeyError,OSError) as exc:
            ap.error(str(exc))
        return 0

    if a.do == "rank":
        rows = [(score(s, a.level), s) for s in studies() if (a.all or standard(s) or a.biohacking and begun(s))
                and s["n"] >= a.min_people and (not a.publication or s.get("publication") in a.publication) and s["layers"]]
        rows = [x for x in rows if x[0][a.bench] is not None]
        place = 0
        for x, s in sorted(rows, key=lambda x: -x[0][a.bench]):
            place += standard(s)
            why = [s["status"]]
            if begun(s):
                why += ["self-run / pilot"] * (s["oversight"] != "approved") + ["no paper"] * (s["publication"] == "none")
                why += [f"under {MIN_PEOPLE} people"] * (s["n"] < MIN_PEOPLE)
            value = f"{x[a.bench]:.2f}" if a.bench.endswith("wxd") else pct(x[a.bench])
            print(f"{place if standard(s) else '':>3}  {value:>5}  {s['name']}  (n={s['n']:,}, {', '.join(why)})")
        return 0
    if a.do == "draft":
        if not re.fullmatch(r"NCT\d{8}", a.nct.upper()):
            ap.error("expected an identifier such as NCT01745263")
        with urllib.request.urlopen(f"https://clinicaltrials.gov/api/v2/studies/{a.nct.upper()}", timeout=30) as f:
            print(json.dumps(draft(json.load(f)), indent=1))
        print("Draft only. Check every line against the protocol.", file=sys.stderr)
        return 0
    try:
        study = load(a.study)
    except (OSError, ValueError) as exc:
        print(f"Cannot read study card: {exc}", file=sys.stderr)
        return 1
    problems = check(study)
    if problems:
        print(f"{Path(a.study).name}: " + "\n  ".join(["not valid", *problems]), file=sys.stderr)
        return 1
    if a.do == "validate":
        print(f"{study['name']}: valid")
        return 0
    if a.people is not None and not 1 <= a.people <= 2**53 - 1:
        ap.error("--people must be a positive safe integer")
    if a.people or a.compare:
        study = resize(study, a.people or study["n"], a.compare)
        problems = check(study)
        if problems:
            ap.error(problems[0])
    if a.do == "improve":
        if any(x is not None for x in (a.budget_usd, a.max_hours, a.steps)):
            try:
                result = plan(study, budget_usd=a.budget_usd,max_hours=a.max_hours,steps=a.steps or 1,level=a.level)
            except ValueError as exc:
                ap.error(str(exc))
            if a.json:
                print(json.dumps(result,indent=2))
            elif result["reason"]:
                print(result["reason"])
            else:
                for r in result["plans"]:
                    print(f"{100*r['gain']:+.5g} points   ${r['cost_usd']:,.2f}   {r['participant_hours']:.2f} h   {' → '.join(r['actions'])}")
            return 0
        rows = improve(study, a.level)
        if a.json:
            print(json.dumps(rows, indent=1))
        else:
            print("ΔWhole (points)   ΔUSD      Hours   Points/$1k   Points/hour   Change")
            for x in rows[:8]:
                rate = lambda k: "—" if x[k] is None else f"{100*x[k]:.5g}"
                print(f"{100*x['gain']:+10.4f} {x['cost_usd']:10,.0f} {x['participant_hours']:10,.2f} "
                      f"{rate('voi_per_1k'):>12} {rate('voi_per_hour'):>13}   {x['change']}")
        return 0
    x = score(study, a.level)
    if a.json:
        print(json.dumps(x, indent=1))
        return 0
    print(f"{study['name']}\nWhole Human {pct(x['whole'])}   Observe {pct(x['observe'])}   Intervene {pct(x['intervene'])}")
    print(f"W {x['width']:.2f}   D {x['depth']:.2f}   W × D {x['wxd']:.2f}   λ₂ {x['lambda2']:.4f}   "
          f"Bridge {x['bridge']:.4f}   Coordination {x['coherence']:.4f}   Coordinated W × D {x['coordinated_wxd']:.2f}")
    print(f"Repeat support {x['supported_pairs']}/{len(x['pair_support'])} pairs   Components {x['components']}   {x['bridge_reason'] or ''}")
    count = questions()
    for bench in (OBSERVE, INTERVENE) if x["intervene"] is not None else (OBSERVE,):      # the points each family adds; they sum to the bench score
        for f in bench:
            print(f"  {NAMES[f]:<18}{pct(count[f] * x['families'][f] / sum(count[k] for k in bench)):>6}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
