"""Our texts may only claim what the catalogue shows. It holds some studies, not all of them."""
import html
import json
import re
import shutil
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
TEXTS = ["README.md", "paper/paper.template.md", "docs/WHY.template.md", "docs/METHOD.md", "docs/ABOUT.md", "docs/SEARCH.md", "site/index.html", "site/explore.html", "site/home.mjs"]
TOO_MUCH = [r"\bever (run|done|conducted|made|published)\b", r"than any (other )?(trial|study)", r"\b(the|our) deepest (trial|study)\b", r"deepest study per person", r"\bworld'?s (first|best|deepest|largest)\b",
            r"\bthe first (benchmark|bench|measure|standard)\b", r"\bnobody (is|has) (both|there|done)\b", r"would have taught the most", r"\bproves? that\b", r"become science"]


@pytest.mark.parametrize("name", TEXTS)
def test_no_text_claims_more_than_we_checked(name):
    text = (ROOT / name).read_text()
    for p in TOO_MUCH:
        found = re.search(p, text, re.I)
        assert not found, f"{name}: {text[max(0, found.start() - 60):found.end() + 60]!r}"


def test_our_interests_are_stated():
    for name in ("docs/ABOUT.md", "paper/paper.template.md"):
        text = (ROOT / name).read_text()
        for word in ("AgeBiotics", "patent applications", "scientific advisers to ANI", "XPRIZE", "phone scan"):
            assert word in text, f"{name} does not mention {word}"


def test_coverage_is_the_share_of_reference_capacity():
    """The one-visit estimate must be the credited width over all 16 capacities."""
    from anibench.engine import reference, system_weight
    capacity = sum(system_weight(s) for s in reference()["systems"])
    rows = json.loads((ROOT / "site/data.json").read_text())["studies"]
    ranked = [s for s in rows if s.get("place")]
    assert len(ranked) == 73
    for s in ranked:
        assert s["person_depth"] == pytest.approx(s["width"] / capacity, abs=1e-7)
    assert max(s["person_depth"] for s in ranked) == pytest.approx(.5052162)


def test_the_lead_on_depth_is_described_as_it_is():
    """Effective reference capacities give different leaders for one-day and repeated coverage."""
    rows = json.loads((ROOT / "site/data.json").read_text())["studies"]
    ranked = [s for s in rows if s.get("place")]
    trials = [s for s in ranked if s["levels"][0]["intervene"] is not None]
    first = lambda list_, k: max(list_, key=lambda s: s["depth_repeats"][k])["id"]
    assert first(ranked, "1") == "elite" and first(trials, "1") == "elite" and all(first(ranked, k) == "ipop-106" for k in ("3", "6", "10"))


@pytest.mark.parametrize("path", sorted((ROOT / "site").glob("*.mjs")), ids=lambda p: p.name)
def test_website_code_parses(path):
    out = subprocess.run(["node", "--check", str(path)], capture_output=True, text=True)
    assert out.returncode == 0, out.stderr[:400]


@pytest.mark.skipif(not shutil.which("pdftotext"), reason="needs pdftotext")
@pytest.mark.parametrize("page, pdf", [("paper.html", "anibench.pdf"), ("why.html", "anibench-explainer.pdf")])
def test_pdfs_hold_every_sentence_of_their_page(page, pdf):
    """A print rule once hid every paragraph with a link, and with it who runs the studies."""
    plain = lambda t: re.sub(r"[^a-z0-9]", "", html.unescape(t).lower())
    read = lambda *how: plain(subprocess.run(["pdftotext", *how, str(ROOT / "site" / pdf), "-"], capture_output=True, text=True).stdout)
    printed = read() + read("-raw")                  # the second reads a table cell by cell, where the first can mix two cells
    body = (ROOT / "site" / page).read_text().split("<main", 1)[1].split("</main>")[0]
    inside = r'<a href="(?![a-z]+:)[^"]*"[^>]*>.*?</a>'
    parts = [p for p in re.findall(r"<(?:p|li|h1|h2|h3|td)(?: [^>]*)?>(.*?)</(?:p|li|h1|h2|h3|td)>", body, re.S) if re.search("[a-z]", re.sub(r"<[^>]+>", "", re.sub(inside, "", p, flags=re.S)), re.I)]
    missing = [w for p in parts for w in re.split(r"(?<=[.?!]) ", re.sub(r"<[^>]+>", "", p)) if len(plain(w)) > 12 and plain(w) not in printed]
    assert len(parts) > 10 and not missing, missing[:5]


def test_source_links_from_public_pages():
    for page in (ROOT / "site").glob("*.html"):
        source = "https://github.com/anibiome/anibench-open"
        urls = re.findall(r'href="(https://github.com/anibiome/[^"]+)"', page.read_text())
        assert source in urls, page
        for url in urls:
            if url != source:
                assert url.startswith(source + "/blob/main/"), url
                assert (ROOT / url.split("/blob/main/")[1]).is_file(), url


def test_public_overview_and_paper_can_be_read_offline():
    for name, pdf in [("why", "anibench-explainer"), ("paper", "anibench")]:
        doc = ROOT / "site" / (name + ".html")
        assert f'href="{pdf}.pdf"' in doc.read_text()
        assert (doc.parent / (pdf + ".pdf")).read_bytes().startswith(b"%PDF-")
