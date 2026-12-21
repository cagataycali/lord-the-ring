PY ?= python3
budget:       ; $(PY) tools/docs_scan_budget.py
.PHONY: install test lint docs budget serve deploy-docs clean

install:      ; $(PY) -m pip install -e ".[dev,docs]"
test:         ; $(PY) -m pytest -q
lint:         ; $(PY) -m ruff check ring tests tools
docs:         ; $(PY) tools/docs_scan_budget.py && $(PY) tools/gen_cli_docs.py --check && mkdocs build --strict
serve:        ; mkdocs serve -a 127.0.0.1:8001
deploy-docs:  ; mkdocs gh-deploy --force --no-history
clean:        ; rm -rf site build dist *.egg-info .pytest_cache .ruff_cache
