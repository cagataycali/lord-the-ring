PY ?= python3
.PHONY: install test lint docs serve deploy-docs clean

install:      ; $(PY) -m pip install -e ".[dev,docs]"
test:         ; $(PY) -m pytest -q
lint:         ; $(PY) -m ruff check ring tests tools
docs:         ; mkdocs build --strict
serve:        ; mkdocs serve -a 127.0.0.1:8001
deploy-docs:  ; mkdocs gh-deploy --force --no-history
clean:        ; rm -rf site build dist *.egg-info .pytest_cache .ruff_cache
