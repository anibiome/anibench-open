"""The website runs a JavaScript copy of the engine. It must give the same numbers."""
import json
import re
import shutil
import subprocess
import sys
import zlib
from pathlib import Path

import pytest

from anibench import score
from anibench.engine import constants, reference
from anibench.plan import draft, improve, resize, road, share_out
from anibench.studies import EVIDENCE, check, standard, studies


def nested(n):
    """Two assays of one system: a small panel four times, a wide one once in a few of the same people."""
    return {"id": f"nested-{n}", "n": n, "layers": [{"system": "metabolome", "features": 150, "n": n, "days": [0, 30, 90, 180]},
            {"system": "metabolome", "features": 1500, "n": round(.015 * n), "days": [0]}, {"system": "clinical", "features": 40, "n": n, "days": [0, 180]}],
            "design": {"randomised": True, "arms": [{"n": n / 2, "gives": ["A"]}, {"n": n / 2, "gives": []}]}}


ROOT = Path(__file__).resolve().parents[1]
RECORD = json.loads((ROOT / "tests/fixtures/NCT01745263.json").read_text())
SCRIPT = """
import {score} from "%s/site/engine.mjs"; import {improve, draft} from "%s/site/plan.mjs";
let t=""; for await (const c of process.stdin) t+=c; const {ref, con, cards, record}=JSON.parse(t);
console.log(JSON.stringify({scores: cards.map(s=>[null,1,2,3,4].map(l=>score(s,ref,con,l))),
  improve: cards.map(s=>improve(s,ref,con).map(({study, ...row})=>row)), draft: draft(record,ref)}));
"""


def close(a, b, at=""):
    if isinstance(a, dict):
        assert a.keys()==b.keys(), at
        for k in a:
            close(a[k], b[k], f"{at}/{k}")
    elif isinstance(a, (list, tuple)):
        assert len(a) == len(b), at
        for i, (x, y) in enumerate(zip(a, b)):
            close(x, y, f"{at}/{i}")
    elif isinstance(a, (int, float)) and not isinstance(a, bool):
        assert b == pytest.approx(a, abs=1e-12, rel=0), at
    else:
        assert a == b, at


@pytest.mark.skipif(not shutil.which("node"), reason="needs Node")
def test_javascript_matches_python():
    cards = studies() + [nested(n) for n in (300, 100_000)]
    run = subprocess.run(["node", "--input-type=module", "-e", SCRIPT % (ROOT, ROOT)], capture_output=True, text=True, check=True,
                         input=json.dumps({"ref": reference(), "con": constants(), "cards": cards, "record": RECORD}))
    js = json.loads(run.stdout)
    close([[score(s, level) for level in (None, 1, 2, 3, 4)] for s in cards], js["scores"])
    close([improve(s) for s in cards], js["improve"])
    close(draft(RECORD), js["draft"])


def test_registry_draft_reads_a_factorial_and_never_invents_people():
    from anibench import arm_model
    card = draft(RECORD)
    assert card["n"] == 2157 and len(card["design"]["arms"]) == 8 and "pair" in arm_model(card["design"])["kinds"]
    empty = json.loads(json.dumps(RECORD))
    del empty["protocolSection"]["designModule"]["enrollmentInfo"]
    assert draft(empty)["n"] is None and check(draft(empty))


def test_site_data_is_current():
    # Let pytest capture worker output directly so a pool worker cannot hold an extra pipe open.
    subprocess.run([sys.executable, str(ROOT / "scripts/build.py"), "--check"], check=True)


def registry(split=(180, 20), titles=("Drug", "Placebo"), n=200):
    """A made-up record with unequal groups and different visits for blood and for questionnaires."""
    return {"protocolSection": {
        "identificationModule": {"nctId": "NCT00000000", "briefTitle": "Test"},
        "designModule": {"studyType": "INTERVENTIONAL", "enrollmentInfo": {"count": n}, "designInfo": {"allocation": "RANDOMIZED"}},
        "outcomesModule": {"primaryOutcomes": [{"measure": "Plasma proteome", "timeFrame": "8 weeks"}, {"measure": "Quality of life", "timeFrame": "8 weeks, 2 years"}]},
        "armsInterventionsModule": {"armGroups": [{"label": "Drug", "interventionNames": ["Drug: X"]}, {"label": "Placebo", "type": "PLACEBO_COMPARATOR"}]}},
        "resultsSection": {"participantFlowModule": {"groups": [{"id": f"FG{i}", "title": t} for i, t in enumerate(titles)], "periods": [{"milestones": [
            {"type": "STARTED", "achievements": [{"groupId": f"FG{i}", "numSubjects": str(k)} for i, k in enumerate(split)]}]}]}}}


CASES = [registry(), registry(titles=("Other", "Names"), n=129), {k: v for k, v in registry(n=129).items() if k == "protocolSection"}]


def test_registry_draft_uses_reported_groups_whole_people_and_each_systems_own_visits():
    a, b, c = map(draft, CASES)
    assert [x["n"] for x in a["design"]["arms"]] == [180, 20] and "notes" not in a
    for card in (b, c):
        assert [x["n"] for x in card["design"]["arms"]] == [65, 64] and "assumed" in card["notes"]
    days = {x["system"]: x["days"] for x in a["layers"]}
    assert days["proteome"] == [0, 56] and days["mood"] == [0, 56, 730]


@pytest.mark.skipif(not shutil.which("node"), reason="needs Node")
def test_javascript_draft_matches_on_the_same_cases():
    code = 'import {draft} from "%s/site/plan.mjs"; let t=""; for await (const c of process.stdin) t+=c; const {r,ref}=JSON.parse(t); console.log(JSON.stringify(r.map(x=>draft(x,ref))));' % ROOT
    run = subprocess.run(["node", "--input-type=module", "-e", code], capture_output=True, text=True, check=True, input=json.dumps({"r": CASES, "ref": reference()}))
    close([draft(x) for x in CASES], json.loads(run.stdout))


def test_every_reported_assay_counts():
    """No assay on a card may be left out of a score, whoever ran the study and wherever we read it."""
    rows = {s["id"]: s for s in json.loads((ROOT / "site/data.json").read_text())["studies"]}
    for s in studies():
        x = score(s)
        assert rows[s["id"]]["levels"][0]["observe"] == pytest.approx(x["observe"], abs=1e-5)
        assert rows[s["id"]]["person_depth"] == pytest.approx(x["person_depth"], abs=1e-5)
        for grade in EVIDENCE:
            assert score({**s, "layers": [{**y, "evidence": grade} for y in s["layers"]]}) == x
        if x["observe"]:
            assert {k for k, v in x["systems"].items() if v} == {y["system"] for y in s["layers"] if y.get("n", 1) > 0}


def test_depth_does_not_depend_on_the_number_of_people():
    s = card("ipop-106")
    assert score(resize(s, s["n"] * 1000))["person_depth"] == pytest.approx(score(s)["person_depth"])


def test_no_study_is_named_in_the_code():
    """Our own studies and anyone else's must reach the page by rule, not by hand."""
    code = "".join((ROOT / p).read_text() for p in ("site/app.mjs", "site/home.mjs", "site/story.mjs", "site/charts.mjs", "site/engine.mjs", "site/plan.mjs", "site/studies.mjs", "src/anibench/engine.py", "src/anibench/plan.py"))
    named = [s["id"] for s in studies() if s["status"] != "hypothetical" and re.search(rf"""["'`]{re.escape(s["id"])}["'`]""", code)]
    assert named == []


BAD = [{}, {"id": "a", "name": "A", "status": "draft", "n": 5, "layers": [{"system": "blood", "features": 0, "n": 9, "days": [], "evidence": "x", "n_source": "x"}]},
       {"id": "a", "name": "A", "status": "completed", "n": 5, "layers": [], "design": {"arms": [{"n": 4, "gives": []}, {"n": 4, "gives": []}]}},
       {"id": "a", "name": "A", "status": "done", "n": 5, "layers": [{"system": "clinical", "features": 3, "days": {"every": 0, "for": 3}}]},
       ["not", "a", "card"], {"id": "a", "name": "A", "status": "draft", "n": 5, "layers": "nope"},
       {"id": "a", "name": "A", "status": "draft", "n": 5, "layers": [None]},
       {"id": "a", "name": "A", "status": "draft", "n": 5, "layers": [], "design": "x"},
       {"id": "a", "name": "A", "status": "draft", "n": 5, "layers": [], "design": {"arms": [{"n": 4}]}}]
CSV = "system;assay;features;people;days\nproteome;\"Olink; wide\";2 900;110;0 56\ndaily;Watch;20;95;daily 56\n"


@pytest.mark.skipif(not shutil.which("node"), reason="needs Node")
def test_the_website_checks_and_ranks_cards_like_python():
    code = """import {check, standard, fromCsv} from "%s/site/studies.mjs"; let t=""; for await (const c of process.stdin) t+=c; const {cards,bad,csv,ref}=JSON.parse(t);
    console.log(JSON.stringify({good: cards.map(s=>[check(s,ref), standard(s)]), bad: bad.map(s=>check(s,ref).length), csv: fromCsv(csv,ref)}))""" % ROOT
    run = subprocess.run(["node", "--input-type=module", "-e", code], capture_output=True, text=True, check=True,
                         input=json.dumps({"cards": studies(), "bad": BAD, "csv": CSV, "ref": reference()}))
    js = json.loads(run.stdout)
    assert js["good"] == [[[], standard(s)] for s in studies()]
    assert js["bad"] == [len(check(s)) for s in BAD]
    assert all(check(s) for s in BAD)
    assert js["csv"]["n"] == 110 and check(js["csv"]) == []
    assert [(x["system"], x["assay"], x["features"], x["days"]) for x in js["csv"]["layers"]] == [
        ("proteome", "Olink; wide", 2900, [0, 56]), ("daily", "Watch", 20, {"every": 1, "for": 56, "from": 0})]


SIZES = [(n, how) for n in (1, 3, 50, 1000) for how in (None, "half", "switch")]


@pytest.mark.skipif(not shutil.which("node"), reason="needs Node")
def test_javascript_resizes_and_plans_the_same_way():
    cards = [s for s in studies() if s["id"] in ("johnson", "elite", "geef", "ipop-106", "do-health", "trial-i")]
    code = """import {resize, road} from "%s/site/plan.mjs"; let t=""; for await (const c of process.stdin) t+=c; const {cards,sizes,ref,con}=JSON.parse(t);
    console.log(JSON.stringify({size: cards.map(s=>sizes.map(([n,h])=>resize(s,n,h))), road: cards.map(s=>{const r=road(s,ref,con); return [r.path, r.alone, r.together]})}))""" % ROOT
    run = subprocess.run(["node", "--input-type=module", "-e", code], capture_output=True, text=True, check=True,
                         input=json.dumps({"cards": cards, "sizes": SIZES, "ref": reference(), "con": constants()}))
    js = json.loads(run.stdout)
    close([[resize(s, n, how) for n, how in SIZES] for s in cards], js["size"])
    close([[r["path"], r["alone"], r["together"]] for r in map(road, cards)], js["road"])


def test_groups_are_whole_people_and_nobody_is_taken_out_of_one():
    for sizes in ([75, 39], [1, 1], [5, 3, 1, 1, 7], [150, 111, 111]):
        assert share_out(sum(sizes), sizes) == sizes
        before = [0] * len(sizes)
        for n in range(1, 400):
            now = share_out(n, sizes)
            assert sum(now) == n and all(b >= a for a, b in zip(before, now))
            before = now


def test_comparisons_keep_every_treatment_group():
    trial = card("do-health")
    given = {tuple(a["gives"]) for a in trial["design"]["arms"]}
    for how in ("half", "switch"):
        new = resize(trial, 800, how)["design"]["arms"]
        assert {tuple(a["gives"]) for a in new} == given | {()} and all(isinstance(a["n"], int) for a in new)
    assert score(resize(trial, trial["n"], "switch"))["intervene"] > score(trial)["intervene"]


def test_the_slider_never_drops_when_people_are_added():
    for s in studies():
        if s.get("n") and s.get("organism", "human") == "human":
            d = s.get("design") or {}                    # a trial needs a person in every group; the slider starts there
            least = 1 if d.get("crossover") else max(1, len(d.get("arms", [])))
            rows = [score(resize(s, n)) for n in (1, 2, 3, 10, 50, 300, 2000, 30_000, 1_000_000) if n >= least]
            for bench in ("observe", "intervene"):       # rounding to whole people may cost up to 0.01 points
                assert all((b[bench] or 0) >= (a[bench] or 0) - 1e-4 for a, b in zip(rows, rows[1:])), (s["id"], bench)


def card(name):
    return next(s for s in studies() if s["id"] == name)


def test_one_person_teaches_little_and_more_people_teach_more():
    johnson = card("johnson")
    at = [score(resize(johnson, n)) for n in (1, 30, 50, 1000)]
    assert at[0]["observe"] < 0.001 and at[0]["intervene"] < 0.002
    for bench in ("observe", "intervene"):
        assert [x[bench] for x in at] == sorted({x[bench] for x in at})
    plain, half, switch = (score(resize(johnson, 1000, how))["intervene"] for how in (None, "half", "switch"))
    assert plain < half < switch


def test_resizing_to_the_same_size_changes_nothing():
    for s in studies():
        if s.get("n"):
            close(score(s), score(resize(s, s["n"])), s["id"])


def test_the_ranking_holds_approved_published_studies_of_ten_or_more_people():
    rows = {s["id"]: s for s in json.loads((ROOT / "site/data.json").read_text())["studies"]}
    for name in ("johnson", "lustgarten", "blueprint-group", "trial-i", "triim", "ipop-one"):
        assert not standard(rows[name]) and "first" not in rows[name]
    s = card("trial-i")
    assert score(s) == score({**s, "oversight": "approved", "approval": "A committee", "publication": "peer-reviewed"})


def test_a_real_study_must_say_who_approved_it():
    s = card("geef")
    assert not check(s)
    assert check({k: v for k, v in s.items() if k != "oversight"}) and check({k: v for k, v in s.items() if k != "approval"})


def test_the_best_changes_in_a_row_really_reach_the_stated_score():
    r = road(card("geef"))
    assert len({p["change"] for p in r["path"]}) == len(r["path"]) == 5
    assert score(r["study"])["whole"] == pytest.approx(r["path"][-1]["score"])


def test_the_story_numbers_follow_the_cards():
    """Values per person, pairs of systems, and what one more assay adds. Python recomputes what the home page shows."""
    from itertools import combinations
    from math import comb

    from anibench.engine import visit_days
    code = """import {ADDS, add, compare, readings} from "%s/site/story.mjs"; let t=""; for await (const c of process.stdin) t+=c; const {cards,ref,con}=JSON.parse(t);
    const pick = x => ({whole:x.whole, depth:x.person_depth, systems:x.systems, pairs:x.pairs, triples:x.triples});
    console.log(JSON.stringify({keys:Object.keys(ADDS), rows:cards.map(s=>({readings:readings(s), adds:Object.keys(ADDS).map(k=>{const r=compare(s,[k],1,ref,con); return {card:add(s,k,1), before:pick(r.before), after:pick(r.after)}})}))}))""" % ROOT
    cards = [s for s in studies() if s["status"] != "hypothetical" and s.get("layers")]
    run = subprocess.run(["node", "--input-type=module", "-e", code], capture_output=True, text=True, check=True, input=json.dumps({"cards": cards, "ref": reference(), "con": constants()}))
    js = json.loads(run.stdout)
    for s, row in zip(cards, js["rows"], strict=True):
        seen = sum(x["features"] * len(visit_days(x)) * min(1, x.get("n", s["n"]) / s["n"]) for x in s["layers"] if x["system"] != "genome")
        assert row["readings"] == pytest.approx(seen)
        for a in row["adds"]:
            assert check(a["card"]) == [] and a["card"]["layers"][:-1] == s["layers"]
            assert a["after"]["whole"] == pytest.approx(score(a["card"])["whole"]) and a["after"]["whole"] >= a["before"]["whole"] - 1e-12
            cohorts = [{x["system"] for x in a["card"]["layers"] if x.get("cohort", "") == c and x.get("n", s["n"]) > 2} for c in {x.get("cohort", "") for x in a["card"]["layers"]}]
            assert a["after"]["pairs"] == len({p for c in cohorts for p in combinations(sorted(c), 2)})
            if len(cohorts) == 1:
                assert a["after"]["triples"] == comb(a["after"]["systems"], 3) or any(x.get("n", s["n"]) <= 2 for x in a["card"]["layers"])


def test_every_local_link_on_the_site_works():
    site = ROOT / "site"
    pages = {p.name: p.read_text() for p in site.glob("*.html")}
    for name, page in pages.items():
        for link in re.findall(r'(?:href|src)="([^"]+)"', page):
            if re.match(r"https?:|mailto:|data:", link):
                continue
            file, _, part = link.partition("#")
            file = name if file in ("",) else "index.html" if file == "./" else file
            assert (site / file).exists(), f"{name} links to {link}"
            if part and file in pages:
                assert f'id="{part}"' in pages[file], f"{name} links to {link}"


def test_plans_have_a_public_source_and_the_made_up_trial_says_so():
    """A plan that is not public must never reach the catalogue. An example that does not exist must say that."""
    for s in studies():
        if s["status"] == "planned" or s.get("group") == "example":
            assert s["url"].startswith("https://"), s["id"]
        if s.get("group") == "example":
            assert s["status"] == "hypothetical" and "hypothetical" in s["name"] and "does not exist" in s["notes"]


def test_published_coherence_formula_matches_the_engine():
    """Paper, method and home page must quote the same coherence product as geometry.py."""
    formula = "min(1, λ₂(m − 1)/m)"
    for path in ("docs/METHOD.md", "paper/paper.template.md", "paper/paper.md", "site/method.html", "site/paper.html", "site/index.html"):
        text = (ROOT / path).read_text()
        assert formula in text, path
        assert "B × λ₂ × (m − 1)/m" not in text and "λ₂ × (m − 1)/m × B" not in text, path


def test_malformed_cards_are_rejected_without_crashing():
    cards = [None, [], "x", {"id": "a", "name": "A", "status": "draft", "n": 5, "layers": "nope"},
             {"id": "a", "name": "A", "status": "draft", "n": 5, "layers": [None]},
             {"id": "a", "name": "A", "status": "draft", "n": 5, "layers": [], "design": []},
             {"id": "a", "name": "A", "status": "draft", "n": 5, "layers": [], "design": {"arms": [None]}}]
    for card in cards:
        problems = check(card)
        assert problems, card


def test_cli_validate_rejects_unreadable_json(tmp_path):
    from anibench.cli import main
    bad = tmp_path / "bad.json"
    bad.write_text("{")
    assert main(["validate", str(bad)]) == 1
    card = tmp_path / "list.json"
    card.write_text("[]")
    assert main(["validate", str(card)]) == 1


@pytest.mark.skipif(not shutil.which("node"), reason="needs Node")
def test_csv_upload_rejects_broken_tables_and_reads_quoted_names():
    cases = {
        "empty": "",
        "header": "system,features,people,days\n",
        "text_days": "system,features,people,days\nclinical,40,20,soon\n",
        "missing_people": "system,features,people,days\nclinical,40,,0\n",
        "unquoted_comma_name": "system,features,people,days\nFace, voice and appearance,10,10,0\n",
    }
    good = 'system,assay,features,people,days\n"Face, voice and appearance",Face scan,12,30,"0 28"\nclinical,Blood,40,30,weekly 84\n'
    code = """import {fromCsv, check} from "%s/site/studies.mjs";
    let t=""; for await (const c of process.stdin) t+=c; const {cases, good, ref}=JSON.parse(t);
    const bad = Object.fromEntries(Object.entries(cases).map(([k,v]) => { try { fromCsv(v, ref); return [k, null]; } catch (e) { return [k, e.message]; } }));
    const card = fromCsv(good, ref);
    console.log(JSON.stringify({bad, card, problems: check(card, ref)}));
    """ % ROOT
    run = subprocess.run(["node", "--input-type=module", "-e", code], capture_output=True, text=True, check=True,
                         input=json.dumps({"cases": cases, "good": good, "ref": reference()}))
    js = json.loads(run.stdout)
    assert all(js["bad"].values())
    assert js["problems"] == []
    assert js["card"]["layers"][0]["system"] == "appearance" and js["card"]["layers"][0]["days"] == [0, 28]
    assert js["card"]["layers"][1]["days"] == {"every": 7, "for": 84, "from": 0}


def test_article_pages_have_a_skip_link():
    for page in (ROOT / "site").glob("*.html"):
        text = page.read_text()
        if 'class="article"' in text:
            assert 'href="#main"' in text and 'id="main"' in text, page.name


@pytest.mark.parametrize("pdf", sorted((ROOT / "site").glob("*.pdf")), ids=lambda f: f.name)
def test_pdfs_hold_no_path_of_the_computer_that_made_them(pdf):
    raw = pdf.read_bytes()
    text = raw
    for part in re.findall(rb"stream\r?\n(.*?)endstream", raw, re.S):
        try:
            text += zlib.decompress(part)
        except zlib.error:
            pass
    assert not re.search(rb"file://|/(?:users|home)/", text, re.I)


def test_canonical_plan_and_blind_scoring_parity():
    from anibench.canonical import canonicalize
    from anibench.plan import plan, resources
    from anibench.reasoning import arm_contrast, equilibrium, score_track
    from anibench.tasks import ARM, CONTROLS
    cards=[card("ch-linked"),card("vital")]
    cards[0]["layers"][0].update(days=[2,92],assay="βsurvey",analytes=["Hb","Hgb"," ALT "])
    options=dict(budget_usd=10000,max_hours=200,steps=2)
    rows=[dict(person=str(i//2),y=i%2,confidence=.2*i,forecast=i/5,baselines={"control":.5}) for i in range(6)]
    continuous=[dict(r,forecast=[0,r["forecast"],1],baselines={"control":[0,.5,1]}) for r in rows]
    indices=[[0,1,2],[1,2,1],[2,2,2]]
    visits=[dict(time=i,value=x) for i,x in enumerate([-3,2,0,0])]
    arms=[dict(person=str(i),arm="active" if i>=2 else "control",y=i,forecast={"active":[0,2,3],"control":[0,1,3]},
               baselines={k:{"active":[0,1,2],"control":[0,1,2]} for k in CONTROLS[ARM]}) for i in range(4)]
    script="""
    import {canonicalize} from "./site/canonical.mjs";
    import {score} from "./site/engine.mjs";
    import {plan,resources} from "./site/plan.mjs";
    import {scoreTrack,equilibrium,armContrast} from "./site/reasoning.mjs";
    import {links} from "./site/story.mjs";
    let b="";for await(const chunk of process.stdin) b+=chunk;
    const {cards,ref,con,options,rows,continuous,indices,visits,arms}=JSON.parse(b);
    console.log(JSON.stringify([cards.map(c=>[canonicalize(c),score(c,ref,con),resources(c,con.assay_units),plan(c,ref,con,options)]),
       scoreTrack(rows,"brier",["control"],113),scoreTrack(continuous,"mse",["control"],3,indices),
       equilibrium([-1,1],visits),armContrast(arms,113),links({...cards[0],layers:cards[0].layers.map(x=>({...x,linked:false}))}).pairs]));
    """
    payload=dict(cards=cards,ref=reference(),con=constants(),options=options,rows=rows,continuous=continuous,indices=indices,visits=visits,arms=arms)
    js=json.loads(subprocess.check_output(["node","--input-type=module","-e",script],cwd=ROOT,text=True,input=json.dumps(payload)))
    expected=[[[canonicalize(c),score(c),resources(c),plan(c,**options)] for c in cards],
              score_track(rows,"brier",["control"],113),score_track(continuous,"mse",["control"],3,indices),
              equilibrium([-1,1],visits),arm_contrast(arms,113),0]
    close(expected,js)


def test_all_challenge_tracks_after_reveal():
    from test_reasoning import exercise

    from anibench.reasoning import freeze, grade, protocol
    from anibench.tasks import FAMILIES, verify_lock

    inputs,expected=[],[]
    for family in FAMILIES:
        tasks,answers,held=exercise(family)
        lock=freeze(tasks,answers)
        key=dict(commitment=lock["sha256"],rows=held)
        inputs.append([verify_lock(lock),key,protocol(),53])
        expected.append(grade(lock,key,53))
    script="""
    import {gradePrepared} from "./site/reasoning.mjs";
    let b=""; for await(const chunk of process.stdin) b+=chunk;
    console.log(JSON.stringify(JSON.parse(b).map(args=>gradePrepared(...args))));
    """
    result=subprocess.check_output(["node","--input-type=module","-e",script],text=True,input=json.dumps(inputs),cwd=ROOT)
    close(expected,json.loads(result))
