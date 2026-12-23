"""The literature search behind docs/SEARCH.md. Run: python scripts/search.py

Asks Europe PMC four questions, then counts how many kinds of measurement each abstract names.
Numbers grow as new papers appear: the counts in docs/SEARCH.md are from 22 December 2026.
"""
import concurrent.futures as cf
import html
import json
import re
import urllib.parse
import urllib.request

OMICS = '(multiomic* OR "multi-omic" OR "multi-omics" OR "multiple omics" OR "integrative omics" OR "deep phenotyping" OR "systems biology")'
PEOPLE = "(participants OR volunteers OR adults OR individuals OR patients)"
ASK = {
    "trials with repeated measurements": f'TITLE_ABS:{OMICS} AND TITLE_ABS:(randomized OR randomised OR "clinical trial" OR crossover OR "intervention study") AND TITLE_ABS:{PEOPLE} AND TITLE_ABS:(longitudinal OR weeks OR months OR "time points" OR timepoints)',
    "dense sampling over time": f'TITLE_ABS:{OMICS} AND TITLE_ABS:("longitudinal profiling" OR "dense sampling" OR "densely sampled" OR "longitudinal multi-omics" OR "longitudinal multiomics" OR "longitudinal multi-omic" OR "personal omics" OR "deep longitudinal") AND TITLE_ABS:{PEOPLE}',
    "lifestyle and spaceflight": f'TITLE_ABS:{OMICS} AND TITLE_ABS:(fasting OR diet OR exercise OR lifestyle OR coaching OR spaceflight OR astronaut* OR "caloric restriction" OR "bed rest" OR altitude) AND TITLE_ABS:{PEOPLE} AND TITLE_ABS:(intervention OR longitudinal OR trial OR weeks)',
    "drugs, vaccines, supplements and surgery": f'TITLE_ABS:{OMICS} AND TITLE_ABS:(vaccin* OR metformin OR rapamycin OR semaglutide OR supplement* OR "plasma exchange" OR probiotic* OR surgery) AND TITLE_ABS:{PEOPLE} AND TITLE_ABS:(longitudinal OR randomized OR randomised)',
}
KINDS = {
    "genome": r"genom(e|ic)s?\b(?! wide methyl)|genotyp|exome", "epigenome": r"methyl|epigenom|epigenet",
    "transcriptome": r"transcriptom|rna-?seq|gene expression|mirna|microrna", "proteome": r"proteom|olink|somascan|proteins? profil",
    "metabolome": r"metabolom|lipidom|metabolit", "microbiome": r"microbio|metagenom|16s",
    "immune": r"cytokine|immune (cell|profil|phenotyp)|flow cytometr|cytof|immunophenotyp|mass cytometry|single-cell",
    "clinical": r"clinical (lab|chem|bio|meas|param|data|test)|blood (test|chem)|laboratory",
    "daily": r"wearable|smartwatch|actigraph|continuous glucose|fitbit", "brain": r"\bmri\b|neuroimag|\beeg\b", "cognition": r"cognit",
    "body": r"body composition|dxa|vo2|fitness|anthropom", "exposure": r"questionnaire|dietary (record|intake)|exposom", "glycome": r"glycom|glycan",
}
REPEATED = r"longitudinal|time ?points?|weeks|months|days|serial|repeated|follow-?up|years"


def ask(query):
    query += " NOT TITLE:(mice OR mouse OR rat OR rats OR review OR pigs) AND (SRC:MED OR SRC:PPR)"
    found, cursor = [], "*"
    while True:
        page = dict(query=query, format="json", resultType="core", pageSize=500, cursorMark=cursor, sort="CITED desc")
        with urllib.request.urlopen("https://www.ebi.ac.uk/europepmc/webservices/rest/search?" + urllib.parse.urlencode(page), timeout=60) as r:
            d = json.load(r)
        rows = d["resultList"]["result"]
        found += rows
        if not rows or d.get("nextCursorMark") in (None, cursor):
            return found
        cursor = d["nextCursorMark"]


def main():
    papers = {}
    with cf.ThreadPoolExecutor(4) as pool:
        for name, rows in zip(ASK, pool.map(ask, ASK.values())):
            print(f"{len(rows):5d}  {name}")
            papers.update({r.get("doi") or r["id"]: r for r in rows})
    print(f"{len(papers):5d}  different papers\n")
    picked = []
    for r in papers.values():
        text = html.unescape(re.sub("<[^>]+>", " ", f"{r['title']} {r.get('abstractText', '')}")).lower()
        kinds = [k for k, p in KINDS.items() if re.search(p, text)]
        if len(kinds) >= 6 and re.search(REPEATED, text):
            picked.append((len(kinds), r.get("pubYear", ""), r["title"], r.get("doi", "")))
    print(f"{len(picked)} name six or more kinds of measurement and repeated visits:")
    for n, year, title, doi in sorted(picked, reverse=True):
        print(f"  {n}  {year}  {title[:110]}  {doi}")


if __name__ == "__main__":
    main()
