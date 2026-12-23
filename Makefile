.PHONY: setup build test site pdf pack
setup:   ## install everything for development
	python3 -m venv .venv && .venv/bin/pip install -q -e ".[dev]"
build:   ## rescore the catalogue, then rebuild README tables, paper and figures
	.venv/bin/python scripts/build.py && node scripts/paper.mjs
test:    ## lint, tests, and check that committed results are current
	.venv/bin/ruff check . && .venv/bin/python -m pytest -q && node scripts/paper.mjs --check
site:    ## serve the website on http://localhost:8765
	python3 -m http.server 8765 --bind 127.0.0.1 --directory site
pdf:     ## print the paper and the explainer, side by side (needs Google Chrome)
	@$(MAKE) -s -j2 site/anibench.pdf site/anibench-explainer.pdf
site/anibench.pdf: site/paper.html site/style.css scripts/print.mjs
	node scripts/print.mjs $< $@
site/anibench-explainer.pdf: site/why.html site/style.css scripts/print.mjs
	node scripts/print.mjs $< $@
pack:    ## a copy of the website that opens with a double-click
	node scripts/pack.mjs
